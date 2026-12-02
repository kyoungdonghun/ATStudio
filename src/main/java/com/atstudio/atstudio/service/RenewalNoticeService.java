package com.atstudio.atstudio.service;

import com.atstudio.atstudio.config.PaymentProperties;
import com.atstudio.atstudio.entity.UserSubscription;
import com.atstudio.atstudio.repository.BillingAgreementRepository;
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
        if (event.kind() != BillingMailEvent.Kind.RENEWAL_REMINDER) {
            return false;
        }
        String[] key = event.eventKey().split(":", 3);
        if (key.length != 3 || !key[0].equals("reminder")) {
            return false;
        }
        try {
            long id = Long.parseLong(key[1]);
            return snapshot(id, reminderDueDate()).filter(event::equals).isPresent();
        } catch (NumberFormatException ex) {
            return false;
        }
    }

    private Optional<BillingMailEvent> snapshot(long agreementId, LocalDate due) {
        return agreements.findReminderSubscription(due, agreementId)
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
        return new BillingMailEvent(current.getUser().getId(), BillingMailEvent.Kind.RENEWAL_REMINDER, key, detail);
    }
}
