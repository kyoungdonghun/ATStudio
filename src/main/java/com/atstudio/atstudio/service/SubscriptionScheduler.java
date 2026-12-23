package com.atstudio.atstudio.service;

import com.atstudio.atstudio.config.PaymentProperties;
import com.atstudio.atstudio.entity.UserSubscription;
import com.atstudio.atstudio.entity.PaymentOrder;
import com.atstudio.atstudio.entity.enums.PaymentOrderStatus;
import com.atstudio.atstudio.entity.enums.SubscriptionStatus;
import com.atstudio.atstudio.repository.PaymentOrderRepository;
import com.atstudio.atstudio.repository.UserSubscriptionRepository;
import lombok.extern.slf4j.Slf4j;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.context.ApplicationEventPublisher;
import org.springframework.scheduling.annotation.Scheduled;
import org.springframework.stereotype.Service;

import java.time.Clock;
import java.time.LocalDate;
import java.time.LocalDateTime;
import java.util.List;

@Slf4j
@Service
public class SubscriptionScheduler extends B2TrialWorker.TransactionalWorker {

    private static final List<PaymentOrderStatus> EXPIRABLE_ORDER_STATUSES = List.of(
            PaymentOrderStatus.READY,
            PaymentOrderStatus.IN_PROGRESS
    );

    private final UserSubscriptionRepository userSubscriptionRepository;
    private final RecurringRenewalService recurringRenewalService;
    private final PaymentOrderRepository paymentOrderRepository;
    private final Clock paymentClock;
    @Autowired(required = false)
    private OrderEvidence evidence;
    @Autowired(required = false)
    private com.atstudio.atstudio.repository.BillingAgreementRepository agreements;
    @Value("${app.mail.billing.enabled:false}")
    private boolean billingMailEnabled;
    private final ApplicationEventPublisher events;

    @Autowired
    public SubscriptionScheduler(
            UserSubscriptionRepository userSubscriptionRepository,
            RecurringRenewalService recurringRenewalService,
            PaymentOrderRepository paymentOrderRepository,
            ApplicationEventPublisher events, PaymentProperties paymentProperties) {
        this(
                userSubscriptionRepository,
                recurringRenewalService,
                paymentOrderRepository,
                events, Clock.system(paymentProperties.schedulerZoneId()));
    }

    SubscriptionScheduler(
            UserSubscriptionRepository userSubscriptionRepository,
            RecurringRenewalService recurringRenewalService,
            PaymentOrderRepository paymentOrderRepository,
            ApplicationEventPublisher events, Clock paymentClock) {
        this.userSubscriptionRepository = userSubscriptionRepository;
        this.recurringRenewalService = recurringRenewalService;
        this.paymentOrderRepository = paymentOrderRepository;
        this.paymentClock = paymentClock;
        this.events = events;
    }

    @Scheduled(cron = "0 0 0 * * *", zone = "${app.payment.scheduler-zone:Asia/Seoul}")
    public void processRecurringRenewals() {
        recurringRenewalService.processDueRenewals();
    }

    @Scheduled(cron = "0 10 0 * * *", zone = "${app.payment.scheduler-zone:Asia/Seoul}")
    public void processExpiredPaymentOrders() {
        writeWhileOpen(this::expireOrders);
    }

    private void expireOrders() {
        LocalDateTime now = LocalDateTime.now(paymentClock);
        List<PaymentOrder> expiredOrders = evidence == null
                ? paymentOrderRepository.findByStatusInAndExpiresAtBefore(EXPIRABLE_ORDER_STATUSES,now)
                : paymentOrderRepository.findSalesExpirableForUpdate(EXPIRABLE_ORDER_STATUSES,now);

        int count = 0;
        for (PaymentOrder order : expiredOrders) {
            if (!currentMember(order.getUser() == null ? null : order.getUser().getId())) continue;
            order.markExpired();
            count++;
        }

        if (count > 0) {
            log.info("Expired stale payment orders: count={}", count);
        }
    }

    /**
     * 매일 00:30에 만료된 구독을 처리한다.
     * recurring renewal job이 먼저 grace/renewal 상태를 정리한 뒤 만료 처리를 수행한다.
     * pending 변경은 결제 성공 갱신 경로에서만 적용하며, 결제 없이 만료된 구독은 EXPIRED로 닫는다.
     */
    @Scheduled(cron = "0 30 0 * * *", zone = "${app.payment.scheduler-zone:Asia/Seoul}")
    public void processExpiredSubscriptions() {
        writeWhileOpen(this::expireSubscriptions);
    }

    // Match charge lock order. Retry eligibility never extends expiresAt or paid access.
    void expireSalesSubscriptions(LocalDate today) {
        for (Long owner : userSubscriptionRepository.findExpiredOwnerIds(today)) {
            var agreement = agreements.findByUserIDAndProviderForUpdate(
                    owner, com.atstudio.atstudio.entity.enums.PaymentProviderType.TOSS).orElse(null);
            var period = userSubscriptionRepository.findByUserIDForUpdate(owner).orElse(null);
            if (period == null || !period.getExpiresAt().isBefore(today)
                    || period.getStatus()==SubscriptionStatus.EXPIRED) continue;
            if (agreement != null) {
                if (evidence.hasSubmittedOrder(agreement.getId())) continue;
                if (agreement.getStatus()==com.atstudio.atstudio.entity.enums.BillingAgreementStatus.ACTIVE
                        && period.getExpiresAt().equals(agreement.getNextBillingAt())) {
                    if (agreement.getRenewalRetryAt()!=null && !today.isAfter(agreement.getNextBillingAt()
                            .plusDays(PaymentCommandTransactionService.RENEWAL_GRACE_DAYS))) continue;
                    if (billingMailEnabled && agreement.getRenewalRetryAt() != null) {
                        paymentOrderRepository.findFailedRenewalAtGraceExpiry(period, period.getExpiresAt())
                                .ifPresent(order -> events.publishEvent(BillingNotices.renewalFailure(order,
                                        period.getExpiresAt().plusDays(PaymentCommandTransactionService.RENEWAL_GRACE_DAYS),
                                        null, true, true)));
                    }
                    agreement.suspend();
                }
            }
            period.expire();
        }
    }

    private void expireSubscriptions() {
        LocalDate today = LocalDate.now(paymentClock);
        if (evidence != null) {
            expireSalesSubscriptions(today);
            return;
        }
        List<UserSubscription> expired = userSubscriptionRepository.findExpired(today);

        int expiredCount = 0;

        for (UserSubscription sub : expired) {
            if (!currentMember(sub.getUser() == null ? null : sub.getUser().getId())) continue;
            if (billingMailEnabled && sub.getStatus() == SubscriptionStatus.ACTIVE) {
                // Downtime may consume the remaining retry window before the next renewal scan.
                paymentOrderRepository.findFailedRenewalAtGraceExpiry(sub,
                                sub.getExpiresAt().minusDays(PaymentCommandTransactionService.RENEWAL_GRACE_DAYS))
                        .ifPresent(order -> events.publishEvent(BillingNotices.expiredAfterFailedRenewal(order, sub.getExpiresAt())));
            }
            sub.expire();
            expiredCount++;
        }

        if (expiredCount > 0) {
            log.info("구독 스케줄러 처리 완료: 만료 {}건", expiredCount);
        }
    }
}
