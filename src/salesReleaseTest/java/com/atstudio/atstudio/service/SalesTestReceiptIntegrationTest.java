package com.atstudio.atstudio.service;

import com.atstudio.atstudio.config.BackgroundTasksConfiguration;
import com.atstudio.atstudio.config.JpaConfig;
import com.atstudio.atstudio.config.PaymentProperties;
import com.atstudio.atstudio.dto.payment.BillingAgreementConfirmRequest;
import com.atstudio.atstudio.dto.payment.BillingAgreementPrepareRequest;
import com.atstudio.atstudio.entity.Subscription;
import com.atstudio.atstudio.entity.User;
import com.atstudio.atstudio.entity.enums.BillingCycle;
import com.atstudio.atstudio.entity.enums.PaymentPurpose;
import com.atstudio.atstudio.entity.enums.UserType;
import com.atstudio.atstudio.repository.PaymentOrderRepository;
import com.atstudio.atstudio.service.mail.*;
import com.atstudio.atstudio.service.payment.provider.recurring.BillingChargeResult;
import jakarta.mail.Session;
import jakarta.mail.internet.MimeMessage;
import org.junit.jupiter.api.*;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.ValueSource;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.data.jpa.test.autoconfigure.DataJpaTest;
import org.springframework.boot.jdbc.test.autoconfigure.AutoConfigureTestDatabase;
import org.springframework.boot.test.context.TestConfiguration;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Import;
import org.springframework.core.io.FileSystemResource;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.jdbc.datasource.init.ResourceDatabasePopulator;
import org.springframework.mail.MailSendException;
import org.springframework.mail.javamail.JavaMailSender;
import org.springframework.test.context.bean.override.mockito.MockitoBean;
import org.springframework.transaction.PlatformTransactionManager;
import org.springframework.transaction.annotation.Propagation;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.transaction.support.TransactionSynchronizationManager;
import org.springframework.transaction.support.TransactionTemplate;

import javax.sql.DataSource;
import java.math.BigDecimal;
import java.time.OffsetDateTime;
import java.util.Collections;
import java.util.Properties;
import java.util.UUID;
import java.util.concurrent.Callable;
import java.util.concurrent.CyclicBarrier;
import java.util.concurrent.Executors;
import java.util.concurrent.TimeUnit;

import static com.atstudio.atstudio.entity.BillingMailNotice.Status.*;
import static com.atstudio.atstudio.service.mail.BillingMailEvent.Kind.PAYMENT_SUCCEEDED;
import static org.assertj.core.api.Assertions.*;
import static org.mockito.Mockito.*;

@DataJpaTest(showSql = false, properties = {
        "app.background-tasks.enabled=false", "app.mail.billing.enabled=true", "app.mail.billing.dispatch-enabled=true",
        "spring.mail.host=127.0.0.1", "spring.mail.properties.mail.smtp.auth=true", "app.mail.smtp-external-delivery=true",
        "app.mail.from=noreply@atmusic.co.kr", "app.mail.billing.contact-email=test.operator@gmail.com",
        "app.payment.toss.client-key=test_ck_fixture", "app.payment.toss.secret-key=test_sk_fixture",
        "sales.local.decision=true"
})
@AutoConfigureTestDatabase(replace = AutoConfigureTestDatabase.Replace.ANY)
@Import({JpaConfig.class, BackgroundTasksConfiguration.class, PaymentProperties.class, PaymentCommandKeyFactory.class,
        BillingAgreementPrepareTransactionService.class, PaymentCommandTransactionService.class,
        PaymentReconciliationTransactionService.class, BillingMailOutbox.class, RenewalNoticeService.class,
        PaymentRecoveryReadService.class, PaymentReconciliationIncidentService.class, BillingAgreementApplicationService.class,
        BillingAgreementCommandIntegrationTestSupport.ProviderConfiguration.class, SalesTestReceiptIntegrationTest.Config.class,
        BillingMailDispatcher.class, SalesTestReceipt.class})
@Transactional(propagation = Propagation.NOT_SUPPORTED)
@TestInstance(TestInstance.Lifecycle.PER_CLASS)
class SalesTestReceiptIntegrationTest extends BillingAgreementCommandIntegrationTestSupport {
    @TestConfiguration
    static class Config {
        @Bean SalesPeriodGrant grant(JdbcTemplate db) { return new SalesPeriodGrant(db); }
        @Bean SalesOrderEvidence evidence(PaymentOrderRepository orders, DataSource source) {
            return new SalesOrderEvidence(orders, source);
        }
    }

    private static final String INBOX = "ats.fixture.test@gmail.com";
    @Autowired JdbcTemplate db;
    @Autowired SalesOrderEvidence evidence;
    @Autowired PlatformTransactionManager transactions;
    @Autowired BillingMailOutbox outbox;
    @Autowired SalesTestReceipt receipt;
    @Autowired PaymentProperties payment;
    @MockitoBean JavaMailSender smtp;
    @MockitoBean AuthenticatedBillingRelay relay;
    private long owner;
    private String order;
    private String fingerprint;

    @BeforeAll
    void schema(@Autowired DataSource source) throws Exception {
        try (var connection = source.getConnection()) {
            assertThat(connection.getMetaData().getURL()).startsWith("jdbc:h2:mem:");
        }
        db.execute("SET MODE MySQL");
        new ResourceDatabasePopulator(
                new FileSystemResource("src/salesCandidate/resources/sales-order-evidence.sql"),
                new FileSystemResource("src/salesCandidate/resources/sales-refund.sql"),
                new FileSystemResource("src/salesCandidate/resources/sales-license-evidence.sql")).execute(source);
    }

    @BeforeEach
    void paidOrder() {
        when(smtp.createMimeMessage()).thenAnswer(call -> new MimeMessage(Session.getInstance(new Properties())));
        when(billingCustomerKeyGenerator.generate()).thenReturn(CUSTOMER_KEY);
        owner = userRepository.saveAndFlush(User.builder().nickname("selected").email(INBOX).isVerified(true).build()).getId();
        var plan = subscriptionRepository.saveAndFlush(Subscription.builder().name("STANDARD")
                .userType(UserType.INDIVIDUAL).priceMonthly(AMOUNT).priceYearly(BigDecimal.valueOf(99000))
                .downloadPerDay(10).maxWhitelistChannels(2).build());
        var other = userRepository.saveAndFlush(User.builder().nickname("other").email("other@example.invalid").build());
        new TransactionTemplate(transactions).executeWithoutResult(tx -> {
            outbox.record(new BillingMailEvent(owner, PAYMENT_SUCCEEDED, "older-order", "unrelated"));
            outbox.record(new BillingMailEvent(other.getId(), PAYMENT_SUCCEEDED, "other-order", "unrelated"));
            outbox.record(BillingMailEvent.operatorIncident(1, 1));
        });
        var prepared = service.prepareBillingAgreement(userDetails(owner),
                new BillingAgreementPrepareRequest(plan.getId(), BillingCycle.MONTHLY, PaymentPurpose.SUBSCRIBE),
                UUID.randomUUID().toString());
        order = prepared.orderId();
        var quote = prepared.purchaseQuote().quoteId();
        evidence.accept(owner, order, quote, Collections.nCopies(5, true), true);
        recurringPaymentProvider.chargeProbe(() -> recurringPaymentProvider.chargeResult(
                BillingChargeResult.success("fixture-tx", "CARD", "1234", """
                        {"approvedAt":"%s","method":"CARD","paymentKey":"fixture-tx","orderId":"%s",
                        "status":"DONE","totalAmount":9900}
                        """.formatted(OffsetDateTime.now(), order))));
        service.confirmBillingAgreement(userDetails(owner),
                new BillingAgreementConfirmRequest(order, "synthetic", CUSTOMER_KEY, prepared.amount(), quote));
        fingerprint = new BillingMailEvent(owner, PAYMENT_SUCCEEDED, order, "fixture").fingerprint();
        assertThat(status()).isEqualTo("PENDING");
        verifyNoInteractions(smtp, relay);
    }

    private String status() {
        return db.queryForObject("SELECT status FROM billing_mail_notices WHERE fingerprint=?", String.class, fingerprint);
    }

    @AfterEach
    void unrelatedRowsStillPending() {
        assertThat(db.queryForList("SELECT status FROM billing_mail_notices WHERE fingerprint<>?", String.class, fingerprint))
                .containsExactly("PENDING", "PENDING", "PENDING");
        db.update("DELETE FROM billing_mail_notices");
        db.update("DELETE FROM subscription_price_decisions");
    }

    @Test
    void onlyApprovedReceiptCommitsBeforeSubmissionAndCannotRepeat() {
        doAnswer(call -> {
            assertThat(TransactionSynchronizationManager.isActualTransactionActive()).isFalse();
            assertThat(status()).isEqualTo("CLAIMED");
            MimeMessage message = call.getArgument(0);
            assertThat(message.getAllRecipients()).extracting(Object::toString).containsExactly(INBOX);
            assertThat(message.getHeader("X-ATStudio-Billing-Event", null)).isEqualTo(fingerprint);
            assertThat(message.getSubject()).isEqualTo(PAYMENT_SUCCEEDED.subject());
            assertThat(message.getContent().toString()).contains("[TEST]", order, "STANDARD 월간", "9,900원");
            assertThatIllegalStateException().isThrownBy(() -> receipt.dispatch(owner, order, INBOX));
            return null;
        }).when(relay).send(any(MimeMessage.class));
        assertThat(receipt.dispatch(owner, order, INBOX)).isEqualTo(ACCEPTED);
        assertThat(status()).isEqualTo("ACCEPTED");
        assertThatIllegalStateException().isThrownBy(() -> receipt.dispatch(owner, order, INBOX));
        verify(relay).send(any(MimeMessage.class));
    }

    @Test
    void timeoutRetainsUnknownAndBlocksEveryRetry() {
        doThrow(new MailSendException("synthetic timeout")).when(relay).send(any(MimeMessage.class));
        assertThat(receipt.dispatch(owner, order, INBOX)).isEqualTo(UNKNOWN);
        assertThatIllegalStateException().isThrownBy(() -> receipt.dispatch(owner, order, INBOX));
        assertThat(status()).isEqualTo("UNKNOWN");
        verify(relay).send(any(MimeMessage.class));
    }

    @Test
    void concurrentCallersCanOnlySubmitOneReceipt() throws Exception {
        var barrier = new CyclicBarrier(2);
        var pool = Executors.newFixedThreadPool(2);
        Callable<String> attempt = () -> {
            barrier.await(5, TimeUnit.SECONDS);
            try {
                return receipt.dispatch(owner, order, INBOX).name();
            } catch (IllegalStateException refused) {
                assertThat(refused).hasMessageContaining("already claimed");
                return "REFUSED";
            }
        };
        try {
            var first = pool.submit(attempt);
            var second = pool.submit(attempt);
            assertThat(java.util.List.of(first.get(10, TimeUnit.SECONDS), second.get(10, TimeUnit.SECONDS)))
                    .containsExactlyInAnyOrder("ACCEPTED", "REFUSED");
            assertThat(status()).isEqualTo("ACCEPTED");
            verify(relay).send(any(MimeMessage.class));
        } finally {
            pool.shutdownNow();
        }
    }

    @ParameterizedTest
    @ValueSource(strings = {
            "UPDATE subscription_payments SET pg_transaction_id=UPPER(pg_transaction_id) WHERE user_id=?",
            "UPDATE sales_payment_period SET order_id=LOWER(order_id) WHERE user_id=?",
            "UPDATE sales_order_quote SET order_id=LOWER(order_id) WHERE user_id=?",
            "UPDATE sales_order_quote SET next_amount=1 WHERE user_id=?",
            "UPDATE sales_order_quote SET quoted_at=expires_at WHERE user_id=?",
            "UPDATE sales_order_quote SET expires_at=quoted_at WHERE user_id=?",
            "UPDATE sales_payment_period SET confirmed_kst='2000-01-01 00:00:00' WHERE user_id=?",
            "UPDATE sales_payment_period SET confirmed_kst='2099-01-01 00:00:00' WHERE user_id=?",
            "UPDATE sales_payment_period SET currency='krw' WHERE user_id=?",
            "UPDATE sales_order_quote SET plan_name='standard' WHERE user_id=?",
            "UPDATE sales_order_quote SET monthly_list_price=1 WHERE user_id=?",
            "UPDATE payment_orders SET provider_payload=REPLACE(provider_payload,'CARD','CASH') WHERE user_id=?",
            "UPDATE billing_agreements SET user_id=(SELECT id FROM users WHERE nickname='other') WHERE user_id=?",
            "UPDATE user_subscriptions SET user_id=(SELECT id FROM users WHERE nickname='other') WHERE user_id=?"
    })
    void inconsistentProofNeverClaimsOrSends(String change) {
        assertThat(db.update(change, owner)).isEqualTo(1);
        assertThatIllegalStateException().isThrownBy(() -> receipt.dispatch(owner, order, INBOX));
        assertThat(status()).isEqualTo("PENDING");
        verifyNoInteractions(smtp, relay);
    }

    @Test
    void mismatchedAuthorityOrEvidenceNeverConsumesTheClaim() {
        assertThatIllegalStateException().isThrownBy(() -> receipt.dispatch(owner + 1, order, INBOX));
        assertThatIllegalStateException().isThrownBy(() -> receipt.dispatch(owner, "ATS-BILL-20000101-00000000", INBOX));
        assertThatIllegalStateException().isThrownBy(() -> receipt.dispatch(owner, order, "other.fixture@gmail.com"));
        var toss = payment.getToss();
        var original = toss.getClientKey();
        try {
            toss.setClientKey("wrong-mode");
            assertThatIllegalStateException().isThrownBy(() -> receipt.dispatch(owner, order, INBOX));
        } finally {
            toss.setClientKey(original);
        }
        db.update("UPDATE users SET is_verified=false WHERE id=?", owner);
        assertThatIllegalStateException().isThrownBy(() -> receipt.dispatch(owner, order, INBOX));
        db.update("UPDATE users SET is_verified=true WHERE id=?", owner);
        db.update("UPDATE payment_orders SET amount=1 WHERE order_id=?", order);
        assertThatIllegalStateException().isThrownBy(() -> receipt.dispatch(owner, order, INBOX));
        db.update("UPDATE payment_orders SET amount=9900 WHERE order_id=?", order);
        db.update("UPDATE sales_payment_period SET plan_name='DELUXE' WHERE order_id=?", order);
        assertThatIllegalStateException().isThrownBy(() -> receipt.dispatch(owner, order, INBOX));
        db.update("UPDATE sales_payment_period SET plan_name='STANDARD' WHERE order_id=?", order);
        db.update("UPDATE payment_orders SET provider_payload='{}' WHERE order_id=?", order);
        assertThatIllegalStateException().isThrownBy(() -> receipt.dispatch(owner, order, INBOX));
        assertThat(status()).isEqualTo("PENDING");
        verifyNoInteractions(smtp, relay);
    }
}
