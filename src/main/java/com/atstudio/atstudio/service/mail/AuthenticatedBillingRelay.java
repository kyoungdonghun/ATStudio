package com.atstudio.atstudio.service.mail;

import jakarta.mail.AuthenticationFailedException;
import jakarta.mail.MessagingException;
import jakarta.mail.Transport;
import jakarta.mail.internet.MimeMessage;
import org.eclipse.angus.mail.smtp.SMTPTransport;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.autoconfigure.condition.ConditionalOnProperty;
import org.springframework.mail.javamail.JavaMailSender;
import org.springframework.mail.javamail.JavaMailSenderImpl;
import org.springframework.stereotype.Component;

@Component
@ConditionalOnProperty(prefix = "app.mail.billing", name = {"enabled", "dispatch-enabled"}, havingValue = "true")
public class AuthenticatedBillingRelay {
    private final JavaMailSenderImpl sender;

    @Autowired
    public AuthenticatedBillingRelay(JavaMailSender configured) {
        this(requireConfiguredSender(configured), 19125);
    }

    AuthenticatedBillingRelay(JavaMailSenderImpl configured, int requiredPort) {
        String host = configured.getHost();
        if (!("127.0.0.1".equals(host) || "::1".equals(host) || "localhost".equalsIgnoreCase(host))
                || configured.getPort() != requiredPort || !"atstudio-app".equals(configured.getUsername())
                || configured.getPassword() == null || configured.getPassword().isBlank()
                || !Boolean.parseBoolean(configured.getSession().getProperty("mail.smtp.auth"))) {
            throw new IllegalArgumentException("Billing delivery requires the configured restricted SMTP relay");
        }
        sender = new JavaMailSenderImpl() {
            @Override
            protected Transport connectTransport() throws MessagingException {
                Transport connected = super.connectTransport();
                // Angus can connect to an SMTP server without AUTH despite mail.smtp.auth=true.
                if (connected instanceof SMTPTransport smtp && smtp.getLastReturnCode() == 235) {
                    return connected;
                }
                connected.close();
                throw new AuthenticationFailedException("Restricted billing relay did not authenticate");
            }
        };
        sender.setSession(configured.getSession());
        sender.setProtocol("smtp");
        sender.setHost(host);
        sender.setPort(requiredPort);
        sender.setUsername(configured.getUsername());
        sender.setPassword(configured.getPassword());
    }

    private static JavaMailSenderImpl requireConfiguredSender(JavaMailSender sender) {
        if (sender instanceof JavaMailSenderImpl configured) return configured;
        throw new IllegalArgumentException("Billing delivery requires the configured SMTP session");
    }

    public void send(MimeMessage message) {
        sender.send(message);
    }
}
