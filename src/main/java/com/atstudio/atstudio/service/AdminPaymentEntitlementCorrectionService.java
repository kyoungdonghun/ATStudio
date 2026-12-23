package com.atstudio.atstudio.service;

import com.atstudio.atstudio.common.dto.ResponseDTO;
import com.atstudio.atstudio.common.dto.PageInfo;
import com.atstudio.atstudio.common.exception.BUSINESS_ERROR;
import com.atstudio.atstudio.common.exception.BusinessException;
import com.atstudio.atstudio.dto.payment.AdminPaymentEntitlementCorrectionApproveRequest;
import com.atstudio.atstudio.dto.payment.AdminPaymentEntitlementCorrectionExecuteRequest;
import com.atstudio.atstudio.dto.payment.AdminPaymentEntitlementCorrectionPreviewResponse;
import com.atstudio.atstudio.dto.payment.AdminPaymentEntitlementCorrectionRequest;
import com.atstudio.atstudio.dto.payment.AdminPaymentEntitlementCorrectionResponse;
import com.atstudio.atstudio.entity.BillingAgreement;
import com.atstudio.atstudio.entity.PaymentEntitlementCorrection;
import com.atstudio.atstudio.entity.PaymentRefund;
import com.atstudio.atstudio.entity.Subscription;
import com.atstudio.atstudio.entity.User;
import com.atstudio.atstudio.entity.UserSubscription;
import com.atstudio.atstudio.entity.enums.BillingAgreementStatus;
import com.atstudio.atstudio.entity.enums.PaymentEntitlementCorrectionStatus;
import com.atstudio.atstudio.entity.enums.PaymentOperationAuditAction;
import com.atstudio.atstudio.entity.enums.PaymentOrderStatus;
import com.atstudio.atstudio.entity.enums.PaymentProviderType;
import com.atstudio.atstudio.entity.enums.PaymentPurpose;
import com.atstudio.atstudio.entity.enums.PaymentRefundStatus;
import com.atstudio.atstudio.entity.enums.SubscriptionStatus;
import com.atstudio.atstudio.entity.enums.UserRole;
import com.atstudio.atstudio.repository.BillingAgreementRepository;
import com.atstudio.atstudio.repository.PaymentEntitlementCorrectionRepository;
import com.atstudio.atstudio.repository.PaymentOrderRepository;
import com.atstudio.atstudio.repository.PaymentRefundRepository;
import com.atstudio.atstudio.repository.SubscriptionRepository;
import com.atstudio.atstudio.repository.UserRepository;
import com.atstudio.atstudio.repository.UserSubscriptionRepository;
import com.atstudio.atstudio.security.CustomUserDetails;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.context.ApplicationEventPublisher;
import lombok.RequiredArgsConstructor;
import org.springframework.data.domain.Page;
import org.springframework.data.domain.PageRequest;
import org.springframework.data.domain.Pageable;
import org.springframework.data.domain.Sort;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.time.LocalDate;
import java.time.LocalDateTime;
import java.util.Objects;
import java.util.Set;

@Service
@RequiredArgsConstructor
@Transactional(readOnly = true)
public class AdminPaymentEntitlementCorrectionService {

    private static final PaymentProviderType RECURRING_PROVIDER = PaymentProviderType.TOSS;
    private static final Set<PaymentEntitlementCorrectionStatus> NON_TERMINAL_CORRECTION_STATUSES = Set.of(
            PaymentEntitlementCorrectionStatus.REQUESTED,
            PaymentEntitlementCorrectionStatus.APPROVED,
            PaymentEntitlementCorrectionStatus.PROCESSING);
    private static final Set<PaymentPurpose> PROVIDER_CHARGE_PURPOSES = Set.of(
            PaymentPurpose.SUBSCRIBE,
            PaymentPurpose.UPGRADE,
            PaymentPurpose.RENEWAL);
    private static final Set<PaymentOrderStatus> PROVIDER_OUTCOME_PENDING_STATUSES = Set.of(
            PaymentOrderStatus.PROCESSING,
            PaymentOrderStatus.PROVIDER_SUCCEEDED,
            PaymentOrderStatus.PENDING_PROVIDER_CONFIRMATION);

    private final PaymentEntitlementCorrectionRepository correctionRepository;
    private final PaymentRefundRepository paymentRefundRepository;
    private final PaymentOrderRepository paymentOrderRepository;
    private final SubscriptionRepository subscriptionRepository;
    private final UserSubscriptionRepository userSubscriptionRepository;
    private final BillingAgreementRepository billingAgreementRepository;
    private final UserRepository userRepository;
    private final PaymentOperationAuditLogService auditLogService;
    private final ApplicationEventPublisher events;
    @Value("${app.mail.billing.enabled:false}")
    private boolean billingMailEnabled;
    @org.springframework.beans.factory.annotation.Autowired(required = false)
    private PeriodCorrection periodCorrection;

    public ResponseDTO<AdminPaymentEntitlementCorrectionResponse> listCorrections(int page, int size) {
        Pageable pageable = PageRequest.of(Math.max(0, page - 1), Math.max(1, size),
                Sort.by(Sort.Direction.DESC, "createdAt"));
        Page<AdminPaymentEntitlementCorrectionResponse> result =
                correctionRepository.findAllByOrderByCreatedAtDesc(pageable)
                        .map(AdminPaymentEntitlementCorrectionResponse::from);
        return ResponseDTO.<AdminPaymentEntitlementCorrectionResponse>builder()
                .dataList(result.getContent())
                .pageInfo(PageInfo.of(page, size, (int) result.getTotalElements(), 10))
                .build();
    }

    public ResponseDTO<AdminPaymentEntitlementCorrectionResponse> getCorrection(Long correctionId) {
        PaymentEntitlementCorrection correction = correctionRepository.findDetailedById(correctionId)
                .orElseThrow(() -> new BusinessException(BUSINESS_ERROR.RESOURCE_NOT_FOUND));
        return ResponseDTO.<AdminPaymentEntitlementCorrectionResponse>builder()
                .data(AdminPaymentEntitlementCorrectionResponse.from(correction))
                .build();
    }

    public ResponseDTO<AdminPaymentEntitlementCorrectionPreviewResponse> previewCorrection(
            AdminPaymentEntitlementCorrectionRequest request) {
        PaymentRefund refund = findRefund(request.paymentRefundId());
        Subscription targetSubscription = findTargetSubscription(request.targetSubscriptionId());
        UserSubscription current = refund.getSubscriptionPayment().getUserSubscription();
        BillingAgreement agreement = billingAgreementRepository.findByUserAndProvider(
                        refund.getUser(),
                        RECURRING_PROVIDER)
                .orElse(null);

        CorrectionIssue issue = validateTarget(refund, current, targetSubscription, request, agreement);
        return ResponseDTO.<AdminPaymentEntitlementCorrectionPreviewResponse>builder()
                .data(AdminPaymentEntitlementCorrectionPreviewResponse.of(
                        refund,
                        current,
                        targetSubscription,
                        request,
                        agreement,
                        issue == null,
                        issue == null ? null : issue.reason()))
                .build();
    }

    @Transactional
    public ResponseDTO<AdminPaymentEntitlementCorrectionResponse> createCorrection(
            CustomUserDetails actorDetails,
            AdminPaymentEntitlementCorrectionRequest request) {
        PaymentRefund refund = findRefund(request.paymentRefundId());
        Subscription targetSubscription = findTargetSubscription(request.targetSubscriptionId());
        UserSubscription linkedSubscription = refund.getSubscriptionPayment().getUserSubscription();
        BillingAgreement agreement = lockAgreementForUser(refund.getUser());
        UserSubscription current = userSubscriptionRepository.findByIdForUpdate(linkedSubscription.getId())
                .orElseThrow(() -> new BusinessException(BUSINESS_ERROR.SUBSCRIPTION_NOT_FOUND));
        assertNoProviderOutcomePending(agreement);
        if (correctionRepository.existsByPaymentRefund_IdAndUserSubscription_IdAndStatusIn(
                refund.getId(), current.getId(), NON_TERMINAL_CORRECTION_STATUSES)) {
            throw new BusinessException(BUSINESS_ERROR.RESOURCE_DUPLICATE);
        }
        validateCorrectable(refund, current, targetSubscription, request, agreement);
        User actor = resolveActor(actorDetails);

        PaymentEntitlementCorrection correction = correctionRepository.save(PaymentEntitlementCorrection.builder()
                .paymentRefund(refund)
                .subscriptionPayment(refund.getSubscriptionPayment())
                .paymentOrder(refund.getPaymentOrder())
                .userSubscription(current)
                .user(refund.getUser())
                .provider(refund.getProvider())
                .beforeSubscription(current.getSubscription())
                .beforeBillingCycle(current.getBillingCycle())
                .beforeStatus(current.getStatus())
                .beforeExpiresAt(current.getExpiresAt())
                .beforePendingSubscription(current.getPendingSubscription())
                .beforePendingBillingCycle(current.getPendingBillingCycle())
                .targetSubscription(targetSubscription)
                .targetBillingCycle(request.targetBillingCycle())
                .targetStatus(request.targetStatus())
                .targetExpiresAt(request.targetExpiresAt())
                .clearPendingChange(request.clearPendingChange())
                .cancelBillingAgreement(request.cancelBillingAgreement())
                .beforeBillingAgreementStatus(agreement == null ? null : agreement.getStatus())
                .afterBillingAgreementStatus(agreement == null ? null : agreement.getStatus())
                .reasonNote(request.reasonNote())
                .requestedBy(actor)
                .build());
        auditLogService.recordPaymentEntitlementCorrectionEvent(
                actorDetails,
                correction,
                PaymentOperationAuditAction.PAYMENT_ENTITLEMENT_CORRECTION_REQUESTED,
                null,
                correction.getStatus(),
                request.reasonNote());
        return ResponseDTO.<AdminPaymentEntitlementCorrectionResponse>builder()
                .data(AdminPaymentEntitlementCorrectionResponse.from(correction))
                .build();
    }

    @Transactional
    public ResponseDTO<AdminPaymentEntitlementCorrectionResponse> approveCorrection(
            Long correctionId,
            CustomUserDetails actorDetails,
            AdminPaymentEntitlementCorrectionApproveRequest request) {
        PaymentEntitlementCorrection correction = findCorrectionForUpdate(correctionId);
        if (correction.getStatus() != PaymentEntitlementCorrectionStatus.REQUESTED) {
            throw new BusinessException(BUSINESS_ERROR.INVALID_STATE_TRANSITION);
        }
        PaymentEntitlementCorrectionStatus beforeStatus = correction.getStatus();
        PaymentOperationAuditAction action = correction.approve(resolveActor(actorDetails));
        auditLogService.recordPaymentEntitlementCorrectionEvent(
                actorDetails,
                correction,
                action,
                beforeStatus,
                correction.getStatus(),
                request.note());
        return ResponseDTO.<AdminPaymentEntitlementCorrectionResponse>builder()
                .data(AdminPaymentEntitlementCorrectionResponse.from(correction))
                .build();
    }

    @Transactional
    public ResponseDTO<AdminPaymentEntitlementCorrectionResponse> executeCorrection(
            Long correctionId,
            CustomUserDetails actorDetails,
            AdminPaymentEntitlementCorrectionExecuteRequest request) {
        PaymentEntitlementCorrection correction = findCorrectionForUpdate(correctionId);
        if (correction.getStatus() == PaymentEntitlementCorrectionStatus.SUCCEEDED) {
            resolveActor(actorDetails);
            return ResponseDTO.<AdminPaymentEntitlementCorrectionResponse>builder()
                    .data(AdminPaymentEntitlementCorrectionResponse.from(correction))
                    .build();
        }
        if (correction.getStatus() != PaymentEntitlementCorrectionStatus.APPROVED) {
            throw new BusinessException(BUSINESS_ERROR.INVALID_STATE_TRANSITION);
        }

        BillingAgreement agreement = lockAgreementForUser(correction.getUser());
        UserSubscription current = userSubscriptionRepository.findByIdForUpdate(
                        correction.getUserSubscription().getId())
                .orElseThrow(() -> new BusinessException(BUSINESS_ERROR.SUBSCRIPTION_NOT_FOUND));
        if (!matchesBeforeState(current, correction)
                || !matchesBeforeAgreementState(agreement, correction)) {
            throw new BusinessException(BUSINESS_ERROR.INVALID_STATE_TRANSITION);
        }
        assertNoProviderOutcomePending(agreement);

        Subscription target = subscriptionRepository.findByIdForUpdate(correction.getTargetSubscription().getId())
                .orElseThrow(() -> new BusinessException(BUSINESS_ERROR.SUBSCRIPTION_NOT_FOUND));
        CorrectionIssue issue;
        if (periodCorrection == null) {
            var approved = new AdminPaymentEntitlementCorrectionRequest(correction.getPaymentRefund().getId(),
                    target.getId(), correction.getTargetBillingCycle(), correction.getTargetStatus(),
                    correction.getTargetExpiresAt(), correction.isClearPendingChange(),
                    correction.isCancelBillingAgreement(), correction.getReasonNote());
            issue = validateTarget(correction.getPaymentRefund(), current, target, approved, agreement);
        } else {
            // Paid periods use their own date and disposition rules. A past order never assigns today's plan.
            issue = planIssue(correction.getPaymentRefund(), target);
            if (issue == null && correction.getTargetStatus() == SubscriptionStatus.CANCELLED
                    && correction.getTargetExpiresAt().isBefore(LocalDate.now(PilotAccess.SEOUL))
                    && correction.getTargetExpiresAt().isBefore(current.getExpiresAt())
                    && correction.isCancelBillingAgreement() && correction.isClearPendingChange()) {
                issue = elapsedTarget();
            }
        }
        if (issue != null && issue.finalCode() == null) {
            throw new BusinessException(BUSINESS_ERROR.INVALID_STATE_TRANSITION);
        }
        User actor = resolveActor(actorDetails);
        if (issue != null && (periodCorrection == null || periodCorrection.targetsCurrentPeriod(correction, current))) {
            var action = correction.markFailed(issue.finalCode(), issue.reason());
            auditLogService.recordPaymentEntitlementCorrectionEvent(actorDetails, correction, action,
                    PaymentEntitlementCorrectionStatus.APPROVED, correction.getStatus(), issue.finalCode());
            return ResponseDTO.<AdminPaymentEntitlementCorrectionResponse>builder()
                    .data(AdminPaymentEntitlementCorrectionResponse.from(correction)).build();
        }

        PaymentEntitlementCorrectionStatus beforeProcessing = correction.getStatus();
        PaymentOperationAuditAction processingAction = correction.markProcessing(actor);
        auditLogService.recordPaymentEntitlementCorrectionEvent(
                actorDetails,
                correction,
                processingAction,
                beforeProcessing,
                correction.getStatus(),
                request.note());

        PaymentEntitlementCorrectionStatus beforeResult = correction.getStatus();
        boolean currentOrder = periodCorrection == null || periodCorrection.apply(correction, current);
        if (currentOrder) current.applyEntitlementCorrection(
                correction.getTargetSubscription(),
                correction.getTargetBillingCycle(),
                correction.getTargetStatus(),
                correction.getTargetExpiresAt(),
                correction.isClearPendingChange());

        BillingAgreementStatus afterAgreementStatus = correction.getBeforeBillingAgreementStatus();
        if (currentOrder && correction.isCancelBillingAgreement()) {
            if (agreement != null && agreement.canCancelLocally()) {
                agreement.cancel();
            }
            afterAgreementStatus = agreement == null ? null : agreement.getStatus();
        }

        PaymentOperationAuditAction resultAction = correction.markSucceeded(afterAgreementStatus);
        if (currentOrder && billingMailEnabled) {
            events.publishEvent(BillingNotices.change(current, agreement, "refund-correction-" + correction.getId(),
                    "환불 후 이용권 조정이 적용되었습니다. 이전 이용권 " + BillingNotices.plan(
                            correction.getBeforeSubscription(), correction.getBeforeBillingCycle())));
        }
        auditLogService.recordPaymentEntitlementCorrectionEvent(
                actorDetails,
                correction,
                resultAction,
                beforeResult,
                correction.getStatus(),
                null);
        return ResponseDTO.<AdminPaymentEntitlementCorrectionResponse>builder()
                .data(AdminPaymentEntitlementCorrectionResponse.from(correction))
                .build();
    }

    private PaymentRefund findRefund(Long refundId) {
        return paymentRefundRepository.findWithGraphById(refundId)
                .orElseThrow(() -> new BusinessException(BUSINESS_ERROR.RESOURCE_NOT_FOUND));
    }

    private Subscription findTargetSubscription(Long subscriptionId) {
        return subscriptionRepository.findById(subscriptionId)
                .orElseThrow(() -> new BusinessException(BUSINESS_ERROR.SUBSCRIPTION_NOT_FOUND));
    }

    private PaymentEntitlementCorrection findCorrectionForUpdate(Long correctionId) {
        return correctionRepository.findByIdForUpdate(correctionId)
                .orElseThrow(() -> new BusinessException(BUSINESS_ERROR.RESOURCE_NOT_FOUND));
    }

    private void validateCorrectable(
            PaymentRefund refund,
            UserSubscription current,
            Subscription targetSubscription,
            AdminPaymentEntitlementCorrectionRequest request,
            BillingAgreement agreement) {
        CorrectionIssue issue = validateTarget(refund, current, targetSubscription, request, agreement);
        if (issue != null) {
            throw new BusinessException(
                    BUSINESS_ERROR.INVALID_ARGUMENT,
                    new IllegalStateException(issue.reason()));
        }
    }

    // Only an explicit final code may close an approved correction. All other issues keep it on hold.
    private record CorrectionIssue(String reason, String finalCode) {
        CorrectionIssue(String reason) {
            this(reason, null);
        }
    }

    private CorrectionIssue validateTarget(
            PaymentRefund refund,
            UserSubscription current,
            Subscription targetSubscription,
            AdminPaymentEntitlementCorrectionRequest request,
            BillingAgreement agreement) {
        if (refund.getStatus() != PaymentRefundStatus.SUCCEEDED) {
            return new CorrectionIssue("Only succeeded refund records can receive entitlement correction.");
        }
        if (current == null || current.getUser() == null || current.getSubscription() == null) {
            return new CorrectionIssue("Linked user subscription is missing required state.");
        }
        if (!Objects.equals(refund.getUser().getId(), current.getUser().getId())) {
            return new CorrectionIssue("Refund owner and subscription owner do not match.");
        }
        CorrectionIssue planIssue = planIssue(refund, targetSubscription);
        if (planIssue != null) return planIssue;
        if (periodCorrection != null) {
            String reason = periodCorrection.invalidReason(refund, current, request);
            return reason == null ? null : new CorrectionIssue(reason);
        }
        if (request.targetStatus() == SubscriptionStatus.EXPIRED
                && request.targetExpiresAt().isAfter(LocalDate.now())) {
            return new CorrectionIssue("Expired subscriptions must not have a future expiration date.");
        }
        if (request.targetStatus() != SubscriptionStatus.EXPIRED
                && request.targetExpiresAt().isBefore(LocalDate.now())) {
            return elapsedTarget();
        }
        if (isNoOp(current, request, targetSubscription, agreement)) {
            return new CorrectionIssue("Entitlement correction target is identical to the current subscription state.");
        }
        return null;
    }

    private CorrectionIssue elapsedTarget() {
        return new CorrectionIssue("Active or cancelled subscriptions must not have a past expiration date.",
                "TARGET_EXPIRY_ELAPSED");
    }

    private CorrectionIssue planIssue(PaymentRefund refund, Subscription targetSubscription) {
        if (targetSubscription.getUserType() != refund.getUser().getUserType()) {
            return new CorrectionIssue("Target subscription user type does not match refund owner.",
                    "TARGET_USER_TYPE_MISMATCH");
        }
        if (!targetSubscription.isActive()) {
            return new CorrectionIssue("Target subscription is inactive.", "TARGET_PLAN_INACTIVE");
        }
        return null;
    }

    private boolean isNoOp(
            UserSubscription current,
            AdminPaymentEntitlementCorrectionRequest request,
            Subscription targetSubscription,
            BillingAgreement agreement) {
        boolean sameState = Objects.equals(current.getSubscription().getId(), targetSubscription.getId())
                && current.getBillingCycle() == request.targetBillingCycle()
                && current.getStatus() == request.targetStatus()
                && Objects.equals(current.getExpiresAt(), request.targetExpiresAt());
        boolean pendingNoOp = !request.clearPendingChange()
                || (current.getPendingSubscription() == null && current.getPendingBillingCycle() == null);
        boolean agreementNoOp = !request.cancelBillingAgreement() || agreement == null || !agreement.canCancelLocally();
        return sameState && pendingNoOp && agreementNoOp;
    }

    private boolean matchesBeforeState(
            UserSubscription current,
            PaymentEntitlementCorrection correction) {
        return sameEntityId(current.getSubscription(), correction.getBeforeSubscription())
                && current.getBillingCycle() == correction.getBeforeBillingCycle()
                && current.getStatus() == correction.getBeforeStatus()
                && Objects.equals(current.getExpiresAt(), correction.getBeforeExpiresAt())
                && sameEntityId(current.getPendingSubscription(), correction.getBeforePendingSubscription())
                && current.getPendingBillingCycle() == correction.getBeforePendingBillingCycle();
    }

    private boolean matchesBeforeAgreementState(
            BillingAgreement agreement,
            PaymentEntitlementCorrection correction) {
        BillingAgreementStatus expected = correction.getBeforeBillingAgreementStatus();
        if (agreement == null) {
            return expected == null;
        }
        if (expected == null || agreement.getStatus() != expected) {
            return false;
        }

        LocalDateTime correctionCreatedAt = correction.getCreatedAt();
        LocalDateTime agreementUpdatedAt = agreement.getUpdatedAt();
        return correctionCreatedAt != null
                && agreementUpdatedAt != null
                && agreementUpdatedAt.isBefore(correctionCreatedAt);
    }

    private BillingAgreement lockAgreementForUser(User user) {
        return billingAgreementRepository.findByUserIDAndProviderForUpdate(
                        user.getId(),
                        RECURRING_PROVIDER)
                .orElse(null);
    }

    private void assertNoProviderOutcomePending(BillingAgreement agreement) {
        if (agreement != null && paymentOrderRepository
                .existsByBillingAgreementAndPurposeInAndStatusIn(
                        agreement,
                        PROVIDER_CHARGE_PURPOSES,
                        PROVIDER_OUTCOME_PENDING_STATUSES)) {
            throw new BusinessException(BUSINESS_ERROR.PAYMENT_ORDER_INVALID_STATE);
        }
    }

    private boolean sameEntityId(Subscription left, Subscription right) {
        if (left == null || right == null) {
            return left == right;
        }
        return Objects.equals(left.getId(), right.getId());
    }

    private User resolveActor(CustomUserDetails actorDetails) {
        if (actorDetails == null || actorDetails.getId() == null || actorDetails.getRole() != UserRole.ADMIN
                || !actorDetails.isEnabled()) {
            throw new BusinessException(BUSINESS_ERROR.RESOURCE_NOT_ACCESS);
        }
        return userRepository.findByIdForUpdate(actorDetails.getId())
                .filter(actor -> !actor.isDeleted() && actor.getRole() == UserRole.ADMIN)
                .orElseThrow(() -> new BusinessException(BUSINESS_ERROR.RESOURCE_NOT_ACCESS));
    }
}
