package com.atstudio.atstudio.service.mail;

import com.atstudio.atstudio.config.JpaConfig;
import com.atstudio.atstudio.entity.BillingAgreement;
import com.atstudio.atstudio.entity.BillingMailNotice;
import com.atstudio.atstudio.entity.User;
import com.atstudio.atstudio.entity.enums.BillingAgreementStatus;
import com.atstudio.atstudio.entity.enums.PaymentProviderType;
import com.atstudio.atstudio.repository.BillingAgreementRepository;
import com.atstudio.atstudio.repository.BillingMailNoticeRepository;
import com.atstudio.atstudio.repository.UserRepository;
import com.atstudio.atstudio.service.BillingAgreementCleanupTransactionService;
import com.atstudio.atstudio.service.PaymentOperationAuditLogService;
import com.atstudio.atstudio.service.PaymentReconciliationIncidentService;
import com.atstudio.atstudio.service.RenewalNoticeService;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.condition.EnabledIfEnvironmentVariable;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.data.jpa.test.autoconfigure.DataJpaTest;
import org.springframework.boot.test.context.TestConfiguration;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Import;
import org.springframework.mail.javamail.JavaMailSenderImpl;
import org.springframework.test.context.bean.override.mockito.MockitoBean;
import org.springframework.transaction.annotation.Propagation;
import org.springframework.transaction.annotation.Transactional;
import java.time.LocalDateTime;

import static org.assertj.core.api.Assertions.assertThat;

/** Invoked by test_billing_relay.py --journey with the real loopback SMTP server and a dry provider. */
@EnabledIfEnvironmentVariable(named = "ATSTUDIO_DRY_RELAY_PORT", matches = "[0-9]+")
@DataJpaTest(properties = {"app.mail.billing.enabled=true", "app.mail.billing.dispatch-enabled=true",
        "spring.mail.properties.mail.smtp.auth=true", "app.mail.smtp-external-delivery=true",
        "app.mail.from=noreply@atmusic.co.kr", "app.mail.billing.contact-email=test.operator@gmail.com"})
@Import({JpaConfig.class, BillingMailOutbox.class, BillingMailDispatcher.class,
        BillingAgreementCleanupTransactionService.class, BillingMailRelayJourneyTest.MailFixture.class})
@Transactional(propagation = Propagation.NOT_SUPPORTED)
class BillingMailRelayJourneyTest {
    @TestConfiguration
    static class MailFixture {
        @Bean
        JavaMailSenderImpl sender() {
            var smtp = new JavaMailSenderImpl();
            smtp.setHost("127.0.0.1");
            smtp.setPort(Integer.parseInt(System.getenv("ATSTUDIO_DRY_RELAY_PORT")));
            smtp.setUsername("atstudio-app");
            smtp.setPassword("only-for-synthetic-loopback");
            smtp.getJavaMailProperties().setProperty("mail.smtp.auth", "true");
            smtp.getJavaMailProperties().setProperty("mail.smtp.timeout", "15000");
            return smtp;
        }

        @Bean
        AuthenticatedBillingRelay relay(JavaMailSenderImpl sender) {
            return new AuthenticatedBillingRelay(sender, sender.getPort());
        }
    }

    @Autowired UserRepository users;
    @Autowired BillingAgreementRepository agreements;
    @Autowired BillingMailNoticeRepository notices;
    @Autowired BillingAgreementCleanupTransactionService cancellation;
    @Autowired BillingMailDispatcher dispatcher;
    @MockitoBean RenewalNoticeService reminders;
    @MockitoBean PaymentReconciliationIncidentService incidents;
    @MockitoBean PaymentOperationAuditLogService audit;

    @Test
    void cancellationCommitsAndDeliversThroughAuthenticatedSalesRelayOnce() {
        var user = users.saveAndFlush(User.builder().nickname("mailfixture").email("fixture@example.invalid").build());
        var agreement = agreements.saveAndFlush(BillingAgreement.builder().user(user).provider(PaymentProviderType.TOSS)
                .providerCustomerKey("local-dry-mail").status(BillingAgreementStatus.ACTIVE).build());
        cancellation.claimUserCancellation(user.getId(), LocalDateTime.now());
        assertThat(agreements.findById(agreement.getId()).orElseThrow().getStatus()).isEqualTo(BillingAgreementStatus.CANCELLED);
        assertThat(notices.findAll()).extracting(BillingMailNotice::getStatus).containsExactly(BillingMailNotice.Status.PENDING);
        dispatcher.dispatch();
        dispatcher.dispatch();
        assertThat(notices.findAll()).extracting(BillingMailNotice::getStatus).containsExactly(BillingMailNotice.Status.ACCEPTED);
    }
}
