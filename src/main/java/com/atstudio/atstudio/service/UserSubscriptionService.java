package com.atstudio.atstudio.service;

import com.atstudio.atstudio.common.dto.PageInfo;
import com.atstudio.atstudio.common.dto.ResponseDTO;
import com.atstudio.atstudio.common.exception.BUSINESS_ERROR;
import com.atstudio.atstudio.common.exception.BusinessException;
import com.atstudio.atstudio.dto.subscription.ChangeSubscriptionRequest;
import com.atstudio.atstudio.dto.subscription.ChangeSubscriptionResponse;
import com.atstudio.atstudio.dto.subscription.SubscriptionResponse;
import com.atstudio.atstudio.dto.subscription.UserSubscriptionResponse;
import com.atstudio.atstudio.entity.BillingAgreement;
import com.atstudio.atstudio.entity.PaymentOrder;
import com.atstudio.atstudio.entity.Subscription;
import com.atstudio.atstudio.entity.SubscriptionPayment;
import com.atstudio.atstudio.entity.User;
import com.atstudio.atstudio.entity.UserSubscription;
import com.atstudio.atstudio.entity.enums.BillingAgreementStatus;
import com.atstudio.atstudio.entity.enums.BillingCycle;
import com.atstudio.atstudio.entity.enums.PaymentProviderType;
import com.atstudio.atstudio.entity.enums.PaymentPurpose;
import com.atstudio.atstudio.entity.enums.PaymentStatus;
import com.atstudio.atstudio.entity.enums.SubscriptionStatus;
import com.atstudio.atstudio.repository.BillingAgreementRepository;
import com.atstudio.atstudio.repository.PaymentOrderRepository;
import com.atstudio.atstudio.repository.SubscriptionPaymentRepository;
import com.atstudio.atstudio.repository.SubscriptionRepository;
import com.atstudio.atstudio.repository.UserRepository;
import com.atstudio.atstudio.repository.UserSubscriptionRepository;
import com.atstudio.atstudio.security.CustomUserDetails;
import com.atstudio.atstudio.service.payment.billing.BillingKeyCrypto;
import com.atstudio.atstudio.service.payment.provider.recurring.BillingChargeCommand;
import com.atstudio.atstudio.service.payment.provider.recurring.BillingChargeResult;
import com.atstudio.atstudio.service.payment.provider.recurring.RecurringPaymentProvider;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.context.ApplicationEventPublisher;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.data.domain.Page;
import org.springframework.data.domain.PageRequest;
import org.springframework.data.domain.Pageable;
import org.springframework.data.domain.Sort;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Propagation;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.transaction.support.TransactionTemplate;

import java.math.BigDecimal;
import java.math.RoundingMode;
import java.time.LocalDate;
import java.time.LocalDateTime;
import java.time.temporal.ChronoUnit;
import java.util.List;
import java.util.Locale;
import java.util.UUID;
import java.util.Objects;
import java.util.Set;

@Service
@Transactional(readOnly = true)
@RequiredArgsConstructor
@Slf4j
public class UserSubscriptionService {
    @org.springframework.beans.factory.annotation.Autowired(required = false)
    private OrderEvidence evidence;

    private LocalDateTime now() {
        return evidence == null ? LocalDateTime.now() : LocalDateTime.now(PilotAccess.SEOUL);
    }

    private LocalDate today() {
        return now().toLocalDate();
    }
    @org.springframework.beans.factory.annotation.Autowired(required = false)
    private B2TrialService trial;

    private static final PaymentProviderType RECURRING_PROVIDER = PaymentProviderType.TOSS;
    private static final int PAYMENT_EXPIRY_MINUTES = 10;
    private static final String CHANGE_TYPE_UPGRADE = "UPGRADE";
    private static final String CHANGE_TYPE_SCHEDULED_CHANGE = "SCHEDULED_CHANGE";
    private static final String CHANGE_TYPE_NO_CHANGE = "NO_CHANGE";

    private final UserSubscriptionRepository userSubscriptionRepository;
    private final SubscriptionRepository subscriptionRepository;
    private final UserRepository userRepository;
    private final BillingAgreementRepository billingAgreementRepository;
    private final PaymentOrderRepository paymentOrderRepository;
    private final SubscriptionPaymentRepository subscriptionPaymentRepository;
    private final BillingKeyCrypto billingKeyCrypto;
    private final PaymentReceiptEvidenceService paymentReceiptEvidenceService;
    private final TransactionTemplate transactionTemplate;
    private final PaymentCommandTransactionService paymentCommandTransactionService;
    private final SubscriptionUpgradePaymentExecutor subscriptionUpgradePaymentExecutor;
    private final List<RecurringPaymentProvider> recurringProviders;
    private final ApplicationEventPublisher events;
    private final PricingConsentService pricing;
    @Value("${app.mail.billing.enabled:false}")
    private boolean billingMailEnabled;

    // 6.4 GET /api/user-subscriptions/me
    public UserSubscriptionResponse getMySubscription(CustomUserDetails userDetails) {
        User user = findUser(userDetails);
        boolean b2 = com.atstudio.atstudio.config.B2TestRelease.packaged()
                && user.getRole() != com.atstudio.atstudio.entity.enums.UserRole.ADMIN;
        LocalDate today = b2 ? trial.today() : today();
        boolean pilotGrantProtected = b2 && trial.requireDownloadAndCheckPilotProtection(user.getId(), today);
        UserSubscription userSubscription = userSubscriptionRepository
                .findActiveByUser(user, today)
                .orElseThrow(() -> new BusinessException(BUSINESS_ERROR.NO_ACTIVE_SUBSCRIPTION));
        return UserSubscriptionResponse.from(userSubscription, pilotGrantProtected);
    }

    // 6.5 GET /api/user-subscriptions
    public ResponseDTO<UserSubscriptionResponse> listAll(int page, int size) {
        Pageable pageable = PageRequest.of(Math.max(0, page - 1), Math.max(1, size),
                Sort.by(Sort.Direction.DESC, "createdAt"));

        Page<UserSubscription> result = userSubscriptionRepository.findAll(pageable);
        boolean b2 = com.atstudio.atstudio.config.B2TestRelease.packaged();
        Set<Long> protectedIds = b2
                ? trial.protectedPilotGrantIds(result.getContent().stream().map(UserSubscription::getId).toList())
                : Set.of();
        List<UserSubscriptionResponse> dataList = result.getContent().stream()
                .map(row -> UserSubscriptionResponse.from(row, b2 ? protectedIds.contains(row.getId()) : null))
                .toList();
        int total = (int) result.getTotalElements();

        return ResponseDTO.<UserSubscriptionResponse>builder()
                .dataList(dataList)
                .pageInfo(PageInfo.of(page, size, total, 10))
                .build();
    }

    // 6.7 PUT /api/user-subscriptions/me
    @Transactional(propagation = Propagation.NEVER)
    public ChangeSubscriptionResponse changeSubscription(
            CustomUserDetails userDetails,
            ChangeSubscriptionRequest request,
            boolean requirePreview) {
        if (com.atstudio.atstudio.config.B2TestRelease.packaged()) trial.requireBilling(userDetails.getId());
        SubscriptionChangePlan plan = transactionTemplate.execute(
                status -> planSubscriptionChange(userDetails, request, requirePreview));
        if (plan == null) {
            throw new IllegalStateException("Subscription change planning returned no result.");
        }
        if (plan.localResponse() != null) {
            return plan.localResponse();
        }
        return processChargedUpgrade(plan.userID(), plan.claim());
    }

    @Transactional(propagation = Propagation.NEVER)
    ChangeSubscriptionResponse changeSubscription(CustomUserDetails userDetails, ChangeSubscriptionRequest request) {
        return changeSubscription(userDetails, request, false);
    }

    private SubscriptionChangePlan planSubscriptionChange(
            CustomUserDetails userDetails,
            ChangeSubscriptionRequest request,
            boolean requirePreview) {
        User user = findUser(userDetails);
        BillingAgreement agreement = lockAgreementOrNull(user);
        UserSubscription current = userSubscriptionRepository
                .findActiveByUserForUpdate(user, today())
                .orElseThrow(() -> new BusinessException(BUSINESS_ERROR.NO_ACTIVE_SUBSCRIPTION));

        Subscription newPlan = subscriptionRepository.findByIdForUpdate(request.subscriptionId())
                .orElseThrow(() -> new BusinessException(BUSINESS_ERROR.SUBSCRIPTION_NOT_FOUND));

        if (!newPlan.isActive()) {
            throw new BusinessException(BUSINESS_ERROR.PAYMENT_ORDER_INVALID_STATE);
        }
        if (evidence != null) {
            evidence.checkChange(current);
            if (user.isDeleted() || agreement == null || agreement.getRenewalRetryAt()!=null
                    || agreement.getBillingKeyCleanupStatus()!=com.atstudio.atstudio.entity.enums.BillingKeyCleanupStatus.NONE) {
                throw new BusinessException(BUSINESS_ERROR.PAYMENT_ORDER_INVALID_STATE);
            }
        }
        if (newPlan.getUserType() != user.getUserType()) {
            throw new BusinessException(BUSINESS_ERROR.SUBSCRIPTION_USER_TYPE_MISMATCH);
        }

        boolean isUpgrade = newPlan.getPriceMonthly().compareTo(current.getSubscription().getPriceMonthly()) > 0;
        BigDecimal proratedAmount = isUpgrade ? calculateProratedUpgradeAmount(current, newPlan) : BigDecimal.ZERO;
        if ((requirePreview && !isSamePlanAndCycle(current, newPlan, request.billingCycle())
                && (request.quotedAmount() == null || request.quotedProratedAmount() == null))
                || (request.quotedAmount() != null
                && request.quotedAmount().compareTo(newPlan.priceFor(request.billingCycle())) != 0)
                || (request.quotedProratedAmount() != null
                && request.quotedProratedAmount().compareTo(proratedAmount) != 0)) {
            throw new BusinessException(BUSINESS_ERROR.PAYMENT_AMOUNT_MISMATCH);
        }

        if (isSamePlanAndCycle(current, newPlan, request.billingCycle())) {
            validateNoUnresolvedMonetaryCommand(agreement);
            boolean scheduleCleared = current.hasPending();
            boolean resumed = current.getStatus() == SubscriptionStatus.CANCELLED;
            reactivateIfCancelled(agreement, current);
            current.clearPendingChange();
            if (scheduleCleared || resumed) {
                publishChange(current, agreement, "현재 이용권으로 자동 갱신을 유지합니다.");
            }
            return SubscriptionChangePlan.local(new ChangeSubscriptionResponse(
                    SubscriptionResponse.from(current.getSubscription()),
                    current.getBillingCycle().name(),
                    current.getStatus().name(),
                    CHANGE_TYPE_NO_CHANGE,
                    BigDecimal.ZERO,
                    current.getStartedAt(),
                    current.getExpiresAt()
            ));
        }

        if (!newPlan.getId().equals(current.renewalSubscription().getId())
                || request.billingCycle() != current.renewalBillingCycle()) {
            pricing.recordSelectedPlan(user.getId(), newPlan, request.billingCycle(), request.priceVersion(), request.quotedAmount());
        }
        if (isUpgrade) {
            if (requiresImmediateCharge(proratedAmount)) {
                var claim = paymentCommandTransactionService.claimPlannedUpgrade(
                        user.getId(), current.getId(), newPlan.getId(), request.billingCycle(), now());
                if (claim.action() == PaymentCommandTransactionService.UpgradeAction.CALL_PROVIDER
                        && proratedAmount.compareTo(claim.amount()) != 0) {
                    throw new BusinessException(BUSINESS_ERROR.PAYMENT_AMOUNT_MISMATCH);
                }
                return new SubscriptionChangePlan(user.getId(), claim, null);
            }

            validateNoUnresolvedMonetaryCommand(agreement);
            validateReusableBillingAgreement(agreement, current);
            reactivateIfCancelled(agreement, current);
            current.upgradeKeepingPeriod(newPlan, request.billingCycle());
            if (evidence != null) {
                PaymentOrder change = PaymentOrder.builder()
                        .orderId(generateUpgradeOrderId()).user(user).purpose(PaymentPurpose.UPGRADE)
                        .provider(RECURRING_PROVIDER).subscription(newPlan).userSubscription(current)
                        .billingAgreement(agreement).billingCycle(current.getBillingCycle())
                        .upgradeTargetBillingCycle(request.billingCycle())
                        .amount(BigDecimal.ZERO).expiresAt(now().plusMinutes(PAYMENT_EXPIRY_MINUTES)).build();
                change.markDone(null, current, null);
                evidence.captureTerms(change, today());
                evidence.bindPeriod(paymentOrderRepository.saveAndFlush(change), current);
            }
            publishChange(current, agreement, "새 요금제가 적용되었습니다. 이번 변경의 추가 결제액은 0원입니다.");

            return SubscriptionChangePlan.local(new ChangeSubscriptionResponse(
                    SubscriptionResponse.from(newPlan),
                    request.billingCycle().name(),
                    current.getStatus().name(),
                    CHANGE_TYPE_UPGRADE,
                    proratedAmount,
                    current.getStartedAt(),
                    current.getExpiresAt()
            ));
        }

        validateNoUnresolvedMonetaryCommand(agreement);
        reactivateIfCancelled(agreement, current);
        boolean newSchedule = !Objects.equals(current.getPendingSubscription(), newPlan)
                || current.getPendingBillingCycle() != request.billingCycle();
        current.schedulePendingChange(newPlan, request.billingCycle());
        if (newSchedule) {
            publishChange(current, agreement, "다음 갱신 결제에 " + BillingNotices.plan(newPlan, request.billingCycle())
                    + " 이용권을 적용하도록 예약했습니다.");
        }
        return SubscriptionChangePlan.local(new ChangeSubscriptionResponse(
                SubscriptionResponse.from(newPlan),
                request.billingCycle().name(),
                current.getStatus().name(),
                CHANGE_TYPE_SCHEDULED_CHANGE,
                BigDecimal.ZERO,
                current.getStartedAt(),
                current.getExpiresAt()
        ));
    }

    // 6.10 DELETE /api/user-subscriptions/me
    @Transactional
    public void selfCancel(CustomUserDetails userDetails) {
        if (com.atstudio.atstudio.config.B2TestRelease.packaged()) trial.requireBilling(userDetails.getId());
        User user = findUser(userDetails);
        BillingAgreement agreement = lockAgreementOrNull(user);
        UserSubscription userSubscription = (evidence != null && agreement != null
                && agreement.getRenewalRetryAt()!=null
                ? userSubscriptionRepository.findByUserForUpdate(user)
                : userSubscriptionRepository.findActiveByUserForUpdate(user, today()))
                .orElseThrow(() -> new BusinessException(BUSINESS_ERROR.NO_ACTIVE_SUBSCRIPTION));
        validateNoUnresolvedMonetaryCommand(agreement);
        boolean firstRequest = userSubscription.getStatus() != SubscriptionStatus.CANCELLED;
        if (evidence != null) userSubscription.clearPendingChange();
        userSubscription.cancel();
        if (agreement != null && agreement.getStatus() != BillingAgreementStatus.CANCELLED
                && agreement.getStatus() != BillingAgreementStatus.EXPIRED) {
            agreement.cancel();
        }
        if (billingMailEnabled && firstRequest) {
            events.publishEvent(BillingNotices.cancellation(user.getId(), userSubscription, evidence != null));
        }
    }

    // 6.11 POST /api/user-subscriptions/me/reactivate
    @Transactional
    public UserSubscriptionResponse reactivate(CustomUserDetails userDetails) {
        if (com.atstudio.atstudio.config.B2TestRelease.packaged()) trial.requireBilling(userDetails.getId());
        User user = findUser(userDetails);
        BillingAgreement agreement = lockAgreementOrNull(user);
        UserSubscription userSubscription = userSubscriptionRepository
                .findActiveByUserForUpdate(user, today())
                .orElseThrow(() -> new BusinessException(BUSINESS_ERROR.NO_ACTIVE_SUBSCRIPTION));
        validateNoUnresolvedMonetaryCommand(agreement);
        if (evidence != null) evidence.checkChange(userSubscription);
        boolean cancelled = userSubscription.getStatus() == SubscriptionStatus.CANCELLED;
        reactivateIfCancelled(agreement, userSubscription);
        if (cancelled) {
            publishChange(userSubscription, agreement, "해지 신청을 철회하고 자동 갱신을 다시 시작했습니다.");
        }
        return UserSubscriptionResponse.from(userSubscription);
    }

    private void publishChange(UserSubscription current, BillingAgreement agreement, String reason) {
        if (billingMailEnabled) {
            events.publishEvent(BillingNotices.change(current, agreement, UUID.randomUUID().toString(), reason));
        }
    }

    private User findUser(CustomUserDetails userDetails) {
        return userRepository.findById(userDetails.getId())
                .orElseThrow(() -> new BusinessException(BUSINESS_ERROR.RESOURCE_NOT_FOUND));
    }

    private BillingAgreement lockAgreementOrNull(User user) {
        // Match payment finalization: lock the agreement before first loading the subscription.
        return billingAgreementRepository.findByUserIDAndProviderForUpdate(user.getId(), RECURRING_PROVIDER)
                .orElse(null);
    }

    private void validateNoUnresolvedMonetaryCommand(BillingAgreement agreement) {
        if (agreement != null && (evidence != null ? evidence.hasSubmittedOrder(agreement.getId())
                : !paymentOrderRepository.findUnresolvedMonetaryCommandsForUpdate(agreement, Pageable.ofSize(1)).isEmpty())) {
            throw new BusinessException(BUSINESS_ERROR.PAYMENT_ORDER_INVALID_STATE);
        }
    }

    private void validateReusableBillingAgreement(BillingAgreement agreement, UserSubscription subscription) {
        if (agreement == null) {
            throw new BusinessException(BUSINESS_ERROR.BILLING_AGREEMENT_NOT_FOUND);
        }
        if (isBlank(agreement.getBillingKeyCiphertext())) {
            throw new BusinessException(BUSINESS_ERROR.BILLING_AGREEMENT_INVALID_STATE);
        }
        if (agreement.getStatus() == BillingAgreementStatus.ACTIVE) {
            return;
        }
        if (subscription.getStatus() == SubscriptionStatus.CANCELLED
                && agreement.getStatus() == BillingAgreementStatus.CANCELLED) {
            return;
        }
        throw new BusinessException(BUSINESS_ERROR.BILLING_AGREEMENT_INVALID_STATE);
    }

    private void reactivateIfCancelled(BillingAgreement agreement, UserSubscription subscription) {
        if (subscription.getStatus() != SubscriptionStatus.CANCELLED) {
            return;
        }

        if (agreement == null) {
            throw new BusinessException(BUSINESS_ERROR.BILLING_AGREEMENT_NOT_FOUND);
        }
        if (evidence != null && agreement.getBillingKeyCleanupStatus()
                != com.atstudio.atstudio.entity.enums.BillingKeyCleanupStatus.NONE) {
            throw new BusinessException(BUSINESS_ERROR.BILLING_AGREEMENT_INVALID_STATE);
        }
        if (agreement.getStatus() == BillingAgreementStatus.CANCELLED) {
            try {
                agreement.resume(subscription.getExpiresAt());
            } catch (IllegalArgumentException e) {
                throw new BusinessException(BUSINESS_ERROR.BILLING_AGREEMENT_INVALID_STATE);
            }
        } else if (agreement.getStatus() != BillingAgreementStatus.ACTIVE) {
            throw new BusinessException(BUSINESS_ERROR.BILLING_AGREEMENT_INVALID_STATE);
        }
        subscription.reactivate();
    }

    private boolean isSamePlanAndCycle(
            UserSubscription current,
            Subscription newPlan,
            BillingCycle requestedBillingCycle) {
        return current.getSubscription().getId().equals(newPlan.getId())
                && current.getBillingCycle() == requestedBillingCycle;
    }

    private BigDecimal calculateProratedUpgradeAmount(UserSubscription current, Subscription newPlan) {
        LocalDate today = today();
        long remainingDays = Math.max(0, ChronoUnit.DAYS.between(today, current.getExpiresAt()));
        long totalDays = ChronoUnit.DAYS.between(current.getStartedAt(), current.getExpiresAt());
        if (remainingDays == 0 || totalDays <= 0) {
            return BigDecimal.ZERO.setScale(2, RoundingMode.HALF_UP);
        }

        BigDecimal currentPrice = priceFor(current.getSubscription(), current.getBillingCycle());
        BigDecimal newPrice = priceFor(newPlan, current.getBillingCycle());
        BigDecimal difference = newPrice.subtract(currentPrice);
        if (difference.signum() <= 0) {
            return BigDecimal.ZERO.setScale(2, RoundingMode.HALF_UP);
        }
        return difference.multiply(BigDecimal.valueOf(remainingDays))
                .divide(BigDecimal.valueOf(totalDays), 2, RoundingMode.HALF_UP)
                .setScale(0, RoundingMode.HALF_UP);
    }

    private PaymentOrder createUpgradeOrder(
            User user,
            UserSubscription current,
            Subscription newPlan,
            BillingCycle chargedBillingCycle,
            BigDecimal amount,
            BillingAgreement agreement) {
        PaymentOrder order = paymentOrderRepository.save(PaymentOrder.builder()
                .orderId(generateUpgradeOrderId())
                .user(user)
                .purpose(PaymentPurpose.UPGRADE)
                .provider(RECURRING_PROVIDER)
                .subscription(newPlan)
                .userSubscription(current)
                .billingAgreement(agreement)
                .billingCycle(chargedBillingCycle)
                .amount(amount)
                .currency("KRW")
                .expiresAt(now().plusMinutes(PAYMENT_EXPIRY_MINUTES))
                .build());
        order.markInProgress("{\"source\":\"subscription-upgrade\"}");
        return order;
    }

    private BillingChargeResult chargeUpgrade(PaymentOrder order, BillingAgreement agreement) {
        return recurringProvider().charge(new BillingChargeCommand(
                billingKeyCrypto.decrypt(agreement.getBillingKeyCiphertext()),
                agreement.getProviderCustomerKey(),
                order.getOrderId(),
                orderName(order),
                order.getAmount(),
                order.getUser().getEmail(),
                order.getUser().getNickname(),
                "subscription-upgrade-" + order.getOrderId()
        ));
    }

    private ChangeSubscriptionResponse processChargedUpgrade(
            Long userID,
            PaymentCommandTransactionService.UpgradeClaim claim) {
        if (claim.action() == PaymentCommandTransactionService.UpgradeAction.FINALIZE_ONLY) {
            return paymentCommandTransactionService.finalizeUpgrade(
                    userID,
                    claim.agreementID(),
                    claim.orderID());
        }

        BillingChargeResult chargeResult;
        try {
            chargeResult = subscriptionUpgradePaymentExecutor.charge(claim);
        } catch (RuntimeException exception) {
            recordUpgradeProviderFailure(
                    claim,
                    "SUBSCRIPTION_UPGRADE_CHARGE_EXCEPTION",
                    exception.getClass().getSimpleName(),
                    PaymentCommandTransactionService.ProviderFailureDisposition.PENDING_PROVIDER_CONFIRMATION,
                    true);
            throw new BusinessException(BUSINESS_ERROR.PAYMENT_CONFIRM_FAILED);
        }
        if (chargeResult == null) {
            recordUpgradeProviderFailure(
                    claim,
                    "SUBSCRIPTION_UPGRADE_CHARGE_EMPTY_RESULT",
                    "Provider returned no upgrade-charge result.",
                    PaymentCommandTransactionService.ProviderFailureDisposition.PENDING_PROVIDER_CONFIRMATION,
                    true);
            throw new BusinessException(BUSINESS_ERROR.PAYMENT_CONFIRM_FAILED);
        }
        if (!chargeResult.success()) {
            boolean removedBillingKey = isRemovedBillingKeyFailure(chargeResult);
            recordUpgradeProviderFailure(
                    claim,
                    chargeResult.failureCode(),
                    chargeResult.failureMessage(),
                    PaymentCommandTransactionService.ProviderFailureDisposition.FAILED,
                    !removedBillingKey);
            if (removedBillingKey) {
                paymentCommandTransactionService.expireIssuedBillingKeyAfterProviderRemoval(claim.agreementID());
                throw billingAgreementReauthRequired(chargeResult);
            }
            throw paymentConfirmFailed(chargeResult);
        }
        if (isBlank(chargeResult.transactionId())) {
            recordUpgradeProviderFailure(
                    claim,
                    "PROVIDER_TRANSACTION_MISSING",
                    "Provider success did not include a transaction ID.",
                    PaymentCommandTransactionService.ProviderFailureDisposition.PENDING_PROVIDER_CONFIRMATION,
                    true);
            throw new BusinessException(BUSINESS_ERROR.PAYMENT_CONFIRM_FAILED);
        }

        paymentCommandTransactionService.recordProviderSuccess(
                claim.agreementID(),
                claim.orderID(),
                chargeResult.transactionId(),
                chargeResult.providerPayload(),
                chargeResult.payMethod(),
                chargeResult.maskedMethod());
        return paymentCommandTransactionService.finalizeUpgrade(
                userID,
                claim.agreementID(),
                claim.orderID());
    }

    private void recordUpgradeProviderFailure(
            PaymentCommandTransactionService.UpgradeClaim claim,
            String failureCode,
            String failureMessage,
            PaymentCommandTransactionService.ProviderFailureDisposition disposition,
            boolean recordFailedCharge) {
        paymentCommandTransactionService.recordProviderFailure(
                claim.agreementID(),
                claim.orderID(),
                failureCode,
                failureMessage,
                disposition,
                recordFailedCharge);
    }

    private BusinessException paymentConfirmFailed(BillingChargeResult chargeResult) {
        return new BusinessException(
                BUSINESS_ERROR.PAYMENT_CONFIRM_FAILED,
                new IllegalStateException(providerFailureDetail(
                        chargeResult.failureCode(),
                        chargeResult.failureMessage())));
    }

    private BusinessException billingAgreementReauthRequired(BillingChargeResult chargeResult) {
        return new BusinessException(
                BUSINESS_ERROR.BILLING_AGREEMENT_REAUTH_REQUIRED,
                new IllegalStateException(providerFailureDetail(
                        chargeResult.failureCode(),
                        chargeResult.failureMessage())));
    }

    private RecurringPaymentProvider recurringProvider() {
        return recurringProviders.stream()
                .filter(provider -> provider.getProviderType() == RECURRING_PROVIDER)
                .findFirst()
                .orElseThrow(() -> new BusinessException(BUSINESS_ERROR.PAYMENT_PROVIDER_NOT_CONFIGURED));
    }

    private BigDecimal priceFor(Subscription subscription, BillingCycle billingCycle) {
        return billingCycle == BillingCycle.MONTHLY
                ? subscription.getPriceMonthly()
                : subscription.getPriceYearly();
    }

    private boolean requiresImmediateCharge(BigDecimal amount) {
        return amount != null && amount.signum() > 0;
    }

    private String orderName(PaymentOrder order) {
        return "AT.M " + order.getSubscription().getName() + " Upgrade";
    }

    private String generateUpgradeOrderId() {
        return "ATS-UPG-" + today().toString().replace("-", "") + "-"
                + UUID.randomUUID().toString().replace("-", "").substring(0, 12).toUpperCase();
    }

    private boolean isBlank(String value) {
        return value == null || value.isBlank();
    }

    private String providerFailureDetail(String failureCode, String failureMessage) {
        return "providerFailureCode=" + nullToDash(failureCode)
                + ", providerFailureMessage=" + nullToDash(failureMessage);
    }

    private boolean isRemovedBillingKeyFailure(BillingChargeResult chargeResult) {
        String code = chargeResult.failureCode();
        if (isBlank(code)) {
            return false;
        }
        String normalized = code.toUpperCase(Locale.ROOT);
        return normalized.contains("BILLING_KEY")
                && (normalized.contains("REMOVED")
                || normalized.contains("NOT_FOUND")
                || normalized.contains("INVALID"));
    }

    private void expireRemovedBillingKey(BillingAgreement agreement) {
        agreement.expireIssuedKey();
    }

    private String nullToDash(String value) {
        return isBlank(value) ? "-" : value;
    }

    private record SubscriptionChangePlan(
            Long userID,
            PaymentCommandTransactionService.UpgradeClaim claim,
            ChangeSubscriptionResponse localResponse) {

        private static SubscriptionChangePlan local(ChangeSubscriptionResponse response) {
            return new SubscriptionChangePlan(null, null, response);
        }
    }
}
