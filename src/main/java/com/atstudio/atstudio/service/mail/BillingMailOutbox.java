package com.atstudio.atstudio.service.mail;

import com.atstudio.atstudio.entity.BillingMailNotice;
import com.atstudio.atstudio.entity.BillingMailNotice.Status;
import com.atstudio.atstudio.repository.BillingMailNoticeRepository;
import com.atstudio.atstudio.service.RenewalNoticeService;
import com.atstudio.atstudio.service.B2TrialWorker;
import com.atstudio.atstudio.service.PricingConsentService;
import org.springframework.beans.factory.ObjectProvider;
import jakarta.mail.internet.AddressException;
import jakarta.mail.internet.InternetAddress;
import lombok.RequiredArgsConstructor;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.boot.autoconfigure.condition.ConditionalOnProperty;
import org.springframework.context.event.EventListener;
import org.springframework.dao.DuplicateKeyException;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Propagation;
import org.springframework.transaction.annotation.Transactional;
import java.util.Optional;

@Service
@RequiredArgsConstructor
@ConditionalOnProperty(name = "app.mail.billing.enabled", havingValue = "true")
public class BillingMailOutbox extends B2TrialWorker {
    private final JdbcTemplate jdbc;
    private final BillingMailNoticeRepository notices;
    private final RenewalNoticeService reminders;
    private final ObjectProvider<PricingConsentService> prices;
    @Value("${app.mail.billing.contact-email:}")
    private String operator;

    @EventListener
    @Transactional(propagation = Propagation.MANDATORY)
    public void record(BillingMailEvent event) {
        // Use a single JDBC insert. MySQL and H2 roll back only the duplicate statement.
        // Catching that specific database error here preserves the surrounding transaction.
        try {
            jdbc.update("""
                    insert into billing_mail_notices
                    (fingerprint, user_id, event_key, kind, details, status, created_at, updated_at)
                    values (?, ?, ?, ?, ?, 'PENDING', current_timestamp, current_timestamp)
                    """, event.fingerprint(), event.kind().operatorOnly()
                            ? null : event.userId(), event.eventKey(), event.kind().name(), event.details());
        } catch (DuplicateKeyException alreadyRecorded) {
            // The fingerprint is the only application-supplied unique key.
            boolean restored = switch (event.kind()) {
                case RENEWAL_REMINDER -> reminders.matchesCurrent(event);
                case PRICE_CONSENT_REQUESTED -> currentPriceRequest(event);
                default -> false;
            };
            if (restored) {
                // A plan or cancellation reversal can restore a notice that never reached SMTP.
                jdbc.update("""
                        update billing_mail_notices set status = 'PENDING', details = ?, updated_at = current_timestamp
                        where fingerprint = ? and kind = ? and status = 'SUPPRESSED'
                        """, event.details(), event.fingerprint(), event.kind().name());
            }
        }
    }

    public record Delivery(long id, String fingerprint, String recipient, BillingMailEvent.Kind kind, String details) {}

    public java.util.List<Long> pendingTrialIds() {
        return jdbc.queryForList("""
                select n.id from billing_mail_notices n
                where n.status='PENDING' and (
                    (n.user_id is null and n.kind in ('OPERATOR_INQUIRY','OPERATOR_RECONCILIATION'))
                    or exists (select 1 from b2_trial_members m where m.user_id=n.user_id))
                order by n.id limit 32
                """, Long.class);
    }

    @Transactional(propagation = Propagation.REQUIRES_NEW)
    public Optional<Delivery> claim(long id) {
        return claimInTransaction(id);
    }

    // A scoped caller may hold additional order and recipient locks until this claim commits.
    @Transactional(propagation = Propagation.MANDATORY)
    Optional<Delivery> claimInTransaction(long id) {
        var pending = notices.lockById(id).filter(row -> row.getStatus() == Status.PENDING);
        if (pending.isEmpty()) return Optional.empty();
        BillingMailNotice row = pending.get();
        var owner = row.getOwner();
        boolean operatorNotice = row.getKind().operatorOnly();
        String recipient = operatorNotice ? operator : owner == null ? null : owner.getEmail();
        if (!singleMailbox(recipient) || (operatorNotice ? owner != null : owner.isDeleted())
                || !operatorNotice && !currentMember(owner.getId())
                || row.getKind() == BillingMailEvent.Kind.RENEWAL_FAILED && !reminders.retryStillScheduled(row.event())
                || row.getKind() == BillingMailEvent.Kind.PRICE_CONSENT_REQUESTED && !currentPriceRequest(row.event())) {
            row.changeStatus(Status.SUPPRESSED);
            return Optional.empty();
        }
        if (row.getKind() == BillingMailEvent.Kind.RENEWAL_REMINDER) {
            var current = reminders.reminderAtDispatch(row.event());
            if (current.isEmpty()) {
                row.changeStatus(Status.SUPPRESSED);
                return Optional.empty();
            }
            row.refreshReminder(current.get());
        }
        row.changeStatus(Status.CLAIMED);
        return Optional.of(new Delivery(id, row.getFingerprint(), recipient, row.getKind(), row.getDetails()));
    }

    private boolean currentPriceRequest(BillingMailEvent event) {
        var service = prices.getIfAvailable();
        return service != null && service.isCurrentRequest(event);
    }

    @Transactional(propagation = Propagation.REQUIRES_NEW)
    public void finish(long id, Status outcome) {
        notices.lockById(id).filter(row -> row.getStatus() == Status.CLAIMED)
                .ifPresent(row -> row.changeStatus(outcome));
    }

    static boolean singleMailbox(String address) {
        if (address == null || !address.matches("[^\\s,@;<>\\p{Cntrl}]+@[^\\s,@;<>\\p{Cntrl}]+\\.[^\\s,@;<>\\p{Cntrl}]+")) return false;
        try {
            var mailbox = new InternetAddress(address, true);
            return address.equals(mailbox.getAddress()) && !mailbox.isGroup();
        } catch (AddressException invalid) {
            return false;
        }
    }
}
