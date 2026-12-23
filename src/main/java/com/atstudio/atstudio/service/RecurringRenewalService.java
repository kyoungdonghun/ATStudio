package com.atstudio.atstudio.service;

import com.atstudio.atstudio.common.exception.BUSINESS_ERROR;
import com.atstudio.atstudio.common.exception.BusinessException;
import com.atstudio.atstudio.config.PaymentProperties;
import com.atstudio.atstudio.entity.User;
import com.atstudio.atstudio.entity.enums.BillingAgreementStatus;
import com.atstudio.atstudio.entity.enums.PaymentProviderType;
import com.atstudio.atstudio.repository.BillingAgreementRepository;
import com.atstudio.atstudio.service.PaymentCommandTransactionService.ProviderFailureDisposition;
import com.atstudio.atstudio.service.PaymentCommandTransactionService.RenewalAction;
import com.atstudio.atstudio.service.PaymentCommandTransactionService.RenewalClaim;
import com.atstudio.atstudio.service.PaymentCommandTransactionService.RenewalFailureResult;
import com.atstudio.atstudio.service.payment.billing.BillingKeyCrypto;
import com.atstudio.atstudio.service.payment.provider.recurring.BillingChargeCommand;
import com.atstudio.atstudio.service.payment.provider.recurring.BillingChargeResult;
import com.atstudio.atstudio.service.payment.provider.recurring.RecurringPaymentProvider;
import lombok.extern.slf4j.Slf4j;
import org.springframework.data.domain.PageRequest;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Propagation;
import org.springframework.transaction.annotation.Transactional;

import java.time.Clock;
import java.time.LocalDate;
import java.time.LocalDateTime;
import java.util.List;
import java.util.Map;
import java.util.function.Function;
import java.util.stream.Collectors;

@Slf4j
@Service
public class RecurringRenewalService extends B2TrialWorker {

    private static final PaymentProviderType RECURRING_PROVIDER = PaymentProviderType.TOSS;
    private static final int DUE_SCAN_PAGE_SIZE = 100;
    private static final int RENEWAL_GRACE_DAYS = 3;

    private final BillingAgreementRepository billingAgreementRepository;
    private final PaymentCommandTransactionService paymentCommandTransactions;
    private final BillingKeyCrypto billingKeyCrypto;
    private final EmailService emailService;
    @org.springframework.beans.factory.annotation.Value("${app.mail.billing.enabled:false}")
    private boolean billingMailEnabled;
    private final Map<PaymentProviderType, RecurringPaymentProvider> recurringProviders;
    private final Clock paymentClock;
    @Autowired(required = false)
    private OrderEvidence evidence;

    @Autowired
    public RecurringRenewalService(
            BillingAgreementRepository billingAgreementRepository,
            PaymentCommandTransactionService paymentCommandTransactions,
            BillingKeyCrypto billingKeyCrypto,
            EmailService emailService,
            List<RecurringPaymentProvider> recurringProviders,
            PaymentProperties paymentProperties) {
        this(
                billingAgreementRepository,
                paymentCommandTransactions,
                billingKeyCrypto,
                emailService,
                recurringProviders,
                Clock.system(paymentProperties.schedulerZoneId()));
    }

    RecurringRenewalService(
            BillingAgreementRepository billingAgreementRepository,
            PaymentCommandTransactionService paymentCommandTransactions,
            BillingKeyCrypto billingKeyCrypto,
            EmailService emailService,
            List<RecurringPaymentProvider> recurringProviders,
            Clock paymentClock) {
        this.billingAgreementRepository = billingAgreementRepository;
        this.paymentCommandTransactions = paymentCommandTransactions;
        this.billingKeyCrypto = billingKeyCrypto;
        this.emailService = emailService;
        this.recurringProviders = recurringProviders.stream()
                .collect(Collectors.toUnmodifiableMap(RecurringPaymentProvider::getProviderType, Function.identity()));
        this.paymentClock = paymentClock;
    }

    @Transactional(propagation = Propagation.NEVER)
    public RenewalRunResult processDueRenewals() {
        return processDueRenewals(LocalDate.now(paymentClock));
    }

    @Transactional(propagation = Propagation.NEVER)
    public RenewalRunResult processDueRenewals(LocalDate today) {
        long lastSeenID = 0L;
        int attempted = 0;
        int succeeded = 0;
        int failed = 0;
        int skipped = 0;

        while (true) {
            List<Long> dueAgreementIDs = evidence != null
                    ? billingAgreementRepository.findSalesDueRenewalIDs(BillingAgreementStatus.ACTIVE,
                            today, today.minusDays(RENEWAL_GRACE_DAYS), lastSeenID,
                            PageRequest.of(0, DUE_SCAN_PAGE_SIZE))
                    : billingAgreementRepository.findDueRenewalCandidateIDs(
                    BillingAgreementStatus.ACTIVE,
                    today,
                    today.minusDays(RENEWAL_GRACE_DAYS),
                    lastSeenID,
                    PageRequest.of(0, DUE_SCAN_PAGE_SIZE));
            if (dueAgreementIDs.isEmpty()) {
                break;
            }

            for (Long billingAgreementID : dueAgreementIDs) {
                lastSeenID = billingAgreementID;
                RenewalOutcome outcome = forAgreement(billingAgreementID,
                        () -> processAgreement(billingAgreementID, today), RenewalOutcome.skip());
                attempted += outcome.attempted();
                succeeded += outcome.succeeded();
                failed += outcome.failed();
                skipped += outcome.skipped();
            }
            if (dueAgreementIDs.size() < DUE_SCAN_PAGE_SIZE) {
                break;
            }
        }

        if (attempted > 0 || failed > 0 || skipped > 0) {
            log.info("Recurring renewal processed: attempted={}, succeeded={}, failed={}, skipped={}",
                    attempted, succeeded, failed, skipped);
        }
        return new RenewalRunResult(attempted, succeeded, failed, skipped);
    }

    private RenewalOutcome processAgreement(Long billingAgreementID, LocalDate today) {
        RenewalClaim claim = null;
        try {
            claim = paymentCommandTransactions.claimRenewal(
                    billingAgreementID,
                    today,
                    LocalDateTime.now(paymentClock));
            return processClaim(claim, today);
        } catch (BusinessException exception) {
            log.warn(
                    "Recurring renewal agreement failed. agreementId={}, errorCode={}",
                    billingAgreementID,
                    exception.getErrorCode());
            return failedOutcomeFor(claim);
        } catch (RuntimeException exception) {
            log.warn(
                    "Recurring renewal agreement failed. agreementId={}, exception={}",
                    billingAgreementID,
                    exception.getClass().getSimpleName());
            return failedOutcomeFor(claim);
        }
    }

    private RenewalOutcome failedOutcomeFor(RenewalClaim claim) {
        return claim != null && claim.action() == RenewalAction.CALL_PROVIDER
                ? RenewalOutcome.failure()
                : RenewalOutcome.failedWithoutAttempt();
    }

    private RenewalOutcome processClaim(RenewalClaim claim, LocalDate today) {
        if (claim.action() == RenewalAction.SKIPPED) {
            return RenewalOutcome.skip();
        }
        if (claim.action() == RenewalAction.FAILED_WITHOUT_ATTEMPT) {
            notifyRenewalFailure(claim.user(), claim.orderID(), claim.graceEndsAt(), claim.finalFailure());
            return RenewalOutcome.failedWithoutAttempt();
        }
        if (claim.action() == RenewalAction.FINALIZE_ONLY) {
            paymentCommandTransactions.finalizeRenewal(claim.agreementID(), claim.orderID());
            return RenewalOutcome.success();
        }

        return chargeClaim(claim, today);
    }

    private RenewalOutcome chargeClaim(RenewalClaim claim, LocalDate today) {
        paymentCommandTransactions.authorizeRenewalProviderCall(
                claim.agreementID(),
                claim.orderID());
        BillingChargeResult chargeResult;
        try {
            chargeResult = recurringProvider().charge(new BillingChargeCommand(
                    billingKeyCrypto.decrypt(claim.billingKeyCiphertext()),
                    claim.providerCustomerKey(),
                    claim.orderID(),
                    claim.orderName(),
                    claim.amount(),
                    claim.userEmail(),
                    claim.userNickname(),
                    claim.providerIdempotencyKey()));
        } catch (RuntimeException exception) {
            recordAmbiguousProviderFailure(claim, today, exception);
            return RenewalOutcome.failure();
        }

        if (chargeResult == null) {
            recordAmbiguousProviderFailure(
                    claim,
                    today,
                    "PROVIDER_NULL_RESULT",
                    "Provider returned null charge result.");
            return RenewalOutcome.failure();
        }
        if (chargeResult.success()) {
            if (isBlank(chargeResult.transactionId())) {
                recordAmbiguousProviderFailure(
                        claim,
                        today,
                        "PROVIDER_SUCCESS_MISSING_TRANSACTION_ID",
                        "Provider success result did not include a transaction ID.");
                return RenewalOutcome.failure();
            }
            paymentCommandTransactions.recordProviderSuccess(
                    claim.agreementID(),
                    claim.orderID(),
                    chargeResult.transactionId(),
                    chargeResult.providerPayload(),
                    null,
                    null);
            try {
                paymentCommandTransactions.finalizeRenewal(claim.agreementID(), claim.orderID());
                return RenewalOutcome.success();
            } catch (RuntimeException exception) {
                log.warn(
                        "Recurring renewal local finalization failed after provider success. "
                                + "agreementId={}, orderId={}, exception={}",
                        claim.agreementID(),
                        claim.orderID(),
                        exception.getClass().getSimpleName());
                return RenewalOutcome.failure();
            }
        }

        if (evidence != null && !chargeResult.confirmedDecline()) {
            // Integration errors and unknown responses cannot authorize another charge.
            recordAmbiguousProviderFailure(claim, today, chargeResult.failureCode(),
                    "Renewal requires confirmation before another attempt.");
            return RenewalOutcome.failure();
        }
        RenewalFailureResult failure = paymentCommandTransactions.recordRenewalProviderFailure(
                claim.agreementID(),
                claim.orderID(),
                chargeResult.failureCode(),
                chargeResult.failureMessage(),
                ProviderFailureDisposition.FAILED,
                today);
        notifyRenewalFailure(failure.user(), failure.orderID(), failure.graceEndsAt(), failure.finalFailure());
        return RenewalOutcome.failure();
    }

    private void recordAmbiguousProviderFailure(
            RenewalClaim claim,
            LocalDate today,
            RuntimeException exception) {
        recordAmbiguousProviderFailure(
                claim,
                today,
                "PROVIDER_EXCEPTION",
                exception.getClass().getSimpleName());
        log.warn(
                "Recurring renewal provider outcome is ambiguous. agreementId={}, orderId={}, exception={}",
                claim.agreementID(),
                claim.orderID(),
                exception.getClass().getSimpleName());
    }

    private void recordAmbiguousProviderFailure(
            RenewalClaim claim,
            LocalDate today,
            String code,
            String message) {
        try {
            paymentCommandTransactions.recordRenewalProviderFailure(
                    claim.agreementID(),
                    claim.orderID(),
                    code,
                    message,
                    ProviderFailureDisposition.PENDING_PROVIDER_CONFIRMATION,
                    today);
        } catch (RuntimeException recordException) {
            log.warn(
                    "Failed to persist ambiguous renewal provider outcome. agreementId={}, orderId={}, exception={}",
                    claim.agreementID(),
                    claim.orderID(),
                    recordException.getClass().getSimpleName());
        }
    }

    private void notifyRenewalFailure(
            User user,
            String orderID,
            LocalDate graceEndsAt,
            boolean finalFailure) {
        if (billingMailEnabled || user == null || orderID == null || graceEndsAt == null) {
            return;
        }
        String summary = finalFailure
                ? "구독 갱신 결제가 완료되지 않아 자동 갱신이 중지되었습니다."
                : "구독 갱신 결제를 완료하지 못했습니다.";
        String retryGuide = evidence != null ? BillingNotices.retryGuide(graceEndsAt, finalFailure) : finalFailure
                ? "서비스 이용 유예 종료일은 " + graceEndsAt
                    + "입니다. 고객센터에 문의하거나 유효한 결제 수단을 등록해 주세요."
                : "유예 종료일인 " + graceEndsAt
                    + "까지 자동 결제를 재시도할 예정입니다. 등록된 결제 수단을 확인해 주세요.";
        try {
            emailService.sendSubscriptionPaymentFailureEmail(
                    user,
                    summary + " 주문 ID: " + orderID,
                    retryGuide);
        } catch (RuntimeException exception) {
            log.warn("Failed to send renewal failure email. orderId={}", orderID, exception);
        }
    }

    private RecurringPaymentProvider recurringProvider() {
        RecurringPaymentProvider provider = recurringProviders.get(RECURRING_PROVIDER);
        if (provider == null) {
            throw new BusinessException(BUSINESS_ERROR.PAYMENT_PROVIDER_NOT_CONFIGURED);
        }
        return provider;
    }

    private boolean isBlank(String value) {
        return value == null || value.isBlank();
    }

    public record RenewalRunResult(int attempted, int succeeded, int failed, int skipped) {
    }

    private record RenewalOutcome(int attempted, int succeeded, int failed, int skipped) {
        private static RenewalOutcome success() {
            return new RenewalOutcome(1, 1, 0, 0);
        }

        private static RenewalOutcome failure() {
            return new RenewalOutcome(1, 0, 1, 0);
        }

        private static RenewalOutcome failedWithoutAttempt() {
            return new RenewalOutcome(0, 0, 1, 0);
        }

        private static RenewalOutcome skip() {
            return new RenewalOutcome(0, 0, 0, 1);
        }
    }
}
