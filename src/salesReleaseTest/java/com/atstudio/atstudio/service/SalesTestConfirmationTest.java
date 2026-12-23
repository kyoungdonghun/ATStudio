package com.atstudio.atstudio.service;

import com.atstudio.atstudio.common.exception.BUSINESS_ERROR;
import com.atstudio.atstudio.common.exception.BusinessException;
import com.atstudio.atstudio.config.JpaConfig;
import com.atstudio.atstudio.config.PaymentProperties;
import com.atstudio.atstudio.dto.payment.BillingAgreementConfirmRequest;
import com.atstudio.atstudio.dto.payment.BillingAgreementPrepareRequest;
import com.atstudio.atstudio.entity.Subscription;
import com.atstudio.atstudio.entity.User;
import com.atstudio.atstudio.entity.enums.*;
import com.atstudio.atstudio.repository.PaymentOrderRepository;
import com.atstudio.atstudio.repository.SubscriptionRepository;
import com.atstudio.atstudio.repository.UserRepository;
import com.atstudio.atstudio.security.CustomUserDetails;
import com.atstudio.atstudio.service.payment.billing.BillingCustomerKeyGenerator;
import com.atstudio.atstudio.service.payment.billing.BillingKeyCrypto;
import com.atstudio.atstudio.service.payment.provider.recurring.*;
import com.atstudio.atstudio.service.payment.provider.refund.PaymentRefundProviderCommand;
import com.atstudio.atstudio.service.payment.provider.refund.PaymentRefundProviderResult;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.ValueSource;
import org.springframework.aop.support.DefaultPointcutAdvisor;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.beans.factory.config.BeanDefinition;
import org.springframework.boot.data.jpa.test.autoconfigure.DataJpaTest;
import org.springframework.boot.jdbc.test.autoconfigure.AutoConfigureTestDatabase;
import org.springframework.boot.test.context.TestConfiguration;
import org.springframework.context.ApplicationContext;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Import;
import org.springframework.context.annotation.Role;
import org.springframework.core.io.FileSystemResource;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.jdbc.datasource.init.ResourceDatabasePopulator;
import org.springframework.test.context.bean.override.mockito.MockitoBean;
import org.springframework.test.context.bean.override.mockito.MockitoSpyBean;
import org.springframework.test.context.DynamicPropertyRegistry;
import org.springframework.test.context.DynamicPropertySource;
import org.springframework.transaction.annotation.Propagation;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.transaction.support.TransactionSynchronizationManager;
import org.springframework.web.server.ResponseStatusException;

import javax.sql.DataSource;
import java.math.BigDecimal;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.time.LocalDate;
import java.time.OffsetDateTime;
import java.util.Collections;
import java.util.HexFormat;
import java.util.List;
import java.util.UUID;
import java.util.concurrent.*;

import static org.assertj.core.api.Assertions.*;
import static org.mockito.BDDMockito.given;
import static org.mockito.Mockito.any;
import static org.mockito.Mockito.doAnswer;
import static org.mockito.Mockito.eq;

@DataJpaTest(showSql = false, properties = "app.background-tasks.enabled=false")
@AutoConfigureTestDatabase(replace = AutoConfigureTestDatabase.Replace.ANY)
@Import({JpaConfig.class, PaymentProperties.class, PaymentCommandKeyFactory.class, PricingConsentService.class,
        BillingAgreementApplicationService.class, BillingAgreementPrepareTransactionService.class,
        BillingAgreementCleanupProviderExecutor.class, PaymentCommandTransactionService.class,
        BillingCustomerKeyGenerator.class, SalesTestConfirmationTest.Setup.class})
@Transactional(propagation = Propagation.NOT_SUPPORTED)
class SalesTestConfirmationTest {
    private static final String CLIENT = "test_ck_offline_stub";
    private static final String SECRET = "test_sk_offline_stub";
    private static final String GMAIL = "offline.test.134@gmail.com";
    private static final String BASE = "http://127.0.0.1:19413/subscriptions/checkout/";
    private static final BigDecimal PRICE = BigDecimal.valueOf(9900);
    private static final BillingAgreementPrepareRequest PLAN =
            new BillingAgreementPrepareRequest(1L, BillingCycle.MONTHLY, PaymentPurpose.SUBSCRIBE);

    @MockitoBean PlaylistService playlists;
    @MockitoBean PaymentReceiptEvidenceService receipt;
    @MockitoBean PaymentReconciliationIncidentService incidents;
    @MockitoBean BillingAgreementCleanupTransactionService cleanup;
    @MockitoBean BillingKeyCrypto crypto;
    @MockitoSpyBean BillingAgreementPrepareTransactionService prepares;
    @Autowired ApplicationContext context;
    @Autowired DataSource source;
    @Autowired JdbcTemplate db;
    @Autowired UserRepository users;
    @Autowired SubscriptionRepository plans;
    @Autowired BillingAgreementApplicationService service;
    @Autowired SalesOrderEvidence evidence;
    @Autowired PaymentProperties properties;
    @Autowired TossBillingProvider provider;
    @Autowired Probe probe;
    private CustomUserDetails buyer;
    private BillingAgreementConfirmRequest request;
    private static String usageDate;

    @DynamicPropertySource static void usage(DynamicPropertyRegistry properties) {
        properties.add("sales.pc.usage-date", () -> usageDate);
    }

    static class Probe {
        final List<String> calls = new CopyOnWriteArrayList<>();
        String failure;
        BillingChargeCommand sent;
        Runnable issued;
    }

    @TestConfiguration
    static class Setup {
        @Bean @Role(BeanDefinition.ROLE_INFRASTRUCTURE)
        static DefaultPointcutAdvisor testGuard(ApplicationContext context) throws Exception {
            return new SalesTestConfirmation(context, GMAIL, true, digest(CLIENT), digest(SECRET),
                    (owner, order) -> context.getBean(Probe.class).calls.add("paid:" + owner + ":" + order)).advisor();
        }

        @Bean SalesOrderEvidence evidence(PaymentOrderRepository orders, DataSource source) {
            return new SalesOrderEvidence(orders, source);
        }

        @Bean SalesPeriodGrant grant(JdbcTemplate db) { return new SalesPeriodGrant(db); }
        @Bean Probe probe() { return new Probe(); }

        @Bean TossBillingProvider offlineProvider(PaymentProperties properties, Probe probe) {
            return new OfflineProvider(properties, probe);
        }
    }

    // The real deterministic descriptor is safe. Override every method that can use HTTP.
    static class OfflineProvider extends TossBillingProvider {
        private final Probe probe;

        OfflineProvider(PaymentProperties properties, Probe probe) {
            super(properties);
            this.probe = probe;
        }

        @Override public BillingAgreementConfirmResult confirmAgreement(BillingAgreementConfirmCommand command) {
            assertThat(TransactionSynchronizationManager.isActualTransactionActive()).isFalse();
            probe.calls.add("issue");
            probe.issued.run();
            if ("issue".equals(probe.failure)) throw new IllegalStateException();
            return BillingAgreementConfirmResult.success("stub-key", "CARD", "masked", "{}");
        }

        @Override public BillingChargeResult charge(BillingChargeCommand command) {
            assertThat(TransactionSynchronizationManager.isActualTransactionActive()).isFalse();
            probe.calls.add("charge");
            probe.sent = command;
            if ("unknown".equals(probe.failure)) throw new IllegalStateException();
            if ("declined".equals(probe.failure)) return BillingChargeResult.failure("INVALID_CARD_NUMBER", "declined");
            return BillingChargeResult.success("stub-tx", "CARD", "masked",
                    "{\"approvedAt\":\"" + OffsetDateTime.now() + "\"}");
        }

        @Override public BillingAgreementCancelResult cancelAgreement(BillingAgreementCancelCommand command) {
            throw new AssertionError("Unexpected cleanup");
        }
        @Override public ProviderPaymentLookupResult findPaymentByOrderId(String orderId) {
            throw new AssertionError("Unexpected lookup");
        }
        @Override public PaymentRefundProviderResult cancelPayment(PaymentRefundProviderCommand command) {
            throw new AssertionError("Unexpected refund");
        }
    }

    private static String digest(String key) throws Exception {
        return HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(key.getBytes(StandardCharsets.UTF_8)));
    }

    @BeforeEach void prepare() throws Exception {
        usageDate = LocalDate.now(PilotAccess.SEOUL).toString();
        try (var connection = source.getConnection()) {
            assertThat(connection.getMetaData().getURL()).startsWith("jdbc:h2:mem:");
        }
        db.execute("SET MODE MySQL");
        for (String table : List.of("sales_entitlement_decision", "sales_entitlement", "sales_license_period", "sales_recording",
                "sales_payment_period", "sales_order_period", "sales_order_terms", "sales_order_consent", "sales_order_quote")) {
            db.execute("DROP TABLE IF EXISTS " + table);
        }
        for (String table : List.of("subscription_payments","payment_orders","billing_agreements",
                "user_subscriptions","subscriptions","users")) db.update("DELETE FROM " + table);
        db.execute("ALTER TABLE subscriptions ALTER COLUMN id RESTART WITH 1");
        db.execute("ALTER TABLE users ALTER COLUMN id RESTART WITH 3");
        new ResourceDatabasePopulator(
                new FileSystemResource("src/salesCandidate/resources/sales-order-evidence.sql"),
                new FileSystemResource("src/salesCandidate/resources/sales-license-evidence.sql")).execute(source);
        probe.calls.clear();
        probe.failure = null;
        probe.issued = () -> {};
        properties.getToss().setClientKey(CLIENT);
        properties.getToss().setSecretKey(SECRET);
        properties.setBilling(new PaymentProperties.Billing());
        properties.getBilling().setAuthSuccessUrl(BASE + "success");
        properties.getBilling().setAuthFailUrl(BASE + "fail");
        given(crypto.encrypt("stub-key")).willReturn(new BillingKeyCrypto.ProtectedBillingKey("stored", "fingerprint"));
        given(crypto.decrypt("stored")).willReturn("stub-key");
        buyer = CustomUserDetails.from(users.saveAndFlush(User.builder().nickname("offline").email(GMAIL)
                .phonePersonal("offline").job(UserJob.EDITOR).isVerified(true).build()));
        plans.saveAndFlush(Subscription.builder().name("STANDARD").userType(UserType.INDIVIDUAL)
                .priceMonthly(PRICE).priceYearly(BigDecimal.valueOf(99000)).downloadPerDay(10).build());
        var order = service.prepareBillingAgreement(buyer, PLAN, UUID.randomUUID().toString());
        request = new BillingAgreementConfirmRequest(order.orderId(), "offline-auth", order.checkout().customerKey(),
                PRICE, order.purchaseQuote().quoteId());
        evidence.accept(buyer.getId(), request.orderId(), request.quoteId(), Collections.nCopies(5, true), true);
    }

    private void confirm() { service.confirmBillingAgreement(buyer, request); }
    private void blocked() { assertThatThrownBy(this::confirm).isInstanceOf(RuntimeException.class); }
    private int attempts() { return db.queryForObject("SELECT SUM(provider_attempt) FROM payment_orders", Integer.class); }

    @Test void overlappingPrepareKeepsOneUsableOrder() throws Exception {
        db.update("DELETE FROM sales_order_consent");
        db.update("DELETE FROM sales_order_quote");
        db.update("DELETE FROM payment_orders");
        var key = UUID.randomUUID().toString();
        var admitted = new CountDownLatch(1);
        var finish = new CountDownLatch(1);
        doAnswer(call -> {
            // The first request has seen an empty ledger but has not yet inserted the order.
            admitted.countDown();
            assertThat(finish.await(10, TimeUnit.SECONDS)).isTrue();
            return call.callRealMethod();
        }).doCallRealMethod().when(prepares).ensureAgreement(eq(buyer.getId()), eq(PLAN), any());
        var executor = Executors.newSingleThreadExecutor();
        try {
            var first = executor.submit(() -> service.prepareBillingAgreement(buyer, PLAN, key));
            assertThat(admitted.await(10, TimeUnit.SECONDS)).isTrue();
            Throwable second = catchThrowable(() -> service.prepareBillingAgreement(buyer, PLAN, UUID.randomUUID().toString()));
            finish.countDown();
            var order = first.get(10, TimeUnit.SECONDS);
            assertThat(db.queryForList("SELECT order_id FROM payment_orders", String.class)).containsExactly(order.orderId());
            assertThat(second).isInstanceOf(BusinessException.class);
            assertThat(service.prepareBillingAgreement(buyer, PLAN, key).orderId()).isEqualTo(order.orderId());
            assertThatThrownBy(() -> service.prepareBillingAgreement(buyer, PLAN, UUID.randomUUID().toString()))
                    .isInstanceOf(BusinessException.class);
            request = new BillingAgreementConfirmRequest(order.orderId(), "offline-auth", order.checkout().customerKey(),
                    PRICE, order.purchaseQuote().quoteId());
            evidence.accept(buyer.getId(), request.orderId(), request.quoteId(), Collections.nCopies(5, true), true);
            confirm();
            blocked();
            assertThat(attempts()).isOne();
            assertThat(probe.calls).containsExactly("issue", "charge", "paid:3:" + order.orderId());
        } finally {
            finish.countDown();
            executor.shutdownNow();
        }
    }

    @Test void concurrentDuplicateCannotIssueOrChargeTwice() throws Exception {
        var ready = new CountDownLatch(1);
        var finish = new CountDownLatch(1);
        probe.issued = () -> {
            ready.countDown();
            try {
                assertThat(finish.await(10, TimeUnit.SECONDS)).isTrue();
            } catch (InterruptedException interrupted) {
                throw new AssertionError(interrupted);
            }
        };
        var executor = Executors.newSingleThreadExecutor();
        try {
            var first = executor.submit(this::confirm);
            assertThat(ready.await(10, TimeUnit.SECONDS)).isTrue();
            assertThat(attempts()).isOne();
            assertThatThrownBy(this::confirm).isInstanceOfSatisfying(ResponseStatusException.class,
                    pending -> assertThat(pending.getStatusCode().value()).isEqualTo(409));
            finish.countDown();
            first.get(10, TimeUnit.SECONDS);
        } finally {
            finish.countDown();
            executor.shutdownNow();
        }
        assertThatThrownBy(this::confirm).isInstanceOfSatisfying(BusinessException.class,
                failure -> assertThat(failure.getErrorCode()).isEqualTo(BUSINESS_ERROR.PAYMENT_ORDER_INVALID_STATE));
        assertThat(probe.calls).containsExactly("issue","charge","paid:3:" + request.orderId());
        assertThat(probe.sent.customerName()).isNull();
        assertThat(probe.sent.customerEmail()).isNull();
        assertThat(probe.sent.amount()).isEqualByComparingTo(PRICE);
        assertThat(probe.sent.idempotencyKey()).isEqualTo("billing-initial-" + request.orderId() + "-attempt-1");
        assertThat(db.queryForObject("SELECT COUNT(*) FROM sales_payment_period", Integer.class)).isOne();
    }

    @ParameterizedTest @ValueSource(strings = {"issue", "declined", "unknown", "storage", "merchant", "expired"})
    void failureConsumesTheOrderAndNeverCleansUpExternally(String failure) {
        probe.failure = failure;
        if ("storage".equals(failure)) given(crypto.encrypt("stub-key")).willThrow(new IllegalStateException());
        if ("merchant".equals(failure)) probe.issued = () -> properties.getToss().setSecretKey("test_sk_other");
        if ("expired".equals(failure)) probe.issued = () -> usageDate = "2000-01-01";
        blocked();
        usageDate = LocalDate.now(PilotAccess.SEOUL).toString();
        properties.getToss().setSecretKey(SECRET);
        blocked();
        assertThatThrownBy(() -> service.prepareBillingAgreement(buyer, PLAN, UUID.randomUUID().toString()))
                .isInstanceOf(BusinessException.class);
        assertThat(attempts()).isOne();
        assertThat(probe.calls).containsExactlyElementsOf(List.of("declined", "unknown").contains(failure)
                ? List.of("issue", "charge") : List.of("issue"));
    }

    @ParameterizedTest @ValueSource(strings = {
            "DELETE FROM sales_order_consent",
            "UPDATE sales_order_quote SET next_amount=9990",
            "UPDATE sales_order_quote SET terms_version='obsolete'",
            "UPDATE sales_order_quote SET user_id=7",
            "UPDATE users SET is_verified=false",
            "UPDATE users SET role='ADMIN'",
            "UPDATE users SET user_type='BUSINESS'",
            "UPDATE users SET email='other@example.invalid'",
            "UPDATE subscriptions SET name='DELUXE'",
            "UPDATE payment_orders SET currency='USD'",
            "UPDATE payment_orders SET billing_cycle='YEARLY'",
            "UPDATE payment_orders SET provider_attempt=1",
            "UPDATE payment_orders SET status='PENDING_PROVIDER_CONFIRMATION',provider_attempt=1",
            "UPDATE payment_orders SET status='PROVIDER_SUCCEEDED',provider_attempt=1",
            "UPDATE payment_orders SET status='FAILED',provider_attempt=1"})
    void rejectsInvalidOrPreviouslySubmittedDatabaseState(String mutation) {
        db.update(mutation);
        blocked();
        assertThat(probe.calls).isEmpty();
    }

    @Test void rejectsMerchantDriftAndInvalidRequestsBeforeClaim() throws Exception {
        assertThatThrownBy(() -> new SalesTestConfirmation(context,GMAIL,false,digest(CLIENT),digest(SECRET),(a,b) -> {}))
                .isInstanceOf(IllegalStateException.class);
        properties.getToss().setSecretKey("live_sk_offline");
        blocked();
        properties.getToss().setSecretKey(SECRET);
        properties.getToss().setClientKey("test_ck_different");
        blocked();
        properties.getToss().setClientKey(CLIENT);
        properties.getBilling().setAuthFailUrl(BASE + "other");
        blocked();
        properties.getBilling().setAuthFailUrl(BASE + "fail");
        properties.getBilling().setIssueUrl("http://invalid.example");
        blocked();
        properties.getBilling().setIssueUrl(new PaymentProperties.Billing().getIssueUrl());
        var valid = request;
        for (var invalid : List.of(
                new BillingAgreementConfirmRequest(valid.orderId()," ",valid.customerKey(),PRICE,valid.quoteId()),
                new BillingAgreementConfirmRequest(valid.orderId(),"auth",valid.customerKey(),PRICE,null),
                new BillingAgreementConfirmRequest(valid.orderId(),"auth",valid.customerKey(),PRICE,UUID.randomUUID().toString()),
                new BillingAgreementConfirmRequest(valid.orderId(),"auth",valid.customerKey(),BigDecimal.ONE,valid.quoteId()),
                new BillingAgreementConfirmRequest(valid.orderId(),"auth","ats_billing_" + "x".repeat(32),PRICE,valid.quoteId()))) {
            request = invalid;
            blocked();
        }
        assertThat(attempts()).isZero();
        assertThat(probe.calls).isEmpty();
    }

    @Test void directConnectorCallsAndOtherOperationsAreUnavailable() {
        assertThatThrownBy(() -> provider.confirmAgreement(null)).isInstanceOf(IllegalStateException.class);
        assertThatThrownBy(() -> provider.charge(null)).isInstanceOf(IllegalStateException.class);
        assertThatThrownBy(() -> provider.cancelAgreement(null)).isInstanceOf(IllegalStateException.class);
        assertThatThrownBy(() -> provider.cancelPayment(null)).isInstanceOf(IllegalStateException.class);
        assertThatThrownBy(() -> provider.findPaymentByOrderId(request.orderId())).isInstanceOf(IllegalStateException.class);
        assertThat(provider.isLookupConfigured()).isFalse();
        assertThat(probe.calls).isEmpty();
    }
}
