package com.atstudio.atstudio.service.mail;

import com.atstudio.atstudio.config.JpaConfig;
import com.atstudio.atstudio.entity.BillingMailNotice;
import com.atstudio.atstudio.entity.BillingMailNotice.Status;
import com.atstudio.atstudio.entity.User;
import com.atstudio.atstudio.repository.BillingMailNoticeRepository;
import com.atstudio.atstudio.repository.UserRepository;
import com.atstudio.atstudio.service.RenewalNoticeService;
import com.atstudio.atstudio.service.PricingConsentService;
import jakarta.mail.Message;
import jakarta.mail.Session;
import jakarta.mail.internet.MimeMessage;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.data.jpa.test.autoconfigure.DataJpaTest;
import org.springframework.context.ApplicationEventPublisher;
import org.springframework.context.annotation.Import;
import org.springframework.mail.MailSendException;
import org.springframework.mail.javamail.JavaMailSender;
import org.springframework.test.context.bean.override.mockito.MockitoBean;
import org.springframework.transaction.PlatformTransactionManager;
import org.springframework.transaction.annotation.Propagation;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.transaction.support.TransactionSynchronizationManager;
import org.springframework.transaction.support.TransactionTemplate;

import java.util.ArrayList;
import java.util.Properties;
import java.util.UUID;
import java.util.concurrent.Callable;
import java.util.concurrent.Executors;
import java.util.concurrent.TimeUnit;

import static com.atstudio.atstudio.service.mail.BillingMailEvent.Kind.*;
import static org.assertj.core.api.Assertions.assertThat;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.Mockito.*;

@DataJpaTest(properties = {"app.mail.billing.enabled=true", "app.mail.billing.dispatch-enabled=true",
        "app.mail.from=noreply@atmusic.co.kr", "spring.mail.properties.mail.smtp.auth=true",
        "app.mail.smtp-external-delivery=true",
        "app.mail.billing.contact-email=test.operator@gmail.com"})
@Import({JpaConfig.class, BillingMailOutbox.class, BillingMailDispatcher.class})
@Transactional(propagation = Propagation.NOT_SUPPORTED)
class BillingMailOutboxIntegrationTest {
    @Autowired UserRepository users;
    @Autowired BillingMailNoticeRepository notices;
    @Autowired BillingMailOutbox outbox;
    @Autowired BillingMailDispatcher dispatcher;
    @Autowired ApplicationEventPublisher events;
    @Autowired PlatformTransactionManager transactions;
    @MockitoBean JavaMailSender smtp;
    @MockitoBean AuthenticatedBillingRelay relay;
    @MockitoBean RenewalNoticeService reminders;
    @MockitoBean PricingConsentService prices;

    @BeforeEach
    void setUp() {
        notices.deleteAll();
        when(smtp.createMimeMessage()).thenAnswer(call -> new MimeMessage(Session.getInstance(new Properties())));
    }

    private User owner() {
        String name = UUID.randomUUID().toString().substring(0, 12);
        return users.saveAndFlush(User.builder().nickname(name).email(name + "@example.invalid").build());
    }

    private BillingMailEvent event(User owner, BillingMailEvent.Kind kind) {
        return new BillingMailEvent(owner.getId(), kind, "occurrence-1", "결제 1,000원\n이용권 <월간>");
    }

    private void record(BillingMailEvent event) {
        new TransactionTemplate(transactions).executeWithoutResult(tx -> events.publishEvent(event));
    }

    @Test
    void rollsBackWithBusinessActionAndDeduplicatesAcrossConcurrentCaptures() throws Exception {
        var event = event(owner(), PAYMENT_SUCCEEDED);
        new TransactionTemplate(transactions).executeWithoutResult(tx -> {
            events.publishEvent(event);
            tx.setRollbackOnly();
        });
        assertThat(notices.count()).isZero();
        var pool = Executors.newFixedThreadPool(2);
        try {
            Callable<Void> capture = () -> { record(event); return null; };
            var first = pool.submit(capture);
            var second = pool.submit(capture);
            first.get(10, TimeUnit.SECONDS);
            second.get(10, TimeUnit.SECONDS);
        } finally {
            pool.shutdownNow();
        }
        assertThat(notices.findAll()).extracting(BillingMailNotice::getStatus).containsExactly(Status.PENDING);
        verifyNoInteractions(smtp, relay);
    }

    @Test
    void dispatchesOnlyToOwnerOutsideThePaymentTransaction() {
        var first = owner();
        var second = owner();
        record(event(first, PAYMENT_SUCCEEDED));
        record(event(second, PAYMENT_SUCCEEDED));
        var delivered = new ArrayList<String>();
        doAnswer(call -> {
            assertThat(TransactionSynchronizationManager.isActualTransactionActive()).isFalse();
            MimeMessage message = call.getArgument(0);
            var to = message.getRecipients(Message.RecipientType.TO);
            assertThat(to).hasSize(1);
            delivered.add(to[0].toString());
            assertThat(message.getSubject()).isEqualTo(PAYMENT_SUCCEEDED.subject());
            assertThat(message.getContent().toString()).contains("1,000원<br>", "&lt;월간&gt;");
            assertThat(message.getHeader("X-ATStudio-Billing-Event", null)).matches("[0-9a-f]{64}");
            return null;
        }).when(relay).send(any(MimeMessage.class));
        dispatcher.dispatch();
        dispatcher.dispatch();
        assertThat(delivered).containsExactly(first.getEmail(), second.getEmail());
        assertThat(notices.findAll()).extracting(BillingMailNotice::getStatus).containsOnly(Status.ACCEPTED);
    }

    @Test
    void interruptedAndUncertainAttemptsAreNeverAutomaticallyRetried() {
        User owner = owner();
        record(event(owner, REFUND_SUCCEEDED));
        long stuck = notices.findAll().get(0).getId();
        assertThat(outbox.claim(stuck)).isPresent();
        record(event(owner, CHANGE_CONFIRMED));
        doThrow(new MailSendException("synthetic timeout")).when(relay).send(any(MimeMessage.class));
        dispatcher.dispatch();
        // A new worker instance performs the next scheduler poll over the same database.
        new BillingMailDispatcher(notices, outbox, smtp, relay, "localhost", "noreply@atmusic.co.kr",
                "test.operator@gmail.com", true, true).dispatch();
        verify(relay, times(1)).send(any(MimeMessage.class));
        assertThat(notices.findAll()).extracting(BillingMailNotice::getStatus)
                .containsExactlyInAnyOrder(Status.CLAIMED, Status.UNKNOWN);
    }

    @Test
    void operatorAlertUsesOnlyConfiguredMailboxAndInternalIncidentNumber() throws Exception {
        record(BillingMailEvent.operatorIncident(123, 1));
        var message = new MimeMessage(Session.getInstance(new Properties()));
        when(smtp.createMimeMessage()).thenReturn(message);
        dispatcher.dispatch();
        verify(relay).send(message);
        assertThat(message.getAllRecipients()).extracting(Object::toString).containsExactly("test.operator@gmail.com");
        assertThat(message.getContent().toString()).contains("이슈 123번").doesNotContain("orderId", "failure", "@");
    }

    @Test
    void skipsWithdrawnOwnerAndObsoleteRenewalReminder() {
        User removed = owner();
        record(event(removed, PAYMENT_SUCCEEDED));
        removed.withdraw();
        users.saveAndFlush(removed);
        var reminder = event(owner(), RENEWAL_REMINDER);
        record(reminder);
        when(reminders.matchesCurrent(reminder)).thenReturn(false);
        dispatcher.dispatch();
        assertThat(notices.findAll()).extracting(BillingMailNotice::getStatus).containsOnly(Status.SUPPRESSED);
        verifyNoInteractions(smtp, relay);
    }

    @Test
    void aRestoredCurrentReminderCanDispatchAfterSuppressionOnlyOnce() {
        var reminder = event(owner(), RENEWAL_REMINDER);
        record(reminder);
        dispatcher.dispatch();
        assertThat(notices.findAll()).extracting(BillingMailNotice::getStatus).containsExactly(Status.SUPPRESSED);
        record(reminder);
        assertThat(notices.findAll()).extracting(BillingMailNotice::getStatus).containsExactly(Status.SUPPRESSED);
        var restored = new BillingMailEvent(reminder.userId(), reminder.kind(), reminder.eventKey(), "현재 이용권 명칭");
        when(reminders.matchesCurrent(restored)).thenReturn(true);
        when(reminders.reminderAtDispatch(restored)).thenReturn(java.util.Optional.of(restored));
        record(restored);
        dispatcher.dispatch();
        record(restored);
        dispatcher.dispatch();
        assertThat(notices.findAll()).extracting(BillingMailNotice::getStatus).containsExactly(Status.ACCEPTED);
        assertThat(notices.findAll()).extracting(BillingMailNotice::getDetails).containsExactly(restored.details());
        verify(relay, times(1)).send(any(MimeMessage.class));
    }

    @Test
    void refreshesOnlyPendingReminderAndNeverSendsStaleRetryInstructions() {
        var customer = owner();
        var stale = event(customer, RENEWAL_REMINDER);
        var current = new BillingMailEvent(stale.userId(), stale.kind(), stale.eventKey(), "연간 99,000원");
        var retry = event(customer, RENEWAL_FAILED);
        when(reminders.reminderAtDispatch(stale)).thenReturn(java.util.Optional.of(current));
        when(reminders.retryStillScheduled(retry)).thenReturn(false);
        record(stale);
        record(retry);
        dispatcher.dispatch();
        when(reminders.matchesCurrent(current)).thenReturn(true);
        record(current);
        dispatcher.dispatch();
        var reminder = notices.findAll().stream().filter(n -> n.getKind() == RENEWAL_REMINDER).findFirst().orElseThrow();
        assertThat(reminder.getDetails()).isEqualTo(current.details());
        assertThat(reminder.getStatus()).isEqualTo(Status.ACCEPTED);
        assertThat(notices.findAll()).filteredOn(n -> n.getKind() == RENEWAL_FAILED)
                .extracting(BillingMailNotice::getStatus).containsExactly(Status.SUPPRESSED);
        verify(relay, times(1)).send(any(MimeMessage.class));
    }

    @Test
    void priceRequestRestoredBeforeEffectiveDateCanSendOnlyOnce() {
        var price = event(owner(), PRICE_CONSENT_REQUESTED);
        record(price);
        dispatcher.dispatch();
        record(price);
        assertThat(notices.findAll()).extracting(BillingMailNotice::getStatus).containsExactly(Status.SUPPRESSED);
        when(prices.isCurrentRequest(price)).thenReturn(true);
        record(price);
        dispatcher.dispatch();
        record(price);
        dispatcher.dispatch();
        assertThat(notices.findAll()).extracting(BillingMailNotice::getStatus).containsExactly(Status.ACCEPTED);
        verify(relay).send(any(MimeMessage.class));
    }

    @Test
    void refusesDefaultLocalSmtpCaptureForExternalBillingDispatch() {
        org.assertj.core.api.Assertions.assertThatThrownBy(() -> new BillingMailDispatcher(notices, outbox, smtp, relay,
                "localhost", "noreply@atmusic.co.kr", "test.operator@gmail.com", false, false))
                .isInstanceOf(IllegalArgumentException.class);
        verifyNoInteractions(smtp, relay);
    }
}
