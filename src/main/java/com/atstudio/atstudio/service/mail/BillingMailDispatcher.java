package com.atstudio.atstudio.service.mail;

import com.atstudio.atstudio.config.B2TestRelease;
import com.atstudio.atstudio.service.B2TrialWorker;
import com.atstudio.atstudio.entity.BillingMailNotice.Status;
import com.atstudio.atstudio.repository.BillingMailNoticeRepository;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.boot.autoconfigure.condition.ConditionalOnProperty;
import org.springframework.data.domain.PageRequest;
import org.springframework.mail.javamail.JavaMailSender;
import org.springframework.mail.javamail.MimeMessageHelper;
import org.springframework.scheduling.annotation.Scheduled;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Propagation;
import org.springframework.transaction.annotation.Transactional;

@Service
@ConditionalOnProperty(prefix = "app.mail.billing", name = {"enabled", "dispatch-enabled"}, havingValue = "true")
public class BillingMailDispatcher extends B2TrialWorker {
    private final BillingMailNoticeRepository notices;
    private final BillingMailOutbox outbox;
    private final JavaMailSender smtp;
    private final AuthenticatedBillingRelay relay;
    private final String from;
    private final String contact;

    public BillingMailDispatcher(BillingMailNoticeRepository notices, BillingMailOutbox outbox, JavaMailSender smtp,
                                 AuthenticatedBillingRelay relay,
                                 @Value("${spring.mail.host:localhost}") String host,
                                 @Value("${app.mail.from:noreply@atstudio.com}") String from,
                                 @Value("${app.mail.billing.contact-email:}") String contact,
                                 @Value("${spring.mail.properties.mail.smtp.auth:false}") boolean auth,
                                 @Value("${app.mail.smtp-external-delivery:false}") boolean externalDelivery) {
        if (!("localhost".equalsIgnoreCase(host) || "127.0.0.1".equals(host) || "::1".equals(host))) {
            throw new IllegalArgumentException("Billing notices require a loopback relay");
        }
        if (!auth || !externalDelivery || !"noreply@atmusic.co.kr".equals(from)) {
            throw new IllegalArgumentException("Billing notices require the authenticated external-delivery relay");
        }
        if (!contact.matches("[A-Za-z0-9._%+-]{1,64}@gmail\\.com")) {
            throw new IllegalArgumentException("Billing mail address configuration is invalid");
        }
        this.notices = notices;
        this.outbox = outbox;
        this.smtp = smtp;
        this.relay = relay;
        this.from = from;
        this.contact = contact;
    }

    @Scheduled(fixedDelayString = "${app.mail.billing.poll-ms:5000}")
    @Transactional(propagation = Propagation.NEVER)
    public void dispatch() {
        for (long id : B2TestRelease.packaged() ? outbox.pendingTrialIds()
                : notices.findPendingIds(Status.PENDING, PageRequest.of(0, 32))) {
            whileOpen(() -> outbox.claim(id).ifPresent(delivery ->
                    deliverClaimed(delivery, details(delivery, B2TestRelease.packaged()))));
        }
    }

    @Transactional(propagation = Propagation.NEVER)
    Status deliverClaimed(BillingMailOutbox.Delivery delivery, String displayDetails) {
        Status outcome;
        try {
            var message = smtp.createMimeMessage();
            var helper = new MimeMessageHelper(message, false, "UTF-8");
            helper.setFrom(from);
            helper.setTo(delivery.recipient());
            helper.setSubject(delivery.kind().subject());
            helper.setText(delivery.kind().html(displayDetails, contact), true);
            message.setHeader("X-ATStudio-Billing-Event", delivery.fingerprint());
            relay.send(message);
            outcome = Status.ACCEPTED;
        } catch (Exception unconfirmed) {
            // The relay may already have submitted it. An operator must reconcile this attempt.
            outcome = Status.UNKNOWN;
        }
        outbox.finish(delivery.id(), outcome);
        return outcome;
    }

    static String details(BillingMailOutbox.Delivery delivery, boolean rehearsal) {
        if (!rehearsal) return delivery.details();
        return switch (delivery.kind()) {
            case INQUIRY_RECEIVED, INQUIRY_ANSWERED, OPERATOR_INQUIRY, OPERATOR_RECONCILIATION ->
                    delivery.details();
            default -> "[가오픈 시험 결제] 실제 청구나 환불은 발생하지 않습니다.\n" + delivery.details();
        };
    }
}
