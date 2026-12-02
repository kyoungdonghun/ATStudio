package com.atstudio.atstudio.service.mail;

import jakarta.mail.MessagingException;
import org.springframework.boot.autoconfigure.condition.ConditionalOnProperty;
import org.springframework.mail.javamail.JavaMailSender;
import org.springframework.mail.javamail.MimeMessageHelper;
import org.springframework.stereotype.Component;

/** Sends one typed campaign notice via the same authenticated restricted relay as billing. */
@Component
@ConditionalOnProperty(prefix = "app.mail.billing", name = {"enabled", "dispatch-enabled"}, havingValue = "true")
public class OperationalMailSender {
    private final JavaMailSender mail;
    private final AuthenticatedBillingRelay relay;

    public OperationalMailSender(JavaMailSender mail, AuthenticatedBillingRelay relay) {
        this.mail = mail;
        this.relay = relay;
    }

    public void send(String recipient, String fingerprint, String subject, String html) {
        if (!BillingMailOutbox.singleMailbox(recipient) || fingerprint == null || !fingerprint.matches("[a-f0-9]{64}")
                || subject == null || subject.isBlank() || subject.chars().anyMatch(Character::isISOControl)) {
            throw new IllegalArgumentException("Invalid operational mail envelope");
        }
        try {
            var message = mail.createMimeMessage();
            var helper = new MimeMessageHelper(message, false, "UTF-8");
            helper.setFrom("noreply@atmusic.co.kr");
            helper.setTo(recipient);
            helper.setSubject(subject);
            helper.setText(html, true);
            message.setHeader("X-ATStudio-Billing-Event", fingerprint);
            relay.send(message);
        } catch (MessagingException failure) {
            throw new IllegalStateException("Cannot construct operational mail");
        }
    }
}
