package com.atstudio.atstudio.service;

import com.atstudio.atstudio.common.exception.BUSINESS_ERROR;
import com.atstudio.atstudio.common.exception.BusinessException;
import com.atstudio.atstudio.config.JpaConfig;
import com.atstudio.atstudio.config.SalesDomain;
import com.atstudio.atstudio.dto.question.AnswerCreateRequest;
import com.atstudio.atstudio.dto.question.QuestionCreateRequest;
import com.atstudio.atstudio.dto.question.QuestionStatusUpdateRequest;
import com.atstudio.atstudio.entity.User;
import com.atstudio.atstudio.entity.enums.QuestionCategory;
import com.atstudio.atstudio.entity.enums.QuestionStatus;
import com.atstudio.atstudio.entity.enums.UserRole;
import com.atstudio.atstudio.repository.AnswerRepository;
import com.atstudio.atstudio.repository.QuestionAttachmentRepository;
import com.atstudio.atstudio.repository.QuestionRepository;
import com.atstudio.atstudio.repository.UserRepository;
import com.atstudio.atstudio.security.CustomUserDetails;
import com.atstudio.atstudio.service.mail.BillingMailEvent;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.data.jpa.test.autoconfigure.DataJpaTest;
import org.springframework.context.annotation.Import;
import org.springframework.dao.PessimisticLockingFailureException;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.test.annotation.DirtiesContext;
import org.springframework.transaction.PlatformTransactionManager;
import org.springframework.transaction.TransactionDefinition;
import org.springframework.transaction.annotation.Propagation;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.transaction.support.TransactionTemplate;

import java.util.List;
import java.util.concurrent.ConcurrentLinkedQueue;
import java.util.concurrent.CyclicBarrier;
import java.util.concurrent.Executors;
import java.util.concurrent.TimeUnit;
import java.util.function.Supplier;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;
import static org.mockito.Mockito.mockStatic;

@DataJpaTest(showSql = false)
@Import(JpaConfig.class)
@DirtiesContext
@Transactional(propagation = Propagation.NOT_SUPPORTED)
class SalesWithdrawalConcurrencyTest {
    @Autowired UserRepository users;
    @Autowired QuestionRepository questions;
    @Autowired AnswerRepository answers;
    @Autowired QuestionAttachmentRepository attachments;
    @Autowired PlatformTransactionManager manager;
    @Autowired JdbcTemplate jdbc;

    final ConcurrentLinkedQueue<BillingMailEvent.Kind> notices = new ConcurrentLinkedQueue<>();
    QuestionService service;
    TransactionTemplate tx;
    CustomUserDetails owner;

    @BeforeEach
    void setup() {
        tx = new TransactionTemplate(manager);
        tx.setPropagationBehavior(TransactionDefinition.PROPAGATION_REQUIRES_NEW);
        service = new QuestionService(questions, answers, attachments, users, null, null,
                event -> notices.add(((BillingMailEvent) event).kind()));
        owner = actor(UserRole.USER);
    }

    private CustomUserDetails actor(UserRole role) {
        String name = "fixture" + users.count();
        return CustomUserDetails.from(users.save(User.builder().nickname(name)
                .email(name + "@example.invalid").role(role).build()));
    }

    private <T> T sales(Supplier<T> operation) {
        try (var mode = mockStatic(SalesDomain.class)) {
            mode.when(() -> SalesDomain.enabled(QuestionService.class.getClassLoader())).thenReturn(true);
            return operation.get();
        }
    }

    private Long submit() {
        var request = new QuestionCreateRequest();
        request.setTitle("회원 탈퇴 요청");
        request.setContent("회원 탈퇴를 요청합니다. 미사용 기간과 환불 가능 여부를 확인한 뒤 처리해 주세요.");
        request.setCategory(QuestionCategory.PRIVACY_DELETION);
        request.setIsPublic(false);
        return tx.execute(status -> service.createQuestion(request, owner).id());
    }

    @Test
    void racingFirstSubmissionsConvergeOnOnePrivateReview() throws Exception {
        var ready = new CyclicBarrier(2);
        var workers = Executors.newFixedThreadPool(2);
        try {
            var attempts = java.util.stream.IntStream.range(0, 2).mapToObj(i -> workers.submit(() -> {
                ready.await(10, TimeUnit.SECONDS);
                return sales(this::submit);
            })).toList();
            var ticket = attempts.get(0).get(15, TimeUnit.SECONDS);
            assertThat(attempts.get(1).get(15, TimeUnit.SECONDS)).isEqualTo(ticket);
            assertThat(questions.findById(ticket).orElseThrow().isPublic()).isFalse();
            assertThat(notices).containsExactly(BillingMailEvent.Kind.INQUIRY_RECEIVED,
                    BillingMailEvent.Kind.OPERATOR_INQUIRY);
        } finally {
            workers.shutdownNow();
        }
    }

    @Test
    void delayedAnswerCannotReopenClosedTicketAfterResubmission() {
        var admin = actor(UserRole.ADMIN);
        sales(() -> {
            var first = submit();
            var close = new QuestionStatusUpdateRequest(QuestionStatus.CLOSED);
            // Suspend the first transaction after the reply, before Hibernate flushes its status.
            boolean closureBlocked = tx.execute(reply -> {
                service.createAnswer(first, new AnswerCreateRequest("fixture"), admin);
                try {
                    tx.execute(closer -> {
                        jdbc.execute("SET LOCK_TIMEOUT 200");
                        return service.updateQuestionStatus(first, close);
                    });
                } catch (PessimisticLockingFailureException busy) {
                    return true;
                }
                assertThat(submit()).isNotEqualTo(first);
                return false;
            });
            if (closureBlocked) {
                tx.execute(closer -> service.updateQuestionStatus(first, close));
                assertThat(submit()).isNotEqualTo(first);
            }
            var active = tx.execute(query -> questions.findByUser_IdAndCategoryAndStatusInOrderByIdDesc(
                    owner.getId(), QuestionCategory.PRIVACY_DELETION,
                    List.of(QuestionStatus.OPEN, QuestionStatus.IN_PROGRESS)));
            assertThat(active).extracting(q -> q.getStatus()).containsExactly(QuestionStatus.OPEN);
            assertThat(questions.findById(first).orElseThrow().getStatus()).isEqualTo(QuestionStatus.CLOSED);
            assertThat(closureBlocked).isTrue();
            return null;
        });
    }

    @Test
    void neitherReplyNorManualStatusCanReopenClosedReview() {
        var admin = actor(UserRole.ADMIN);
        sales(() -> {
            var first = submit();
            tx.execute(closer -> service.updateQuestionStatus(first,
                    new QuestionStatusUpdateRequest(QuestionStatus.CLOSED)));
            var second = submit();
            assertThat(second).isNotEqualTo(first);
            notices.clear();
            for (var actor : List.of(admin, owner)) {
                assertThatThrownBy(() -> tx.execute(t -> service.createAnswer(first,
                        new AnswerCreateRequest("late"), actor)))
                        .isInstanceOfSatisfying(BusinessException.class, error ->
                                assertThat(error.getErrorCode()).isEqualTo(BUSINESS_ERROR.INVALID_STATE_TRANSITION));
            }
            for (var status : List.of(QuestionStatus.OPEN, QuestionStatus.IN_PROGRESS)) {
                assertThatThrownBy(() -> tx.execute(t -> service.updateQuestionStatus(first,
                        new QuestionStatusUpdateRequest(status))))
                        .isInstanceOfSatisfying(BusinessException.class, error ->
                                assertThat(error.getErrorCode()).isEqualTo(BUSINESS_ERROR.INVALID_STATE_TRANSITION));
            }
            assertThat(questions.findById(first).orElseThrow().getStatus()).isEqualTo(QuestionStatus.CLOSED);
            assertThat(submit()).isEqualTo(second);
            assertThat(notices).isEmpty();
            return null;
        });
    }
}
