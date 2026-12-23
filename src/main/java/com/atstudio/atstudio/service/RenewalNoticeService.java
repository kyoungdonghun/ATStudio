package com.atstudio.atstudio.service;

import com.atstudio.atstudio.config.PaymentProperties;
import com.atstudio.atstudio.entity.UserSubscription;
import com.atstudio.atstudio.entity.enums.BillingAgreementStatus;
import com.atstudio.atstudio.entity.enums.PaymentOrderStatus;
import com.atstudio.atstudio.entity.enums.PaymentPurpose;
import com.atstudio.atstudio.entity.enums.SubscriptionStatus;
import com.atstudio.atstudio.repository.BillingAgreementRepository;
import com.atstudio.atstudio.repository.PaymentOrderRepository;
import com.atstudio.atstudio.service.mail.BillingMailEvent;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.context.ApplicationEventPublisher;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.time.LocalDate;
import java.time.Clock;
import java.util.Optional;

@Service
public class RenewalNoticeService {
    private final BillingAgreementRepository agreements;
    private final Clock clock;
    private final ApplicationEventPublisher events;
    private final PricingConsentService pricing;
    private PaymentOrderRepository salesOrders;
    private OrderEvidence salesEvidence;

    @Autowired(required = false)
    void bindSales(OrderEvidence evidence, PaymentOrderRepository orders) {
        salesEvidence = evidence;
        salesOrders = orders;
    }

    @Autowired
    public RenewalNoticeService(BillingAgreementRepository agreements, PaymentProperties properties,
                               ApplicationEventPublisher events, PricingConsentService pricing) {
        this.agreements = agreements;
        this.clock = Clock.system(properties.schedulerZoneId());
        this.events = events;
        this.pricing = pricing;
    }

    public RenewalNoticeService(BillingAgreementRepository agreements, PaymentProperties properties, ApplicationEventPublisher events) {
        this(agreements, properties, events, null);
    }

    LocalDate reminderDueDate() {
        return LocalDate.now(clock).plusDays(3);
    }

    @Transactional
    public void capture(long agreementId, LocalDate due) {
        snapshot(agreementId, due).ifPresent(events::publishEvent);
    }

    @Transactional(readOnly = true)
    public boolean matchesCurrent(BillingMailEvent event) {
        return reminderAtDispatch(event).filter(event::equals).isPresent();
    }

    @Transactional(readOnly = true)
    public Optional<BillingMailEvent> reminderAtDispatch(BillingMailEvent event) {
        if (event.kind() != BillingMailEvent.Kind.RENEWAL_REMINDER) {
            return Optional.empty();
        }
        String[] key = event.eventKey().split(":", 3);
        if (key.length != 3 || !key[0].equals("reminder")) {
            return Optional.empty();
        }
        try {
            long id = Long.parseLong(key[1]);
            return snapshot(id, reminderDueDate()).filter(current -> salesOrders == null
                    ? event.equals(current) : event.fingerprint().equals(current.fingerprint()));
        } catch (NumberFormatException ex) {
            return Optional.empty();
        }
    }

    @Transactional(readOnly = true)
    public boolean retryStillScheduled(BillingMailEvent event) {
        if (event.kind() != BillingMailEvent.Kind.RENEWAL_FAILED) return false;
        if (salesOrders == null) return true;
        var order = salesOrders.findByOrderId(event.eventKey()).orElse(null);
        if (order == null || order.getPurpose() != PaymentPurpose.RENEWAL
                || order.getStatus() != PaymentOrderStatus.FAILED || order.getProviderAttempt() != 1
                || order.getUser().getId() != event.userId()) return false;
        var agreement = order.getBillingAgreement();
        var period = order.getUserSubscription();
        var due = order.getBillingPeriodStart();
        if (agreement == null || period == null || due == null
                || agreement.getStatus() != BillingAgreementStatus.ACTIVE
                || agreement.getBillingKeyCiphertext() == null || agreement.getBillingKeyCiphertext().isBlank()
                || period.getStatus() != SubscriptionStatus.ACTIVE
                || agreement.getUser().getId() != event.userId() || period.getUser().getId() != event.userId()
                || !due.equals(agreement.getNextBillingAt()) || !due.equals(period.getExpiresAt())) return false;
        var next = period.renewalSubscription();
        if (!next.isActive() || !next.getId().equals(order.getSubscription().getId())
                || period.renewalBillingCycle() != order.getBillingCycle()
                || order.getAmount().compareTo(next.priceFor(order.getBillingCycle(), due)) != 0) return false;
        var retry = agreement.getRenewalRetryAt();
        var last = due.plusDays(PaymentCommandTransactionService.RENEWAL_GRACE_DAYS);
        return retry != null && retry.isAfter(LocalDate.now(clock)) && !retry.isAfter(last)
                && pricing != null && pricing.permits(period, due)
                && salesEvidence.matchesRenewalNoticeTerms(order, due)
                && event.equals(BillingNotices.renewalFailure(order, last, retry, false, true));
    }

    private Optional<BillingMailEvent> snapshot(long agreementId, LocalDate due) {
        return agreements.findReminderSubscription(due, agreementId)
                .filter(s -> salesOrders == null || (due.equals(s.getExpiresAt()) && s.renewalSubscription().isActive()))
                .filter(s -> s.renewalSubscription().priceChangeFor(s.renewalBillingCycle(), due).isEmpty()
                        || pricing != null && pricing.permits(s, due))
                .map(current -> reminder(agreementId, current, due));
    }

    private BillingMailEvent reminder(long agreementId, UserSubscription current, LocalDate due) {
        var next = current.renewalSubscription();
        var cycle = current.renewalBillingCycle();
        String key = "reminder:" + agreementId + ":" + current.getId() + ":" + due
                + ":" + next.getId() + ":" + cycle + ":" + next.priceFor(cycle, due).stripTrailingZeros().toPlainString();
        String detail = "3일 뒤 " + due + "에 " + BillingNotices.renewal(current, due)
                + " 정기 결제가 예정되어 있습니다.\n이용권과 결제 수단을 확인해 주세요.";
        if (salesOrders != null) {
            // One reminder per owner, agreement and due date. The terms may change before claim.
            key = "reminder:" + agreementId + ":" + due;
            detail += "\n자동 갱신을 원하지 않으면 결제 예정일(한국시간) 전에 "
                    + OrderEvidence.CANCEL + "에서 해지해 주세요. 환불은 별도 신청입니다.";
        }
        return new BillingMailEvent(current.getUser().getId(), BillingMailEvent.Kind.RENEWAL_REMINDER, key, detail);
    }
}
