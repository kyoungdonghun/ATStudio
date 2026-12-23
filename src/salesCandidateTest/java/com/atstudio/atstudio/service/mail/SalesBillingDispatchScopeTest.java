package com.atstudio.atstudio.service.mail;

import com.atstudio.atstudio.config.BackgroundTasksConfiguration;
import com.atstudio.atstudio.config.JpaConfig;
import com.atstudio.atstudio.entity.BillingMailNotice;
import com.atstudio.atstudio.entity.User;
import com.atstudio.atstudio.repository.BillingMailNoticeRepository;
import com.atstudio.atstudio.repository.UserRepository;
import com.atstudio.atstudio.service.RenewalNoticeService;
import jakarta.mail.Session;
import jakarta.mail.internet.MimeMessage;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.data.jpa.test.autoconfigure.DataJpaTest;
import org.springframework.context.ApplicationContext;
import org.springframework.context.annotation.Import;
import org.springframework.mail.MailSendException;
import org.springframework.mail.javamail.JavaMailSender;
import org.springframework.scheduling.annotation.ScheduledAnnotationBeanPostProcessor;
import org.springframework.test.annotation.DirtiesContext;
import org.springframework.test.context.bean.override.mockito.MockitoBean;
import org.springframework.transaction.PlatformTransactionManager;
import org.springframework.transaction.annotation.Propagation;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.transaction.support.TransactionTemplate;

import java.util.ArrayList;
import java.util.Properties;

import static com.atstudio.atstudio.entity.BillingMailNotice.Status.*;
import static com.atstudio.atstudio.service.mail.BillingMailEvent.Kind.PAYMENT_SUCCEEDED;
import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.tuple;
import static org.mockito.Mockito.*;

/** Characterizes the batch worker. It cannot authorize a single external TEST receipt. */
@DataJpaTest(showSql = false, properties = {
        "app.background-tasks.enabled=false", "spring.mail.host=127.0.0.1",
        "app.mail.billing.enabled=true", "app.mail.billing.dispatch-enabled=true",
        "spring.mail.properties.mail.smtp.auth=true", "app.mail.smtp-external-delivery=true",
        "app.mail.from=noreply@atmusic.co.kr", "app.mail.billing.contact-email=test.operator@gmail.com"
})
@Import({JpaConfig.class, BackgroundTasksConfiguration.class, BillingMailOutbox.class, BillingMailDispatcher.class})
@Transactional(propagation = Propagation.NOT_SUPPORTED)
@DirtiesContext(classMode = DirtiesContext.ClassMode.AFTER_EACH_TEST_METHOD)
class SalesBillingDispatchScopeTest {
    @Autowired ApplicationContext context;
    @Autowired PlatformTransactionManager transactions;
    @Autowired UserRepository users;
    @Autowired BillingMailNoticeRepository notices;
    @Autowired BillingMailDispatcher dispatcher;
    @MockitoBean RenewalNoticeService reminders;
    @MockitoBean JavaMailSender smtp;
    @MockitoBean AuthenticatedBillingRelay relay;

    @BeforeEach
    void schedulerOff() {
        assertThat(context.getBeansOfType(ScheduledAnnotationBeanPostProcessor.class)).isEmpty();
        when(smtp.createMimeMessage()).thenAnswer(call -> new MimeMessage(Session.getInstance(new Properties())));
    }

    private User owner(String name) {
        return users.saveAndFlush(User.builder().nickname(name).email(name + "@example.invalid").build());
    }

    private BillingMailEvent receipt(User owner, String order) {
        return new BillingMailEvent(owner.getId(), PAYMENT_SUCCEEDED, order, "주문번호 " + order);
    }

    private void commit(BillingMailEvent... events) {
        new TransactionTemplate(transactions).executeWithoutResult(tx -> {
            for (var event : events) context.publishEvent(event);
        });
    }

    @Test
    void manualDispatchAlsoSubmitsOlderSameOwnerOrderOtherMemberAndOperator() {
        var member = owner("selected");
        var older = receipt(member, "older");
        var other = receipt(owner("other"), "unrelated");
        var target = receipt(member, "selected-order");
        var operator = BillingMailEvent.operatorIncident(41, 1);
        commit(older, other, target, target, operator);
        assertThat(notices.findAll()).hasSize(4).extracting(BillingMailNotice::getStatus).containsOnly(PENDING);
        verifyNoInteractions(smtp, relay);

        var attempts = new ArrayList<String>();
        doAnswer(call -> {
            MimeMessage message = call.getArgument(0);
            String fingerprint = message.getHeader("X-ATStudio-Billing-Event", null);
            attempts.add(fingerprint);
            if (target.fingerprint().equals(fingerprint)) {
                assertThat(message.getAllRecipients()).extracting(Object::toString).containsExactly(member.getEmail());
                throw new MailSendException("synthetic unconfirmed submission");
            }
            return null;
        }).when(relay).send(any(MimeMessage.class));

        dispatcher.dispatch();
        assertThat(attempts).containsExactly(older.fingerprint(), other.fingerprint(), target.fingerprint(),
                operator.fingerprint());
        commit(target, older);
        dispatcher.dispatch();
        verify(relay, times(4)).send(any(MimeMessage.class));
        assertThat(notices.findAll()).extracting(BillingMailNotice::getFingerprint, BillingMailNotice::getStatus)
                .containsExactlyInAnyOrder(tuple(older.fingerprint(), ACCEPTED), tuple(other.fingerprint(), ACCEPTED),
                        tuple(target.fingerprint(), UNKNOWN), tuple(operator.fingerprint(), ACCEPTED));
    }

    @Test
    void duplicateSuccessAndAnotherPollProduceOnlyOneAttemptInAnEmptyQueue() {
        var target = receipt(owner("single"), "only-order");
        commit(target, target);
        dispatcher.dispatch();
        commit(target);
        dispatcher.dispatch();
        verify(relay, times(1)).send(any(MimeMessage.class));
        assertThat(notices.findAll()).extracting(BillingMailNotice::getFingerprint, BillingMailNotice::getStatus)
                .containsExactly(tuple(target.fingerprint(), ACCEPTED));
    }
}
