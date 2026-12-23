package com.atstudio.atstudio.service;

import com.atstudio.atstudio.common.dto.PageInfo;
import com.atstudio.atstudio.common.dto.ResponseDTO;
import com.atstudio.atstudio.common.exception.BUSINESS_ERROR;
import com.atstudio.atstudio.common.exception.BusinessException;
import com.atstudio.atstudio.config.SalesDomain;
import com.atstudio.atstudio.dto.question.*;
import com.atstudio.atstudio.entity.Answer;
import com.atstudio.atstudio.entity.Question;
import com.atstudio.atstudio.entity.QuestionAttachment;
import com.atstudio.atstudio.entity.User;
import com.atstudio.atstudio.entity.enums.QuestionCategory;
import com.atstudio.atstudio.entity.enums.QuestionStatus;
import com.atstudio.atstudio.entity.enums.UserRole;
import com.atstudio.atstudio.repository.AnswerRepository;
import com.atstudio.atstudio.repository.QuestionAttachmentRepository;
import com.atstudio.atstudio.repository.QuestionRepository;
import com.atstudio.atstudio.repository.UserRepository;
import com.atstudio.atstudio.repository.spec.QuestionSpecification;
import com.atstudio.atstudio.security.CustomUserDetails;
import com.atstudio.atstudio.service.mail.BillingMailEvent;
import org.springframework.context.ApplicationEventPublisher;
import com.atstudio.atstudio.service.storage.StorageDomain;
import com.atstudio.atstudio.service.storage.StorageMutationCoordinator;
import com.atstudio.atstudio.service.storage.StorageRoot;
import com.atstudio.atstudio.service.storage.StorageService;
import lombok.RequiredArgsConstructor;
import org.springframework.core.io.Resource;
import org.springframework.data.domain.Page;
import org.springframework.data.domain.PageRequest;
import org.springframework.data.domain.Pageable;
import org.springframework.data.domain.Sort;
import org.springframework.data.jpa.domain.Specification;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.multipart.MultipartFile;

import java.util.ArrayList;
import java.util.List;

@Service
@Transactional(readOnly = true)
@RequiredArgsConstructor
public class QuestionService {
    private static final List<QuestionStatus> ACTIVE = List.of(QuestionStatus.OPEN, QuestionStatus.IN_PROGRESS);
    private static final String WITHDRAWAL_TITLE = "회원 탈퇴 요청";
    private static final String WITHDRAWAL_CONTENT = "회원 탈퇴를 요청합니다. 미사용 기간과 환불 가능 여부를 확인한 뒤 처리해 주세요.";

    private static boolean salesWithdrawal(QuestionCategory category, String title, String content) {
        return category == QuestionCategory.PRIVACY_DELETION
                && WITHDRAWAL_TITLE.equals(title)
                && WITHDRAWAL_CONTENT.equals(content)
                && SalesDomain.enabled(QuestionService.class.getClassLoader());
    }

    private final QuestionRepository questionRepository;
    private final AnswerRepository answerRepository;
    private final QuestionAttachmentRepository attachmentRepository;
    private final UserRepository userRepository;
    private final StorageService storageService;
    private final StorageMutationCoordinator storageMutationCoordinator;
    private final ApplicationEventPublisher events;

    // ── 8.1 POST /api/questions ─────────────────────────────────────────────

    @Transactional
    @com.atstudio.atstudio.service.storage.StorageReferenceMutation
    public QuestionResponse createQuestion(QuestionCreateRequest request,
                                            CustomUserDetails userDetails) {
        boolean withdrawal = salesWithdrawal(request.getCategory(), request.getTitle(), request.getContent());
        // Serialize even the first submission when no ticket row exists yet.
        User user = (withdrawal ? userRepository.findByIdForUpdate(userDetails.getId())
                : userRepository.findById(userDetails.getId()))
                .orElseThrow(() -> new BusinessException(BUSINESS_ERROR.RESOURCE_NOT_FOUND));

        boolean rights = request.getCategory().isRightsRequest();
        if (rights && request.getAttachments() != null && request.getAttachments().stream()
                .anyMatch(file -> file != null && !file.isEmpty())) {
            throw new BusinessException(BUSINESS_ERROR.INVALID_ARGUMENT);
        }
        if (withdrawal) {
            var active = questionRepository.findByUser_IdAndCategoryAndStatusInOrderByIdDesc(
                    user.getId(), request.getCategory(), ACTIVE);
            for (Question existing : active) {
                if (!existing.isPublic() && request.getTitle().equals(existing.getTitle())
                        && request.getContent().equals(existing.getContent())) {
                    return QuestionResponse.fromCreate(existing, List.of());
                }
            }
        }
        Question question = Question.builder()
                .user(user)
                .title(request.getTitle())
                .content(request.getContent())
                .category(request.getCategory())
                .isPublic(!rights && Boolean.TRUE.equals(request.getIsPublic()))
                .build();
        question = questionRepository.save(question);

        List<QuestionAttachment> attachments = saveAttachments(question, request.getAttachments());
        long ticket = question.getId();
        events.publishEvent(BillingMailEvent.inquiryReceived(user.getId(), ticket, rights));
        events.publishEvent(BillingMailEvent.operatorInquiry(ticket));

        return QuestionResponse.fromCreate(question, attachments);
    }

    // ── 8.2 POST /api/questions/{questionId}/answers ────────────────────────

    @Transactional
    public AnswerResponse createAnswer(Long questionId,
                                        AnswerCreateRequest request,
                                        CustomUserDetails userDetails) {
        Question question = findQuestionForMutation(questionId);

        // Only the question owner or ADMIN can answer
        boolean isOwner = question.getUser().getId().equals(userDetails.getId());
        boolean isAdmin = userDetails.getRole() == UserRole.ADMIN;
        if (!isOwner && !isAdmin) {
            throw new BusinessException(BUSINESS_ERROR.RESOURCE_NOT_ACCESS);
        }
        if (question.getStatus() == QuestionStatus.CLOSED
                && salesWithdrawal(question.getCategory(), question.getTitle(), question.getContent())) {
            throw new BusinessException(BUSINESS_ERROR.INVALID_STATE_TRANSITION);
        }

        User user = userRepository.findById(userDetails.getId())
                .orElseThrow(() -> new BusinessException(BUSINESS_ERROR.RESOURCE_NOT_FOUND));

        Answer answer = Answer.builder()
                .question(question)
                .user(user)
                .content(request.content())
                .build();
        answer = answerRepository.save(answer);

        // Auto-transition: ADMIN's first answer → OPEN → IN_PROGRESS
        if (isAdmin && question.getStatus() == QuestionStatus.OPEN) {
            question.updateStatus(QuestionStatus.IN_PROGRESS);
        }
        if (isAdmin && !isOwner) {
            events.publishEvent(BillingMailEvent.inquiryUpdated(question.getUser().getId(), questionId,
                    "question-answer:" + answer.getId(), "답변이 등록되었습니다."));
        }

        return AnswerResponse.from(answer);
    }

    // ── 8.3 GET /api/questions ──────────────────────────────────────────────

    public ResponseDTO<QuestionListItemResponse> getQuestions(int page, int size,
                                                              QuestionCategory category,
                                                              QuestionStatus status,
                                                              Boolean mine,
                                                              CustomUserDetails userDetails) {
        Pageable pageable = PageRequest.of(Math.max(0, page - 1), Math.max(1, size),
                Sort.by(Sort.Direction.DESC, "createdAt"));

        boolean isAdmin = userDetails.getRole() == UserRole.ADMIN;

        Specification<Question> spec = Specification.where(
                (root, query, cb) -> cb.conjunction());
        spec = addSpec(spec, QuestionSpecification.visibleTo(userDetails.getId(), isAdmin));
        spec = addSpec(spec, QuestionSpecification.hasCategory(category));
        spec = addSpec(spec, QuestionSpecification.hasStatus(status));
        if (Boolean.TRUE.equals(mine)) {
            spec = addSpec(spec, QuestionSpecification.belongsToUser(userDetails.getId()));
        }

        Page<Question> result = questionRepository.findAll(spec, pageable);

        List<QuestionListItemResponse> dataList = result.getContent().stream()
                .map(QuestionListItemResponse::from)
                .toList();
        int total = (int) result.getTotalElements();

        return ResponseDTO.<QuestionListItemResponse>builder()
                .dataList(dataList)
                .pageInfo(PageInfo.of(page, size, total, 10))
                .build();
    }

    // ── 8.4 GET /api/questions/{questionId} ─────────────────────────────────

    public QuestionResponse getQuestion(Long questionId, CustomUserDetails userDetails) {
        Question question = findQuestionById(questionId);
        checkReadAccess(question, userDetails);

        List<QuestionAttachment> attachments = attachmentRepository.findAllByQuestionId(questionId);
        List<Answer> answers = answerRepository.findAllByQuestionOrderByCreatedAtAsc(question);

        return QuestionResponse.from(question, attachments, answers);
    }

    // ── 8.5 GET /api/questions/{questionId}/attachments/{attachmentId} ──────

    public QuestionAttachmentDownload downloadAttachment(Long questionId, Long attachmentId,
                                                         CustomUserDetails userDetails) {
        Question question = findQuestionById(questionId);
        checkReadAccess(question, userDetails);

        QuestionAttachment attachment = attachmentRepository.findByIdAndQuestionId(attachmentId, questionId)
                .orElseThrow(() -> new BusinessException(BUSINESS_ERROR.RESOURCE_NOT_FOUND));

        Resource resource = storageService.loadAsResource(StorageRoot.PRIVATE, attachment.getFilePath());
        return new QuestionAttachmentDownload(resource, attachment.getOriginalName());
    }

    // ── 8.6 PUT /api/questions/{questionId}/status ──────────────────────────

    @Transactional
    public QuestionResponse updateQuestionStatus(Long questionId,
                                                  QuestionStatusUpdateRequest request) {
        Question question = findQuestionForMutation(questionId);
        question.updateStatus(request.status());
        if (request.status() == QuestionStatus.RESOLVED || request.status() == QuestionStatus.CLOSED) {
            events.publishEvent(BillingMailEvent.inquiryUpdated(question.getUser().getId(), questionId,
                    "question-status:" + questionId + ":" + request.status(),
                    request.status() == QuestionStatus.RESOLVED ? "처리 결과가 해결로 변경되었습니다." : "문의 처리가 종료되었습니다."));
        }
        return QuestionResponse.fromStatusUpdate(question);
    }

    // ── 8.7 DELETE /api/questions/{questionId} ──────────────────────────────

    @Transactional
    @com.atstudio.atstudio.service.storage.StorageReferenceMutation
    public void deleteQuestion(Long questionId, CustomUserDetails userDetails) {
        Question question = findQuestionForMutation(questionId);

        boolean isOwner = question.getUser().getId().equals(userDetails.getId());
        boolean isAdmin = userDetails.getRole() == UserRole.ADMIN;

        if (ACTIVE.contains(question.getStatus())
                && salesWithdrawal(question.getCategory(), question.getTitle(), question.getContent())) {
            throw new BusinessException(BUSINESS_ERROR.RESOURCE_NOT_ACCESS);
        }
        // Ordinary questions retain the existing owner and administrator rules.
        if (!isAdmin && !(isOwner && question.getStatus() == QuestionStatus.OPEN)) {
            throw new BusinessException(BUSINESS_ERROR.RESOURCE_NOT_ACCESS);
        }

        // Delete children first to avoid FK constraint violation (CR-C-001)
        List<QuestionAttachment> attachments = attachmentRepository.findAllByQuestionId(questionId);
        storageMutationCoordinator.deleteAfterCommit(
                StorageDomain.QUESTION,
                StorageRoot.PRIVATE,
                attachments.stream().map(QuestionAttachment::getFilePath).toList());
        attachmentRepository.deleteAllByQuestion(question);
        answerRepository.deleteAllByQuestion(question);
        questionRepository.delete(question);
    }

    // ── helpers ─────────────────────────────────────────────────────────────

    private Question findQuestionById(Long questionId) {
        return questionRepository.findById(questionId)
                .orElseThrow(() -> new BusinessException(BUSINESS_ERROR.RESOURCE_NOT_FOUND));
    }

    private Question findQuestionForMutation(Long questionId) {
        // Lock before loading a managed entity. A stale OPEN answer must never undo closure.
        if (SalesDomain.enabled(QuestionService.class.getClassLoader())) {
            return questionRepository.findByIdAndCategoryAndTitleAndContent(questionId,
                    QuestionCategory.PRIVACY_DELETION, WITHDRAWAL_TITLE, WITHDRAWAL_CONTENT)
                    .orElseGet(() -> findQuestionById(questionId));
        }
        return findQuestionById(questionId);
    }

    private void checkReadAccess(Question question, CustomUserDetails userDetails) {
        if (question.isPublic()) return;
        boolean isOwner = question.getUser().getId().equals(userDetails.getId());
        boolean isAdmin = userDetails.getRole() == UserRole.ADMIN;
        if (!isOwner && !isAdmin) {
            throw new BusinessException(BUSINESS_ERROR.RESOURCE_NOT_ACCESS);
        }
    }

    private List<QuestionAttachment> saveAttachments(Question question,
                                                      List<MultipartFile> files) {
        if (files == null || files.isEmpty()) return List.of();

        List<MultipartFile> nonEmptyFiles = files.stream()
                .filter(file -> file != null && !file.isEmpty())
                .toList();
        List<String> storedPaths = storageMutationCoordinator.storeAll(
                StorageDomain.QUESTION,
                StorageRoot.PRIVATE,
                nonEmptyFiles,
                "questions/attachments");
        List<QuestionAttachment> attachments = new ArrayList<>();
        for (int index = 0; index < nonEmptyFiles.size(); index++) {
            MultipartFile file = nonEmptyFiles.get(index);
            QuestionAttachment attachment = QuestionAttachment.builder()
                    .question(question)
                    .originalName(file.getOriginalFilename())
                    .filePath(storedPaths.get(index))
                    .fileSize(file.getSize())
                    .build();
            attachments.add(attachmentRepository.save(attachment));
        }
        return attachments;
    }

    private Specification<Question> addSpec(Specification<Question> base,
                                             Specification<Question> other) {
        return other != null ? base.and(other) : base;
    }
}
