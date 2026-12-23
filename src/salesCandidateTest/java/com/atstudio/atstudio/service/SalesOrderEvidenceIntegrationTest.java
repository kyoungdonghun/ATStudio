package com.atstudio.atstudio.service;

import com.atstudio.atstudio.common.exception.BusinessException;
import com.atstudio.atstudio.config.JpaConfig;
import com.atstudio.atstudio.config.PaymentProperties;
import com.atstudio.atstudio.controller.PaymentController;
import com.atstudio.atstudio.controller.PurchaseConsentController;
import com.atstudio.atstudio.controller.UserSubscriptionController;
import com.atstudio.atstudio.service.mail.BillingMailOutbox;
import com.atstudio.atstudio.service.payment.provider.recurring.BillingChargeResult;
import com.atstudio.atstudio.service.payment.provider.recurring.TossBillingProvider;
import com.atstudio.atstudio.dto.payment.*;
import com.atstudio.atstudio.dto.subscription.AdminSubscriptionCorrectionApproveRequest;
import com.atstudio.atstudio.dto.subscription.AdminSubscriptionCorrectionExecuteRequest;
import com.atstudio.atstudio.dto.subscription.AdminSubscriptionCorrectionRequest;
import com.atstudio.atstudio.security.CustomUserDetails;
import com.atstudio.atstudio.entity.*;
import com.atstudio.atstudio.entity.enums.*;
import org.junit.jupiter.api.*;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.data.jpa.test.autoconfigure.DataJpaTest;
import org.springframework.boot.jdbc.test.autoconfigure.AutoConfigureTestDatabase;
import org.springframework.context.annotation.Import;
import org.springframework.http.MediaType;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.security.authentication.UsernamePasswordAuthenticationToken;
import org.springframework.security.core.context.SecurityContextHolder;
import org.springframework.security.web.method.annotation.AuthenticationPrincipalArgumentResolver;
import org.springframework.test.web.servlet.setup.MockMvcBuilders;
import org.springframework.transaction.annotation.Propagation;
import org.springframework.transaction.annotation.Transactional;

import javax.sql.DataSource;
import java.math.BigDecimal;
import java.time.LocalDate;
import java.time.LocalDateTime;
import java.util.*;

import static org.assertj.core.api.Assertions.*;
import static org.mockito.BDDMockito.given;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

@DataJpaTest(properties = {"app.mail.billing.enabled=true", "app.mail.billing.dispatch-enabled=false",
        "sales.local.decision=true"})
@AutoConfigureTestDatabase(replace = AutoConfigureTestDatabase.Replace.ANY)
@Import({UserSubscriptionService.class, SubscriptionUpgradePaymentExecutor.class, SubscriptionScheduler.class, RecurringRenewalService.class, JpaConfig.class, PaymentProperties.class, PaymentCommandKeyFactory.class,
        BillingAgreementPrepareTransactionService.class, PaymentCommandTransactionService.class,
        PaymentReconciliationTransactionService.class, BillingMailOutbox.class, RenewalNoticeService.class,
        PaymentRecoveryReadService.class,
        AdminSubscriptionCorrectionService.class, AdminOperationAuditService.class, AdminOperationRejectionAuditService.class,
        PaymentReconciliationIncidentService.class, BillingAgreementApplicationService.class,
        BillingAgreementCommandIntegrationTestSupport.ProviderConfiguration.class, SalesOrderEvidenceIntegrationTest.TestConfig.class})
@Transactional(propagation = Propagation.NOT_SUPPORTED)
class SalesOrderEvidenceIntegrationTest extends BillingAgreementCommandIntegrationTestSupport {
    @org.springframework.boot.test.context.TestConfiguration
    static class TestConfig {
        @org.springframework.context.annotation.Bean
        SalesLicenseEvidence licenseEvidence(JdbcTemplate db) {
            return new SalesLicenseEvidence(db);
        }

        @org.springframework.context.annotation.Bean
        SalesPeriodGrant grant(JdbcTemplate db) {
            return new SalesPeriodGrant(db);
        }

        @org.springframework.context.annotation.Bean
        SalesOrderEvidence orderEvidence(com.atstudio.atstudio.repository.PaymentOrderRepository repo, DataSource source) {
            return new SalesOrderEvidence(repo, source);
        }
    }
    @Autowired org.springframework.transaction.PlatformTransactionManager manager;
    @Autowired SalesOrderEvidence evidence;
    @Autowired AdminSubscriptionCorrectionService corrections;
    @Autowired LicenseEvidence licenseEvidence;
    @Autowired BillingMailOutbox outbox;
    @Autowired RenewalNoticeService reminders;
    @Autowired PaymentCommandKeyFactory keys;
    @Autowired PaymentRecoveryReadService recovery;
    @Autowired DataSource source;
    @Autowired com.atstudio.atstudio.repository.CompanyCertificationRepository certifications;
    private JdbcTemplate db;
    private Long owner;
    private Long plan;
    private String key;
    private BillingAgreementPrepareResponse result;
    private final List<Boolean> yes = Collections.nCopies(5, true);

    static final List<String> SALES_TABLES = List.of("sales_refund_case", "sales_entitlement_decision", "sales_entitlement",
            "sales_payment_period", "sales_license_period", "sales_recording", "sales_order_period",
            "sales_order_consent", "sales_order_quote", "sales_order_terms");

    void resetSalesSchema(JdbcTemplate fixture) throws Exception {
        try (var connection = source.getConnection()) {
            assertThat(connection.getMetaData().getURL()).startsWith("jdbc:h2:mem:");
        }
        fixture.execute("SET MODE MySQL");
        for (String table : SALES_TABLES) fixture.execute("DROP TABLE IF EXISTS " + table);
        new org.springframework.jdbc.datasource.init.ResourceDatabasePopulator(
                new org.springframework.core.io.FileSystemResource("src/salesCandidate/resources/sales-order-evidence.sql"),
                new org.springframework.core.io.FileSystemResource("src/salesCandidate/resources/sales-refund.sql"),
                new org.springframework.core.io.FileSystemResource("src/salesCandidate/resources/sales-license-evidence.sql"))
                .execute(source);
    }

    @BeforeEach
    void create() throws Exception {
        db = new JdbcTemplate(source);
        resetSalesSchema(db);
        given(billingCustomerKeyGenerator.generate()).willReturn(CUSTOMER_KEY);
        owner = userRepository.saveAndFlush(User.builder().nickname("candidate").email("trial@example.invalid")
                .password("synthetic").userType(UserType.INDIVIDUAL).role(UserRole.USER).build()).getId();
        plan = subscriptionRepository.saveAndFlush(Subscription.builder().name("PREMIUM").description("synthetic")
                .userType(UserType.INDIVIDUAL).priceMonthly(BigDecimal.valueOf(99900))
                .priceYearly(BigDecimal.valueOf(999000)).downloadPerDay(10).maxWhitelistChannels(2).build()).getId();
        key = UUID.randomUUID().toString();
        recurringPaymentProvider.chargeProbe(() -> recurringPaymentProvider.chargeResult(success("initial")));
        result = prepare();
    }

    private static String payload() {
        return "{\"approvedAt\":\"" + java.time.OffsetDateTime.now(java.time.ZoneOffset.UTC) + "\"}";
    }

    private BillingChargeResult success(String tx) {
        return BillingChargeResult.success(tx, "CARD", "1234", payload());
    }

    private BillingAgreementPrepareResponse prepare() {
        return service.prepareBillingAgreement(userDetails(owner),
                new BillingAgreementPrepareRequest(plan, BillingCycle.YEARLY, PaymentPurpose.SUBSCRIBE), key);
    }

    private void accept() {
        evidence.accept(owner, result.orderId(), result.purchaseQuote().quoteId(), yes, true);
    }

    private void confirm() {
        confirm(result);
    }

    private void confirm(BillingAgreementPrepareResponse response) {
        confirm(response, response.purchaseQuote().quoteId());
    }

    private void confirm(BillingAgreementPrepareResponse response, String quoteId) {
        service.confirmBillingAgreement(userDetails(owner),
                new BillingAgreementConfirmRequest(response.orderId(), "synthetic", CUSTOMER_KEY,
                        response.amount(), quoteId));
    }

    @AfterEach
    void cleanCandidateRows() {
        db.update("DELETE FROM admin_subscription_corrections");
        db.update("DELETE FROM admin_operation_audit_logs");
        db.update("DELETE FROM billing_mail_notices");
        db.update("DELETE FROM company_certifications");
        db.update("DELETE FROM subscription_price_decisions");
        db.update("DELETE FROM subscription_price_changes");
    }

    private BillingAgreementPrepareResponse anotherOrder() {
        key = UUID.randomUUID().toString();
        var other = prepare();
        assertThat(other.orderId()).isNotEqualTo(result.orderId());
        evidence.accept(owner, other.orderId(), other.purchaseQuote().quoteId(), yes, true);
        return other;
    }

    @Test void orderInAuthenticationExcludesAnotherOrderForSameAgreement() {
        accept();
        var other = anotherOrder();
        recurringPaymentProvider.confirmProbe(() -> {
            recurringPaymentProvider.confirmProbe(() -> {});
            assertThatThrownBy(() -> confirm(other)).isInstanceOf(BusinessException.class);
        });
        confirm();
        assertThat(recurringPaymentProvider.calls()).containsExactly("prepare","prepare","confirm","charge");
        assertThat(subscriptionPaymentRepository.count()).isOne();
    }

    @Test void missingOrSwappedCallbackQuoteRejectedEvenOnReplay() {
        accept();
        var other = anotherOrder();
        assertThatThrownBy(() -> confirm(result, null)).isInstanceOf(BusinessException.class);
        assertThatThrownBy(() -> confirm(result, other.purchaseQuote().quoteId())).isInstanceOf(BusinessException.class);
        assertThatThrownBy(() -> confirm(other, result.purchaseQuote().quoteId())).isInstanceOf(BusinessException.class);
        assertThat(recurringPaymentProvider.calls()).containsExactly("prepare","prepare");
        confirm();
        assertThatThrownBy(() -> confirm(result, other.purchaseQuote().quoteId())).isInstanceOf(BusinessException.class);
        assertThat(recurringPaymentProvider.calls()).containsExactly("prepare","prepare","confirm","charge");
    }

    @Test void cardReplacementRejectsQuoteAndDoesNotChargeOrCreatePurchaseEvidence() {
        var today = LocalDate.now(PilotAccess.SEOUL);
        userSubscriptionRepository.saveAndFlush(UserSubscription.builder()
                .user(userRepository.findById(owner).orElseThrow())
                .subscription(subscriptionRepository.findById(plan).orElseThrow())
                .billingCycle(BillingCycle.YEARLY).startedAt(today.minusDays(1)).expiresAt(today.plusMonths(6)).build());
        var replacement = service.prepareBillingAgreement(userDetails(owner),
                new BillingAgreementPrepareRequest(plan, BillingCycle.YEARLY, PaymentPurpose.BILLING_AGREEMENT),
                UUID.randomUUID().toString());
        assertThat(replacement.purchaseQuote()).isNull();
        assertThat(replacement.amount()).isZero();
        assertThatThrownBy(() -> confirm(replacement, result.purchaseQuote().quoteId()))
                .isInstanceOf(BusinessException.class);
        confirm(replacement, null);
        confirm(replacement, null);
        assertThat(recurringPaymentProvider.calls()).containsExactly("prepare","prepare","confirm");
        assertThat(subscriptionPaymentRepository.count()).isZero();
        assertThat(db.queryForObject("SELECT COUNT(*) FROM sales_order_quote WHERE order_id=?",
                Integer.class, replacement.orderId())).isZero();
        assertThat(db.queryForObject("SELECT COUNT(*) FROM sales_order_consent", Integer.class)).isZero();
        assertThat(db.queryForObject("SELECT COUNT(*) FROM sales_order_period", Integer.class)).isZero();
    }

    @Test void unknownChargeBlocksDifferentOrderWithoutLosingOriginal() {
        accept();
        var other = anotherOrder();
        recurringPaymentProvider.chargeProbe(() -> recurringPaymentProvider.chargeResult(null));
        assertThatThrownBy(this::confirm).isInstanceOf(BusinessException.class);
        assertThatThrownBy(() -> confirm(other)).isInstanceOf(BusinessException.class);
        assertThat(recurringPaymentProvider.calls()).containsExactly("prepare","prepare","confirm","charge");
        assertThat(paymentOrderRepository.findByOrderId(result.orderId()).orElseThrow().getStatus())
                .isEqualTo(PaymentOrderStatus.PENDING_PROVIDER_CONFIRMATION);
        assertThat(paymentOrderRepository.findByOrderId(other.orderId()).orElseThrow().getStatus())
                .isEqualTo(PaymentOrderStatus.IN_PROGRESS);
        assertThat(subscriptionPaymentRepository.count()).isZero();
    }

    @Test void cardReplacementCannotReactivateCancelledRenewal() {
        accept();
        confirm();
        subscriptions.selfCancel(userDetails(owner));
        var replacement = service.prepareBillingAgreement(userDetails(owner),
                new BillingAgreementPrepareRequest(plan,BillingCycle.YEARLY,PaymentPurpose.BILLING_AGREEMENT),
                UUID.randomUUID().toString());
        confirm(replacement,null);
        assertThat(billingAgreementRepository.findAll().get(0).getStatus())
                .isEqualTo(BillingAgreementStatus.CANCELLED);
        assertThat(userSubscriptionRepository.findAll().get(0).getStatus()).isEqualTo(SubscriptionStatus.CANCELLED);
        assertThat(subscriptionPaymentRepository.count()).isOne();
        assertThat(dueIds(result.expectedNextBillingDate())).isEmpty();
    }

    @Test void ownerWithdrawnDuringAuthenticationCannotCharge() {
        accept();
        recurringPaymentProvider.confirmProbe(() -> db.update("UPDATE users SET is_deleted=TRUE WHERE id=?", owner));
        assertThatThrownBy(this::confirm).isInstanceOf(BusinessException.class);
        assertThat(recurringPaymentProvider.calls()).containsExactly("prepare","confirm","cancel");
        assertThat(subscriptionPaymentRepository.count()).isZero();
    }

    @Test void lostBusinessApprovalDuringAuthenticationCannotCharge() {
        db.update("UPDATE users SET user_type='BUSINESS' WHERE id=?", owner);
        db.update("UPDATE subscriptions SET user_type='BUSINESS' WHERE id=?", plan);
        key = UUID.randomUUID().toString();
        assertThatThrownBy(this::prepare).isInstanceOf(BusinessException.class);
        certifications.saveAndFlush(CompanyCertification.builder().user(userRepository.findById(owner).orElseThrow())
                .status(CompanyCertificationStatus.APPROVED).documentPath("synthetic").build());
        result = prepare();
        accept();
        recurringPaymentProvider.confirmProbe(() -> db.update("UPDATE company_certifications SET status='REJECTED'"));
        assertThatThrownBy(this::confirm).isInstanceOf(BusinessException.class);
        assertThat(recurringPaymentProvider.calls()).containsExactly("prepare","prepare","confirm","cancel");
        assertThat(subscriptionPaymentRepository.count()).isZero();
    }

    // The MySQL schema requires a real announcement actor even when prior test users have been removed.
    private Long createPriceAdministrator() {
        return userRepository.saveAndFlush(User.builder().nickname("price-admin").email("admin@example.invalid")
                .password("synthetic").userType(UserType.INDIVIDUAL).role(UserRole.ADMIN).build()).getId();
    }

    @Test void newScheduledPriceInvalidatesAcceptedQuoteBeforeCharge() {
        var actor = createPriceAdministrator();
        accept();
        recurringPaymentProvider.confirmProbe(() -> db.update("""
                INSERT INTO subscription_price_changes(subscription_id,billing_cycle,effective_on,
                previous_amount,new_amount,announced_by) VALUES (?,'YEARLY',?,999000,1050000,?)
                """, plan, LocalDate.now(PilotAccess.SEOUL).plusDays(15), actor));
        assertThatThrownBy(this::confirm).isInstanceOf(BusinessException.class);
        assertThat(recurringPaymentProvider.calls()).containsExactly("prepare","confirm","cancel");
        key = UUID.randomUUID().toString();
        var updated = prepare();
        assertThat(updated.purchaseQuote().priceVersion()).isNotEqualTo(result.purchaseQuote().priceVersion());
        assertThat(updated.purchaseQuote().nextAmount()).isEqualByComparingTo("1050000");
        assertThat(updated.purchaseQuote().monthlyListPrice()).isEqualByComparingTo("99900");
        assertThat(updated.amount()).isEqualByComparingTo("999000");
    }

    @Test void futureConsentCannotAuthorizeCharge() {
        accept();
        db.update("UPDATE sales_order_consent SET accepted_at=?", LocalDateTime.now(PilotAccess.SEOUL).plusMinutes(5));
        assertThatThrownBy(this::accept).isInstanceOf(BusinessException.class);
        assertThatThrownBy(this::confirm).isInstanceOf(BusinessException.class);
        assertThat(recurringPaymentProvider.calls()).containsExactly("prepare");
    }

    @Test void jsonConsentOnlyAcceptsExplicitBooleans() {
        var controller = new PurchaseConsentController(evidence);
        var mapper = tools.jackson.databind.json.JsonMapper.builder().build();
        String payload = """
                {"orderId":"%s","quoteId":"%s","confirmations":[true,true,true,true,%s],"renewalAccepted":%s}
                """;
        for (var pair : List.of(List.of("1", "true"), List.of("true", "\"true\""),
                List.of("null", "true"), List.of("true", "2"))) {
            var request = mapper.readValue(payload.formatted(result.orderId(), result.purchaseQuote().quoteId(),
                    pair.get(0), pair.get(1)), PurchaseConsentController.Request.class);
            assertThatThrownBy(() -> controller.accept(userDetails(owner), request)).isInstanceOf(BusinessException.class);
        }
        assertThat(db.queryForObject("SELECT COUNT(*) FROM sales_order_consent", Integer.class)).isZero();
        var accepted = mapper.readValue(payload.formatted(result.orderId(), result.purchaseQuote().quoteId(),
                "true", "true"), PurchaseConsentController.Request.class);
        assertThat(controller.accept(userDetails(owner), accepted).getStatusCode().is2xxSuccessful()).isTrue();
        assertThat(db.queryForObject("SELECT COUNT(*) FROM sales_order_consent", Integer.class)).isOne();
    }

    @Test void approvedBusinessMonthlyStandardCarriesItsOwnTerms() {
        db.update("UPDATE users SET user_type='BUSINESS' WHERE id=?", owner);
        db.update("UPDATE subscriptions SET name='STANDARD',user_type='BUSINESS' WHERE id=?", plan);
        certifications.saveAndFlush(CompanyCertification.builder().user(userRepository.findById(owner).orElseThrow())
                .status(CompanyCertificationStatus.APPROVED).documentPath("synthetic").build());
        result = service.prepareBillingAgreement(userDetails(owner),
                new BillingAgreementPrepareRequest(plan, BillingCycle.MONTHLY, PaymentPurpose.SUBSCRIBE),
                UUID.randomUUID().toString());
        assertThat(result.purchaseQuote().userType()).isEqualTo(UserType.BUSINESS);
        assertThat(result.purchaseQuote().planName()).isEqualTo("STANDARD");
        assertThat(result.purchaseQuote().rightsScope()).contains("자사 채널", "고객 납품 및 광고 제외");
        assertThat(result.amount()).isEqualByComparingTo(result.purchaseQuote().monthlyListPrice());
        assertThat(result.expectedNextBillingDate()).isEqualTo(LocalDate.now(PilotAccess.SEOUL).plusMonths(1));
        accept();
        confirm();
        assertThat(subscriptionPaymentRepository.count()).isOne();
    }

    private void routeCleanupToLocalProvider() {
        // The shared test setup mocks the executor. Exercise its real result mapping,
        // keeping the billing key and the provider strictly synthetic.
        var cleanup = new BillingAgreementCleanupProviderExecutor(billingKeyCrypto, List.of(recurringPaymentProvider));
        given(billingKeyCrypto.decrypt("encrypted-key")).willReturn("billing_raw_key");
        given(billingAgreementCleanupProviderExecutor.deleteBillingKey(PaymentProviderType.TOSS, "encrypted-key"))
                .willAnswer(invocation -> cleanup.deleteBillingKey(invocation.getArgument(0), invocation.getArgument(1)));
    }

    @Test void definitiveFailureAllowsNewOrderOnlyAfterCleanup() {
        routeCleanupToLocalProvider();
        accept();
        var other = anotherOrder();
        // Timestamp the retry at charge time via create()'s probe, after the fresh consent.
        recurringPaymentProvider.chargeResults(BillingChargeResult.failure("DECLINED", "synthetic"));
        recurringPaymentProvider.cancelProbe(() -> {
            assertThatThrownBy(() -> confirm(other)).isInstanceOf(BusinessException.class);
            key = UUID.randomUUID().toString();
            assertThatThrownBy(this::prepare).isInstanceOf(BusinessException.class);
        });
        assertThatThrownBy(this::confirm).isInstanceOf(BusinessException.class);
        assertThat(paymentOrderRepository.findByOrderId(result.orderId()).orElseThrow().getStatus())
                .isEqualTo(PaymentOrderStatus.FAILED);
        var cleaned = billingAgreementRepository.findAll().get(0);
        assertThat(cleaned.getStatus()).isEqualTo(BillingAgreementStatus.CANCELLED);
        assertThat(cleaned.getBillingKeyCleanupStatus()).isEqualTo(BillingKeyCleanupStatus.NONE);
        assertThat(cleaned.getBillingKeyCiphertext()).isNull();
        assertThat(cleaned.getBillingKeyFingerprint()).isNull();
        assertThat(incidentRepository.count()).isZero();
        assertThatThrownBy(() -> confirm(other)).isInstanceOf(BusinessException.class);
        var fresh = anotherOrder();
        assertThat(fresh.orderId()).isNotEqualTo(other.orderId());
        confirm(fresh);
        assertThat(recurringPaymentProvider.calls()).containsExactly(
                "prepare","prepare","confirm","charge","cancel","prepare","confirm","charge");
        assertThat(subscriptionPaymentRepository.count()).isOne();
    }

    @Test void unknownCleanupBlocksAnotherOrderAndKeepsReconciliationEvidence() {
        routeCleanupToLocalProvider();
        accept();
        recurringPaymentProvider.chargeResults(BillingChargeResult.failure("DECLINED", "synthetic"));
        recurringPaymentProvider.cancelResult(null);
        assertThatThrownBy(this::confirm).isInstanceOf(BusinessException.class);
        assertThatThrownBy(this::confirm).isInstanceOf(BusinessException.class);
        key = UUID.randomUUID().toString();
        assertThatThrownBy(this::prepare).isInstanceOf(BusinessException.class);
        var blocked = billingAgreementRepository.findAll().get(0);
        assertThat(blocked.getStatus()).isEqualTo(BillingAgreementStatus.CANCELLED);
        assertThat(blocked.getBillingKeyCleanupStatus()).isEqualTo(BillingKeyCleanupStatus.PENDING_PROVIDER_CONFIRMATION);
        assertThat(blocked.getBillingKeyCiphertext()).isEqualTo("encrypted-key");
        assertThat(blocked.getBillingKeyFingerprint()).isEqualTo("fingerprint");
        assertThat(incidentRepository.count()).isOne();
        assertThat(paymentOrderRepository.count()).isOne();
        assertThat(subscriptionPaymentRepository.count()).isZero();
        assertThat(userSubscriptionRepository.count()).isZero();
        assertThat(db.queryForObject("SELECT COUNT(*) FROM billing_mail_notices", Integer.class)).isZero();
        assertThat(recurringPaymentProvider.calls()).containsExactly("prepare","confirm","charge","cancel");
    }

    @Test void mismatchedPeriodAfterChargePreservesProviderSuccessForLocalRecovery() {
        accept();
        recurringPaymentProvider.chargeProbe(() -> {
            recurringPaymentProvider.chargeResult(success("initial"));
            db.update("UPDATE sales_order_quote SET next_date=?", result.expectedNextBillingDate().plusDays(1));
        });
        assertThatThrownBy(this::confirm).isInstanceOf(BusinessException.class);
        assertThat(paymentOrderRepository.findByOrderId(result.orderId()).orElseThrow().getStatus())
                .isEqualTo(PaymentOrderStatus.PROVIDER_SUCCEEDED);
        assertThat(subscriptionPaymentRepository.count()).isZero();
        assertThat(db.queryForObject("SELECT COUNT(*) FROM sales_order_period", Integer.class)).isZero();
        db.update("UPDATE sales_order_quote SET next_date=?", result.expectedNextBillingDate());
        db.update("UPDATE subscriptions SET price_monthly=99500 WHERE id=?", plan);
        confirm();
        assertThat(recurringPaymentProvider.calls()).containsExactly("prepare","confirm","charge");
        assertThat(subscriptionPaymentRepository.count()).isOne();
        assertThat(db.queryForObject("SELECT monthly_list_price FROM sales_order_quote", BigDecimal.class))
                .isEqualByComparingTo("99900");
    }

    @Autowired PaymentCommandTransactionService commands;

    @Test void approvalDateUsesKoreanMidnightAndMonthEnd() {
        var order = PaymentOrder.builder().providerPayload("{\"approvedAt\":\"2025-01-30T15:00:00Z\"}").build();
        var date = evidence.approvalDay(order);
        assertThat(date).isEqualTo("2025-01-31");
        var due = BillingCycle.MONTHLY.nextBillingDate(date);
        assertThat(due).isEqualTo("2025-02-28");
        assertThat(BillingCycle.MONTHLY.nextBillingDate(due)).isEqualTo("2025-03-28");
    }

    @Test void missingApprovalDoesNotInventPeriodOrRepeatCharge() {
        accept();
        recurringPaymentProvider.chargeProbe(() -> recurringPaymentProvider.chargeResult(
                BillingChargeResult.success("unknown-date","CARD","1234","{}")));
        assertThatThrownBy(this::confirm).isInstanceOf(BusinessException.class);
        assertThatThrownBy(this::confirm).isInstanceOf(BusinessException.class);
        assertThat(recurringPaymentProvider.calls()).containsExactly("prepare","confirm","charge");
        assertThat(db.queryForObject("select count(*) from sales_payment_period",Integer.class)).isZero();
        assertThat(db.queryForObject("SELECT COUNT(*) FROM billing_mail_notices", Integer.class)).isZero();
    }

    private Long dueOn(LocalDate due) {
        return dueOn(due, BillingCycle.YEARLY);
    }

    private Long dueOn(LocalDate due, BillingCycle cycle) {
        accept();
        confirm();
        alignOriginalPeriod(due, cycle);
        return billingAgreementRepository.findAll().get(0).getId();
    }

    private void alignOriginalPeriod(LocalDate due, BillingCycle cycle) {
        var start = cycle == BillingCycle.YEARLY ? due.minusYears(1) : due.minusMonths(1);
        db.update("UPDATE billing_agreements SET next_billing_at=?",due);
        db.update("UPDATE user_subscriptions SET started_at=?, expires_at=?",start,due);
        db.update("UPDATE sales_payment_period SET starts_on=?, ends_on=?",start,due);
        db.update("UPDATE sales_entitlement SET cycle_start=?, valid_from=?, valid_until=?",
                start, start, due);
    }

    @Autowired RecurringRenewalService renewals;

    private Long scheduledIncrease(BillingCycle cycle, LocalDate due, BigDecimal price, String choice) {
        var today = LocalDate.now(PilotAccess.SEOUL);
        if (cycle == BillingCycle.MONTHLY) {
            result = service.prepareBillingAgreement(userDetails(owner),
                    new BillingAgreementPrepareRequest(plan, cycle, PaymentPurpose.SUBSCRIBE), UUID.randomUUID().toString());
        }
        var agreement = dueOn(today.plusDays(1), cycle);
        var offer = pricing.schedule(createPriceAdministrator(), plan, cycle, price, today.plusDays(1));
        if (!"SILENT".equals(choice)) {
            long version = "WITHDRAW".equals(choice)
                    ? pricing.decide(owner, offer.id(), SubscriptionPriceDecision.Choice.ACCEPT, 0L).decisionVersion()
                    : 0L;
            pricing.decide(owner, offer.id(), SubscriptionPriceDecision.Choice.valueOf(choice), version);
        }
        // Shift the announcement and choices together without changing the machine clock.
        alignOriginalPeriod(due, cycle);
        // The previous purchase must itself be usable on its final paid day.
        var start = userSubscriptionRepository.findAll().get(0).getStartedAt();
        var approved = start.atTime(8,0);
        var timestamp = approved.atZone(PilotAccess.SEOUL).toOffsetDateTime().toString();
        var quote = result.purchaseQuote().quoteId();
        db.update("UPDATE sales_order_quote SET quoted_at=?, expires_at=?, next_date=? WHERE quote_id=?",
                approved.minusMinutes(2),approved.plusMinutes(10),due,quote);
        db.update("UPDATE sales_order_consent SET accepted_at=? WHERE quote_id=?",approved.minusMinutes(1),quote);
        db.update("UPDATE sales_order_period SET starts_on=?,ends_on=? WHERE quote_id=?",start,due,quote);
        db.update("UPDATE sales_payment_period SET approved_at=?,confirmed_kst=? WHERE order_id=?",
                timestamp,approved,result.orderId());
        db.update("UPDATE payment_orders SET provider_payload=?,confirmed_at=?,expires_at=? WHERE order_id=?",
                "{\"approvedAt\":\""+timestamp+"\"}",approved,approved.plusMinutes(10),result.orderId());
        db.update("UPDATE subscription_price_changes SET effective_on=? WHERE id=?",due,offer.id());
        db.update("UPDATE subscription_price_decisions SET recorded_at=? WHERE change_id=?",
                due.minusDays(1).atStartOfDay(),offer.id());
        given(billingKeyCrypto.decrypt("encrypted-key")).willReturn("billing_raw_key");
        recurringPaymentProvider.chargeProbe(() -> {});
        return agreement;
    }

    @org.junit.jupiter.params.ParameterizedTest
    @org.junit.jupiter.params.provider.CsvSource({"MONTHLY,SILENT","MONTHLY,DECLINE","MONTHLY,WITHDRAW",
            "YEARLY,SILENT","YEARLY,DECLINE","YEARLY,WITHDRAW"})
    void unapprovedIncreaseStopsBeforeCharging(BillingCycle cycle, String choice) {
        var due = LocalDate.now(PilotAccess.SEOUL);
        var agreement = scheduledIncrease(cycle, due,
                BigDecimal.valueOf(cycle == BillingCycle.YEARLY ? 1050000 : 109900), choice);
        assertThat(renewals.processDueRenewals(due).skipped()).isOne();
        assertThat(renewals.processDueRenewals(due).attempted()).isZero();
        assertThat(billingAgreementRepository.findById(agreement).orElseThrow().getStatus())
                .isEqualTo(BillingAgreementStatus.SUSPENDED);
        assertThat(Collections.frequency(recurringPaymentProvider.calls(),"charge")).isOne();
        assertThat(db.queryForObject("SELECT COUNT(*) FROM payment_orders WHERE purpose='RENEWAL'",Integer.class)).isZero();
        assertThat(subscriptionPaymentRepository.count()).isOne();
        assertThat(userSubscriptionRepository.findAll().get(0).getExpiresAt()).isEqualTo(due);
        var notice = onlyNotice("SUBSCRIPTION_STOPPED","price-stop:" + agreement + ":" + due);
        assertThat(outbox.claim(notice).orElseThrow().details()).contains("유효한 동의가 없어",due.toString());
        assertThat(outbox.claim(notice)).isEmpty();
    }

    @org.junit.jupiter.params.ParameterizedTest
    @org.junit.jupiter.params.provider.CsvSource({"MONTHLY,false", "MONTHLY,true", "YEARLY,false", "YEARLY,true"})
    void acceptedIncreaseSettlesOnceAndBindsNewPeriod(BillingCycle cycle, boolean retry) {
        boolean annual = cycle == BillingCycle.YEARLY;
        var today = LocalDate.now(PilotAccess.SEOUL);
        var due = retry ? today.minusDays(1) : today;
        var end = cycle.nextBillingDate(due);
        var price = BigDecimal.valueOf(annual ? 1050000 : 109900);
        var agreement = scheduledIncrease(cycle, due, price, "ACCEPT");
        var original = db.queryForMap("SELECT * FROM sales_payment_period WHERE order_id=?",result.orderId());
        if (retry) {
            recurringPaymentProvider.chargeResult(BillingChargeResult.failure("REJECT_CARD_PAYMENT", "synthetic"));
            assertThat(renewals.processDueRenewals(due).failed()).isOne();
            assertThat(subscriptionPaymentRepository.count()).isOne();
            assertThat(userSubscriptionRepository.findAll().get(0).getExpiresAt()).isEqualTo(due);
            assertThat(recurringPaymentProvider.lastChargeCommand().amount()).isEqualByComparingTo(price);
        }
        recurringPaymentProvider.chargeResult(success("renewal"));
        assertThat(renewals.processDueRenewals(today).succeeded()).isOne();
        var order = db.queryForObject("SELECT order_id FROM payment_orders WHERE purpose='RENEWAL'",String.class);
        assertThat(recurringPaymentProvider.lastChargeCommand().amount()).isEqualByComparingTo(price);
        commands.finalizeRenewal(agreement, order);
        assertThat(renewals.processDueRenewals(today).attempted()).isZero();
        assertThat(Collections.frequency(recurringPaymentProvider.calls(),"charge")).isEqualTo(retry ? 3 : 2);
        assertThat(subscriptionPaymentRepository.count()).isEqualTo(2);
        assertThat(db.queryForMap("SELECT * FROM sales_payment_period WHERE order_id=?",result.orderId())).isEqualTo(original);
        assertThat(db.queryForObject("SELECT amount FROM sales_payment_period WHERE order_id=?",BigDecimal.class,order))
                .isEqualByComparingTo(price);
        assertThat(db.queryForObject("SELECT monthly_list_price FROM sales_payment_period WHERE order_id=?",
                BigDecimal.class,order)).isEqualByComparingTo(annual ? "99900" : "109900");
        assertThat(billingAgreementRepository.findById(agreement).orElseThrow().getNextBillingAt()).isEqualTo(end);
        assertThat(db.queryForObject("SELECT COUNT(*) FROM sales_entitlement WHERE replaced_by IS NULL", Integer.class)).isOne();
        if (retry) assertThat(outbox.claim(onlyNotice("RENEWAL_FAILED",order))).isEmpty();
        var receipt = onlyNotice("PAYMENT_SUCCEEDED",order);
        assertThat(outbox.claim(receipt).orElseThrow().details())
                .contains(BillingNotices.money(price), today + " ~ " + end, retry ? "재결제 성공" : "정기 결제");
        assertThat(outbox.claim(receipt)).isEmpty();
        if (annual) {
            db.update("UPDATE subscriptions SET price_monthly=199900 WHERE id=?",plan);
            var quote = preview(order,LocalDateTime.now(PilotAccess.SEOUL));
            assertThat(quote.monthly()).isEqualByComparingTo("99900");
            assertThat(quote.start()).isEqualTo(due);
            assertThat(SalesRefundPolicy.calculate(quote.start(), due.plusMonths(3), quote.paid(),
                    quote.monthly(), BigDecimal.ZERO, BigDecimal.ZERO).amount()).isEqualByComparingTo("750300");
        }
        new org.springframework.transaction.support.TransactionTemplate(manager).executeWithoutResult(tx -> {
            var member = userRepository.findById(owner).orElseThrow();
            var pass = userSubscriptionRepository.findAll().get(0);
            assertThat(pass.getStartedAt()).isEqualTo(due);
            assertThat(pass.getExpiresAt()).isEqualTo(end);
            var proofs = new SalesLicenseEvidence(db);
            var grant = proofs.grant(member, pass, today);
            assertThat(grant.orderId()).isEqualTo(order);
            assertThat(grant.terms().startsOn()).isEqualTo(today);
            db.update("INSERT INTO sales_recording VALUES (2,0,?,?)",
                    "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad","KRABC2600001");
            var track = Track.builder().id(2L).title("Original").audioFile("a.wav").isActive(true).build();
            var license = License.builder().user(member).track(track).id(5L).licenseCode("test").build();
            var file = new org.springframework.core.io.ByteArrayResource("abc".getBytes());
            proofs.record(license,grant,file,false);
            proofs.record(license,grant,file,true);
            assertThat(proofs.history(license)).singleElement().satisfies(row -> assertThat(row.orderId()).isEqualTo(order));
        });
        if (annual) {
            var sameInstant = db.queryForObject("SELECT last_delivery_at FROM sales_license_period WHERE order_id=?",
                    LocalDateTime.class, order);
            assertThatThrownBy(() -> preview(order,sameInstant)).isInstanceOf(BusinessException.class);
        }
    }

    @org.junit.jupiter.params.ParameterizedTest
    @org.junit.jupiter.params.provider.EnumSource(BillingCycle.class)
    void renewalDayPreservesEarlierDeliveryUnderSameLicense(BillingCycle cycle) {
        var due = LocalDate.now(PilotAccess.SEOUL);
        scheduledIncrease(cycle,due,BigDecimal.valueOf(cycle==BillingCycle.YEARLY ? 1050000 : 109900),"ACCEPT");
        var tx = new org.springframework.transaction.support.TransactionTemplate(manager);
        var proofs = new SalesLicenseEvidence(db);
        var track = Track.builder().id(2L).title("Original").audioFile("a.wav").isActive(true).build();
        var file = new org.springframework.core.io.ByteArrayResource("abc".getBytes());
        db.update("INSERT INTO sales_recording VALUES (2,0,?,?)",
                "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad","KRABC2600001");
        var license = tx.execute(status -> {
            var member = userRepository.findById(owner).orElseThrow();
            var pass = userSubscriptionRepository.findAll().get(0);
            var grant = proofs.grant(member,pass,due);
            assertThat(grant.orderId()).isEqualTo(result.orderId());
            var original = License.builder().user(member).track(track).id(5L)
                    .licenseCode(UUID.randomUUID().toString()).build();
            proofs.record(original,grant,file,false);
            return original;
        });
        recurringPaymentProvider.chargeResult(success("renewal"));
        assertThat(renewals.processDueRenewals(due).succeeded()).isOne();
        tx.executeWithoutResult(status -> {
            var member = userRepository.findById(owner).orElseThrow();
            var pass = userSubscriptionRepository.findAll().get(0);
            var grant = proofs.grant(member,pass,due);
            assertThat(grant.orderId()).isNotEqualTo(result.orderId());
            proofs.record(license,grant,file,true);
            proofs.record(license,grant,file,true);
            var history = proofs.history(license);
            assertThat(history).hasSize(2);
            assertThat(history.get(0).orderId()).isEqualTo(grant.orderId());
            var previous = history.get(1);
            assertThat(previous.orderId()).isEqualTo(result.orderId());
            assertThat(previous.supersededAtKst().toLocalDate()).isEqualTo(due);
            assertThat(previous.validUntil()).isEqualTo(due);
            assertThat(db.queryForObject("SELECT valid_until FROM sales_entitlement WHERE order_id=?",
                    LocalDate.class,result.orderId())).isEqualTo(due.minusDays(1));
            db.update("INSERT INTO sales_entitlement_decision VALUES (1,1,?,?,FALSE)",result.orderId(),due.minusDays(1));
            assertThat(proofs.history(license).get(1).validUntil()).isEqualTo(due.minusDays(1));
        });
    }

    private List<Long> dueIds(LocalDate date) {
        return billingAgreementRepository.findSalesDueRenewalIDs(BillingAgreementStatus.ACTIVE,date,
                date.minusDays(3),0L,org.springframework.data.domain.PageRequest.of(0,10));
    }

    @Autowired UserSubscriptionService subscriptions;
    @Autowired SubscriptionScheduler scheduler;
    @Autowired PricingConsentService pricing;
    @Autowired PaymentReconciliationTransactionService reconciliation;

    private void expire(LocalDate day) {
        new org.springframework.transaction.support.TransactionTemplate(manager)
                .executeWithoutResult(tx -> scheduler.expireSalesSubscriptions(day));
    }

    @Test void missedFirstRunClosesAgreementAndAllowsFreshCheckout() {
        var today = LocalDate.now(PilotAccess.SEOUL);
        var id = dueOn(today.minusDays(1));
        assertThat(dueIds(today)).isEmpty();
        expire(today);
        assertThat(billingAgreementRepository.findById(id).orElseThrow().getStatus())
                .isEqualTo(BillingAgreementStatus.SUSPENDED);
        key = UUID.randomUUID().toString();
        assertThat(prepare().purchaseQuote()).isNotNull();
        assertThat(subscriptionPaymentRepository.count()).isOne();
    }

    @Test void unsubmittedSiblingCheckoutCannotBlockCancellation() {
        accept();
        var unused = anotherOrder();
        confirm();
        subscriptions.selfCancel(userDetails(owner));
        assertThat(billingAgreementRepository.findAll().get(0).getStatus())
                .isEqualTo(BillingAgreementStatus.CANCELLED);
        assertThatThrownBy(() -> confirm(unused)).isInstanceOf(BusinessException.class);
        assertThat(subscriptionPaymentRepository.count()).isOne();
    }

    @Test void lapsedPurchaseWithUnknownOutcomeRequiresExactLookupBeforePostingOnce() {
        var today = LocalDate.now(PilotAccess.SEOUL);
        dueOn(today.minusDays(4));
        expire(today);
        key = UUID.randomUUID().toString();
        result = prepare();
        accept();
        recurringPaymentProvider.chargeProbe(() -> recurringPaymentProvider.chargeResult(null));
        assertThatThrownBy(this::confirm).isInstanceOf(BusinessException.class);
        var order = paymentOrderRepository.findByOrderId(result.orderId()).orElseThrow();
        var now = LocalDateTime.now(PilotAccess.SEOUL);
        var claim = reconciliation.claimProviderLookup(order.getId(),now).orElseThrow();
        assertThat(claim.mutationEligible()).isTrue();
        var wrong = com.atstudio.atstudio.service.payment.provider.recurring.ProviderPaymentLookupResult.found(
                PaymentProviderType.TOSS, "different", "recovered","DONE",result.amount(),"KRW",payload());
        assertThatThrownBy(() -> reconciliation.applyExactProviderSuccess(claim,wrong,now))
                .isInstanceOf(IllegalArgumentException.class);
        assertThat(subscriptionPaymentRepository.count()).isOne();
        var exact = com.atstudio.atstudio.service.payment.provider.recurring.ProviderPaymentLookupResult.found(
                PaymentProviderType.TOSS, result.orderId(), "recovered","DONE",result.amount(),"KRW",payload());
        var target = reconciliation.applyExactProviderSuccess(claim,exact,now);
        commands.finalizeInitialCharge(owner,target.agreementID(),result.orderId());
        confirm();
        assertThat(subscriptionPaymentRepository.count()).isEqualTo(2);
        assertThat(recurringPaymentProvider.calls()).containsExactly("prepare","confirm","charge","prepare","confirm","charge");
    }

    @Test void simultaneousRenewalWorkersCannotBothClaim() throws Exception {
        var today = LocalDate.now(PilotAccess.SEOUL);
        var id = dueOn(today);
        var start = new java.util.concurrent.CyclicBarrier(2);
        var pool = java.util.concurrent.Executors.newFixedThreadPool(2);
        try {
            java.util.concurrent.Callable<Boolean> worker = () -> {
                start.await(10, java.util.concurrent.TimeUnit.SECONDS);
                try {
                    return commands.claimRenewal(id,today,LocalDateTime.now(PilotAccess.SEOUL)).action()
                            ==PaymentCommandTransactionService.RenewalAction.CALL_PROVIDER;
                } catch (BusinessException locked) {
                    assertThat(locked.getErrorCode()).isEqualTo(
                            com.atstudio.atstudio.common.exception.BUSINESS_ERROR.PAYMENT_ORDER_INVALID_STATE);
                    return false;
                }
            };
            var first = pool.submit(worker);
            var second = pool.submit(worker);
            assertThat(List.of(first.get(15,java.util.concurrent.TimeUnit.SECONDS),
                    second.get(15,java.util.concurrent.TimeUnit.SECONDS))).containsExactlyInAnyOrder(true,false);
            assertThat(db.queryForObject("SELECT COUNT(*) FROM payment_orders WHERE purpose='RENEWAL' "
                    + "AND provider_attempt=1 AND status='PROCESSING'", Integer.class)).isOne();
            assertThatThrownBy(() -> subscriptions.selfCancel(userDetails(owner))).isInstanceOf(BusinessException.class);
        } finally {
            pool.shutdownNow();
        }
    }

    @Test void outdatedPlanSelectionCannotChargeOrChangeTier() {
        accept();
        confirm();
        var target = subscriptionRepository.saveAndFlush(Subscription.builder().name("DELUXE").description("test")
                .userType(UserType.INDIVIDUAL).priceMonthly(BigDecimal.valueOf(110000))
                .priceYearly(BigDecimal.valueOf(1100000)).downloadPerDay(20).maxWhitelistChannels(2).build());
        assertThatThrownBy(() -> subscriptions.changeSubscription(userDetails(owner),
                new com.atstudio.atstudio.dto.subscription.ChangeSubscriptionRequest(
                        target.getId(),BillingCycle.MONTHLY,null,BigDecimal.ONE))).isInstanceOf(BusinessException.class);
        assertThat(recurringPaymentProvider.calls()).containsExactly("prepare","confirm","charge");
        assertThat(userSubscriptionRepository.findAll().get(0).getSubscription().getId()).isEqualTo(plan);
    }

    @org.junit.jupiter.params.ParameterizedTest
    @org.junit.jupiter.params.provider.ValueSource(booleans={false,true})
    void withdrawalDuringRetryUsesOriginalDueDateAndPreventsSubmission(boolean claimed) {
        var actor = createPriceAdministrator();
        var today = LocalDate.now(PilotAccess.SEOUL);
        var due = today.minusDays(1);
        var id = dueOn(due);
        db.update("""
                INSERT INTO subscription_price_changes(subscription_id,billing_cycle,effective_on,
                previous_amount,new_amount,announced_by) VALUES (?,'YEARLY',?,999000,1050000,?)
                """, plan, due, actor);
        var revision = db.queryForObject("SELECT id FROM subscription_price_changes",Long.class);
        db.update("""
                INSERT INTO subscription_price_decisions(change_id,owner_id,choice,recorded_at)
                VALUES (?,?,'ACCEPT',?)
                """, revision, owner, due.minusDays(1).atStartOfDay());
        var first = commands.claimRenewal(id,due,due.atStartOfDay());
        commands.recordRenewalProviderFailure(id,first.orderID(),"DECLINE","synthetic",
                PaymentCommandTransactionService.ProviderFailureDisposition.FAILED,due);
        db.update("""
                INSERT INTO subscription_price_changes(subscription_id,billing_cycle,effective_on,
                previous_amount,new_amount,announced_by) VALUES (?,'YEARLY',?,1050000,1100000,?)
                """, plan, today, actor);
        assertThat(pricing.mine(owner)).extracting(PricingConsentService.Offer::id).containsExactly(revision);
        if (claimed) commands.claimRenewal(id,today,today.atStartOfDay());
        var priorVersion = pricing.mine(owner).get(0).decisionVersion();
        assertThatThrownBy(() -> pricing.decide(owner, revision, SubscriptionPriceDecision.Choice.ACCEPT, priorVersion))
                .isInstanceOf(BusinessException.class);
        assertThat(pricing.decide(owner, revision, SubscriptionPriceDecision.Choice.WITHDRAW, priorVersion).decision())
                .isEqualTo(SubscriptionPriceDecision.Choice.WITHDRAW);
        if (claimed) {
            assertThatThrownBy(() -> commands.authorizeRenewalProviderCall(id,first.orderID()))
                    .isInstanceOf(BusinessException.class);
            assertThat(paymentOrderRepository.findByOrderId(first.orderID()).orElseThrow().getStatus())
                    .isEqualTo(PaymentOrderStatus.CANCELLED);
        } else {
            assertThat(commands.claimRenewal(id,today,today.atStartOfDay()).action())
                    .isEqualTo(PaymentCommandTransactionService.RenewalAction.SKIPPED);
            assertThat(paymentOrderRepository.findByOrderId(first.orderID()).orElseThrow().getProviderAttempt()).isOne();
        }
        assertThat(billingAgreementRepository.findById(id).orElseThrow().getStatus())
                .isEqualTo(BillingAgreementStatus.SUSPENDED);
    }

    @org.junit.jupiter.params.ParameterizedTest
    @org.junit.jupiter.params.provider.ValueSource(strings={"SUSPENDED","MOVED"})
    void decisionRechecksAgreementAfterReadingOffer(String reason) {
        var due = LocalDate.now(PilotAccess.SEOUL).plusDays(2);
        dueOn(due);
        var change = pricing.schedule(createPriceAdministrator(), plan, BillingCycle.YEARLY,
                BigDecimal.valueOf(1050000), due);
        assertThat(pricing.mine(owner)).hasSize(1);
        if ("MOVED".equals(reason)) db.update("UPDATE billing_agreements SET next_billing_at=?", due.plusDays(1));
        else db.update("UPDATE billing_agreements SET status='SUSPENDED'");
        assertThat(pricing.mine(owner)).isEmpty();
        assertThatThrownBy(() -> pricing.decide(owner, change.id(), SubscriptionPriceDecision.Choice.ACCEPT, 0L))
                .isInstanceOf(BusinessException.class);
        assertThat(db.queryForObject("SELECT COUNT(*) FROM subscription_price_decisions",Integer.class)).isZero();
    }

    @org.junit.jupiter.params.ParameterizedTest
    @org.junit.jupiter.params.provider.ValueSource(strings={"VALID","SUSPENDED","MOVED","FUTURE","INACTIVE",
            "ACCEPT","DECLINE","WITHDRAW"})
    void queuedPriceRequestChecksCurrentOfferAtDispatch(String state) {
        var due = LocalDate.now(PilotAccess.SEOUL).plusDays(2);
        dueOn(due);
        var change = pricing.schedule(createPriceAdministrator(), plan, BillingCycle.YEARLY,
                BigDecimal.valueOf(1050000), due);
        var notice = onlyNotice("PRICE_CONSENT_REQUESTED", "price-change-" + change.id());
        switch (state) {
            case "SUSPENDED" -> db.update("UPDATE billing_agreements SET status='SUSPENDED'");
            case "MOVED" -> db.update("UPDATE billing_agreements SET next_billing_at=?", due.plusDays(1));
            case "FUTURE" -> db.update("UPDATE user_subscriptions SET started_at=?", due.minusDays(1));
            case "INACTIVE" -> db.update("UPDATE subscriptions SET is_active=FALSE WHERE id=?", plan);
            case "ACCEPT", "DECLINE" -> pricing.decide(owner, change.id(), SubscriptionPriceDecision.Choice.valueOf(state), 0L);
            case "WITHDRAW" -> {
                var accepted = pricing.decide(owner,change.id(),SubscriptionPriceDecision.Choice.ACCEPT,0L);
                pricing.decide(owner,change.id(),SubscriptionPriceDecision.Choice.WITHDRAW,accepted.decisionVersion());
            }
            case "VALID" -> { }
            default -> throw new AssertionError(state);
        }
        var delivery = outbox.claim(notice);
        if ("VALID".equals(state)) {
            assertThat(delivery.orElseThrow().kind().name()).isEqualTo("PRICE_CONSENT_REQUESTED");
        } else {
            assertThat(delivery).isEmpty();
            assertThat(db.queryForObject("SELECT status FROM billing_mail_notices WHERE id=?",String.class,notice))
                    .isEqualTo("SUPPRESSED");
        }
        assertThat(outbox.claim(notice)).isEmpty();
    }

    @Test void changedPriceVersionBeforeSubmissionBlocksEvenTheSameAmount() {
        var due = LocalDate.now(PilotAccess.SEOUL);
        var id = dueOn(due);
        var claim = commands.claimRenewal(id,due,due.atStartOfDay());
        db.update("UPDATE sales_order_terms SET price_version='candidate-123-0' WHERE order_id=?", claim.orderID());
        assertThatThrownBy(() -> commands.authorizeRenewalProviderCall(id,claim.orderID()))
                .isInstanceOf(BusinessException.class);
        assertThat(paymentOrderRepository.findByOrderId(claim.orderID()).orElseThrow().getStatus())
                .isEqualTo(PaymentOrderStatus.CANCELLED);
        assertThat(billingAgreementRepository.findById(id).orElseThrow().getStatus())
                .isEqualTo(BillingAgreementStatus.SUSPENDED);
        assertThat(recurringPaymentProvider.calls()).containsExactly("prepare","confirm","charge");
    }

    @Test void delayedSubmissionAfterRetryDeadlineCannotRemainProcessing() {
        var due = LocalDate.now(PilotAccess.SEOUL).minusDays(4);
        var id = dueOn(due);
        var first = commands.claimRenewal(id,due,due.atStartOfDay());
        assertThatThrownBy(() -> commands.authorizeRenewalProviderCall(id,first.orderID()))
                .isInstanceOf(BusinessException.class);
        assertThat(paymentOrderRepository.findByOrderId(first.orderID()).orElseThrow().getStatus())
                .isEqualTo(PaymentOrderStatus.CANCELLED);
        assertThat(billingAgreementRepository.findById(id).orElseThrow().getStatus())
                .isEqualTo(BillingAgreementStatus.SUSPENDED);
    }

    @org.junit.jupiter.params.ParameterizedTest
    @org.junit.jupiter.params.provider.ValueSource(strings={"SILENT","DECLINE","WITHDRAW","ACCEPT"})
    void announcedAnnualPriceOnlyCreatesRenewalForTheConsentingOwner(String decision) {
        var due = LocalDate.now(PilotAccess.SEOUL).plusDays(2);
        var id = dueOn(due);
        var offer = pricing.schedule(createPriceAdministrator(), plan, BillingCycle.YEARLY,
                BigDecimal.valueOf(1050000), due);
        assertThat(pricing.mine(owner)).singleElement().satisfies(current -> {
            assertThat(current.id()).isEqualTo(offer.id());
            assertThat(current.newAmount()).isEqualByComparingTo(offer.newAmount());
            assertThat(current.previousAmount()).isEqualByComparingTo("999000");
            assertThat(current.canAccept()).isTrue();
            assertThat(current.effectiveOn()).isEqualTo(due);
            assertThat(current.decision()).isNull();
        });
        if ("WITHDRAW".equals(decision)) {
            pricing.decide(owner, offer.id(), SubscriptionPriceDecision.Choice.ACCEPT, 0L);
        }
        if (!"SILENT".equals(decision)) {
            var choice = SubscriptionPriceDecision.Choice.valueOf(decision);
            var version = pricing.mine(owner).get(0).decisionVersion();
            var saved = pricing.decide(owner, offer.id(), choice, version);
            assertThat(pricing.decide(owner, offer.id(), choice, saved.decisionVersion())).isEqualTo(saved);
            assertThat(pricing.mine(owner).get(0).decision()).isEqualTo(choice);
        }
        var claim = commands.claimRenewal(id, due, due.atStartOfDay());
        if ("ACCEPT".equals(decision)) {
            assertThat(paymentOrderRepository.findByOrderId(claim.orderID()).orElseThrow().getAmount())
                    .isEqualByComparingTo("1050000");
        } else {
            assertThat(db.queryForObject("SELECT COUNT(*) FROM payment_orders WHERE purpose='RENEWAL'", Integer.class))
                    .isZero();
            assertThat(billingAgreementRepository.findById(id).orElseThrow().getStatus())
                    .isEqualTo(BillingAgreementStatus.SUSPENDED);
        }
        assertThat(userSubscriptionRepository.findAll().get(0).getExpiresAt()).isEqualTo(due);
        assertThat(recurringPaymentProvider.calls()).containsExactly("prepare","confirm","charge");
    }

    @Test void approvalOfEarlierRevisionCannotAuthorizeTheNextPrice() {
        var due = LocalDate.now(PilotAccess.SEOUL).plusDays(2);
        var id = dueOn(due);
        var actor = createPriceAdministrator();
        var change = pricing.schedule(actor, plan, BillingCycle.YEARLY, BigDecimal.valueOf(1050000), due.minusDays(1));
        pricing.decide(owner, change.id(), SubscriptionPriceDecision.Choice.ACCEPT, 0L);
        db.update("""
                INSERT INTO subscription_price_changes(subscription_id,billing_cycle,effective_on,
                previous_amount,new_amount,announced_by) VALUES (?,'YEARLY',?,1050000,1100000,?)
                """, plan, due, actor);
        assertThat(commands.claimRenewal(id,due,due.atStartOfDay()).action())
                .isEqualTo(PaymentCommandTransactionService.RenewalAction.SKIPPED);
        assertThat(db.queryForObject("SELECT COUNT(*) FROM payment_orders WHERE purpose='RENEWAL'", Integer.class)).isZero();
        assertThat(recurringPaymentProvider.calls()).containsExactly("prepare","confirm","charge");
    }

    @Test void staleApprovalCannotOverrideAWithdrawal() {
        var due = LocalDate.now(PilotAccess.SEOUL).plusDays(2);
        var id = dueOn(due);
        var change = pricing.schedule(createPriceAdministrator(), plan, BillingCycle.YEARLY,
                BigDecimal.valueOf(1050000), due);
        var original = pricing.mine(owner).get(0);
        assertThat(original.decisionVersion()).isZero();
        assertThatThrownBy(() -> pricing.decide(owner, change.id(), SubscriptionPriceDecision.Choice.ACCEPT))
                .isInstanceOf(BusinessException.class);
        var accepted = pricing.decide(owner, change.id(), SubscriptionPriceDecision.Choice.ACCEPT, 0L);
        var withdrawn = pricing.decide(owner, change.id(), SubscriptionPriceDecision.Choice.WITHDRAW,
                accepted.decisionVersion());
        assertThat(withdrawn.decisionVersion()).isGreaterThan(accepted.decisionVersion());
        assertThatThrownBy(() -> pricing.decide(owner, change.id(), SubscriptionPriceDecision.Choice.ACCEPT,
                original.decisionVersion())).isInstanceOf(BusinessException.class);
        assertThat(pricing.mine(owner)).containsExactly(withdrawn);
        assertThat(db.queryForObject("SELECT COUNT(*) FROM subscription_price_decisions",Integer.class)).isEqualTo(2);
        assertThat(db.queryForObject("SELECT COUNT(*) FROM billing_mail_notices WHERE event_key LIKE 'price-decision-%'",
                Integer.class)).isEqualTo(2);
        assertThat(commands.claimRenewal(id,due,due.atStartOfDay()).action())
                .isEqualTo(PaymentCommandTransactionService.RenewalAction.SKIPPED);
        assertThat(recurringPaymentProvider.calls()).containsExactly("prepare","confirm","charge");
    }

    @Test void onlyOneOfTwoParallelChoicesCanReplaceTheSameDecision() throws Exception {
        var due = LocalDate.now(PilotAccess.SEOUL).plusDays(2);
        dueOn(due);
        var change = pricing.schedule(createPriceAdministrator(), plan, BillingCycle.YEARLY,
                BigDecimal.valueOf(1050000), due);
        var gate = new java.util.concurrent.CyclicBarrier(2);
        var pool = java.util.concurrent.Executors.newFixedThreadPool(2);
        try {
            var futures = List.of(SubscriptionPriceDecision.Choice.ACCEPT, SubscriptionPriceDecision.Choice.DECLINE)
                    .stream().map(choice -> pool.submit(() -> {
                        gate.await(10, java.util.concurrent.TimeUnit.SECONDS);
                        try {
                            pricing.decide(owner,change.id(),choice,0L);
                            return true;
                        } catch (BusinessException expectedConflict) {
                            return false;
                        }
                    })).toList();
            var results = new ArrayList<Boolean>();
            for (var request : futures) results.add(request.get(10, java.util.concurrent.TimeUnit.SECONDS));
            assertThat(results).containsExactlyInAnyOrder(true,false);
        } finally {
            pool.shutdownNow();
        }
        assertThat(db.queryForObject("SELECT COUNT(*) FROM subscription_price_decisions",Integer.class)).isOne();
        assertThat(pricing.mine(owner).get(0).decisionVersion()).isPositive();
    }

    @Test void renewalUsesClaimedTermsAfterLaterCatalogEdits() {
        var today = LocalDate.now(PilotAccess.SEOUL);
        var id = dueOn(today);
        var first = commands.claimRenewal(id,today,today.atStartOfDay());
        commands.authorizeRenewalProviderCall(id,first.orderID());
        db.update("UPDATE subscriptions SET price_monthly=199900, download_per_day=20 WHERE id=?",plan);
        commands.recordProviderSuccess(id,first.orderID(),"renewed",payload(),"CARD","1234");
        commands.finalizeRenewal(id,first.orderID());
        assertThat(db.queryForObject("SELECT monthly_list_price FROM sales_payment_period WHERE purpose='RENEWAL'",
                BigDecimal.class)).isEqualByComparingTo("99900");
        assertThat(db.queryForObject("SELECT download_per_day FROM sales_payment_period WHERE purpose='RENEWAL'",
                Integer.class)).isEqualTo(10);
        var receipt = LocalDateTime.now(PilotAccess.SEOUL);
        assertThat(preview(first.orderID(), receipt).monthly()).isEqualByComparingTo("99900");
        db.update("UPDATE sales_order_terms SET monthly_list_price=83250 WHERE order_id=?",first.orderID());
        assertThatThrownBy(() -> preview(first.orderID(), receipt)).isInstanceOf(BusinessException.class);
    }

    private SalesRefundPolicy.Quote preview(String order, LocalDateTime receipt) {
        var id = db.queryForObject("""
                SELECT s.id FROM subscription_payments s JOIN payment_orders o ON s.payment_order_id=o.id
                WHERE o.order_id=?
                """,Long.class,order);
        var policy = new SalesRefundPolicy(db,subscriptionPaymentRepository);
        var review = new AdminPaymentRefundCreateRequest.Review("R1","E1",receipt,BigDecimal.ZERO,true);
        return new org.springframework.transaction.support.TransactionTemplate(manager)
                .execute(status -> policy.preview(id,review));
    }

    @Test void standardAnnualRefundUsesTheAcceptedPriceAndSeoulApprovalDate() {
        db.update("UPDATE subscriptions SET name='STANDARD',price_monthly=9900,price_yearly=99000 WHERE id=?",plan);
        result = anotherOrder();
        var order = result.orderId();
        assertThat(result.amount()).isEqualByComparingTo("99000");
        assertThat(result.purchaseQuote().monthlyListPrice()).isEqualByComparingTo("9900");
        var start = LocalDate.of(2024,1,31);
        recurringPaymentProvider.chargeProbe(() -> {
            // Reconstruct the checkout at midnight KST. The provider supplies a UTC timestamp.
            db.update("UPDATE sales_order_quote SET quoted_at=?,expires_at=?,next_date=? WHERE order_id=?",
                    start.minusDays(1).atTime(23,57),start.atTime(0,7),start.plusYears(1),order);
            db.update("UPDATE sales_order_consent SET accepted_at=? WHERE quote_id=?",
                    start.minusDays(1).atTime(23,58),result.purchaseQuote().quoteId());
            recurringPaymentProvider.chargeResult(BillingChargeResult.success("initial","CARD","1234",
                    "{\"approvedAt\":\"2024-01-30T15:00:00Z\"}"));
        });
        confirm();
        confirm();
        assertThat(subscriptionPaymentRepository.count()).isOne();
        assertThat(recurringPaymentProvider.calls()).containsExactly("prepare","prepare","confirm","charge");
        var pass = userSubscriptionRepository.findAll().get(0);
        assertThat(pass.getStartedAt()).isEqualTo(start);
        assertThat(pass.getExpiresAt()).isEqualTo(start.plusYears(1));
        db.update("UPDATE subscriptions SET price_monthly=12900 WHERE id=?",plan);
        var anniversary = start.plusMonths(3).atStartOfDay();
        assertThatThrownBy(() -> preview(order, start.atStartOfDay().minusSeconds(1)))
                .isInstanceOf(BusinessException.class);
        assertThat(preview(order,anniversary.minusSeconds(1)).amount()).isEqualByComparingTo("79200");
        assertThat(preview(order,anniversary).amount()).isEqualByComparingTo("69300");
        var receipt = anniversary.plusDays(17);
        var quote = preview(order,receipt);
        assertThat(quote.months()).isEqualTo(3);
        assertThat(quote.monthly()).isEqualByComparingTo("9900");
        assertThat(quote.amount()).isEqualByComparingTo("69300");
        db.update("UPDATE sales_order_period SET starts_on=? WHERE quote_id=?",start.plusDays(1),
                result.purchaseQuote().quoteId());
        assertThatThrownBy(() -> preview(order,receipt)).isInstanceOf(BusinessException.class);
        db.update("UPDATE sales_order_period SET starts_on=? WHERE quote_id=?",start,result.purchaseQuote().quoteId());
        db.update("UPDATE sales_entitlement SET valid_until=? WHERE order_id=?",start.plusMonths(1),order);
        assertThatThrownBy(() -> preview(order,receipt)).isInstanceOf(BusinessException.class);
        db.update("UPDATE sales_entitlement SET valid_until=? WHERE order_id=?",start.plusYears(1),order);
        assertThat(preview(order,receipt).amount()).isEqualByComparingTo("69300");
        db.update("UPDATE sales_payment_period SET monthly_list_price=8250 WHERE order_id=?",order);
        assertThatThrownBy(() -> preview(order,receipt)).isInstanceOf(BusinessException.class);
    }

    @Test void cancelAfterDeclineStopsRetryAndPreservesOriginalEnd() {
        var today = LocalDate.now(PilotAccess.SEOUL);
        var due = today.minusDays(1);
        var id = dueOn(due);
        var first = commands.claimRenewal(id,due,due.atStartOfDay());
        commands.recordRenewalProviderFailure(id,first.orderID(),"DECLINE","synthetic",
                PaymentCommandTransactionService.ProviderFailureDisposition.FAILED,due);
        expire(today);
        assertThat(dueIds(today)).containsExactly(id);
        subscriptions.selfCancel(userDetails(owner));
        assertThat(dueIds(today)).isEmpty();
        expire(today);
        var period = userSubscriptionRepository.findAll().get(0);
        assertThat(period.getStatus()).isEqualTo(SubscriptionStatus.EXPIRED);
        assertThat(period.getExpiresAt()).isEqualTo(due);
    }

    @Test void unknownPaymentSurvivesExpiryWithoutNewAttempt() {
        var due = LocalDate.now(PilotAccess.SEOUL).minusDays(4);
        var id = dueOn(due);
        var first = commands.claimRenewal(id,due,due.atStartOfDay());
        commands.recordRenewalProviderFailure(id,first.orderID(),"TIMEOUT","synthetic",
                PaymentCommandTransactionService.ProviderFailureDisposition.PENDING_PROVIDER_CONFIRMATION,due);
        expire(due.plusDays(4));
        assertThat(dueIds(due.plusDays(1))).isEmpty();
        assertThat(userSubscriptionRepository.findAll().get(0).getStatus()).isEqualTo(SubscriptionStatus.ACTIVE);
        assertThat(paymentOrderRepository.findByOrderId(first.orderID()).orElseThrow().getProviderAttempt()).isOne();
        var approved = due.atTime(8,0).atZone(PilotAccess.SEOUL).toOffsetDateTime();
        commands.recordProviderSuccessFromReconciliation(id, first.orderID(), "recovered-renewal",
                "{\"approvedAt\":\""+approved+"\"}", LocalDateTime.now(PilotAccess.SEOUL));
        commands.finalizeRenewal(id,first.orderID());
        commands.finalizeRenewal(id,first.orderID());
        assertThat(subscriptionPaymentRepository.count()).isEqualTo(2);
        assertThat(userSubscriptionRepository.findAll().get(0).getStartedAt()).isEqualTo(due);
    }

    @Test void overnightRecoveryUsesPriorApprovalDateAndOriginalPrice() {
        accept();
        var yesterday = LocalDate.now(PilotAccess.SEOUL).minusDays(1);
        var approved = yesterday.atTime(23,59,58).atZone(PilotAccess.SEOUL).toOffsetDateTime();
        recurringPaymentProvider.chargeProbe(() -> {
            // Simulate a persisted checkout just before midnight, recovered on the next day.
            db.update("UPDATE sales_order_quote SET quoted_at=?,expires_at=?,next_date=?",
                    yesterday.atTime(23,57),yesterday.plusDays(1).atTime(0,7),yesterday.plusYears(1));
            db.update("UPDATE sales_order_consent SET accepted_at=?",yesterday.atTime(23,58));
            recurringPaymentProvider.chargeResult(BillingChargeResult.success("late","CARD","1234",
                    "{\"approvedAt\":\""+approved+"\"}"));
        });
        confirm();
        confirm();
        assertThat(recurringPaymentProvider.calls()).containsExactly("prepare","confirm","charge");
        assertThat(userSubscriptionRepository.findAll().get(0).getStartedAt()).isEqualTo(yesterday);
        assertThat(db.queryForObject("select ends_on from sales_payment_period",LocalDate.class))
                .isEqualTo(yesterday.plusYears(1));
    }

    @Test void salesCorrectionRestoresOnlyTheCurrentPaidPeriod() {
        accept();
        confirm();
        var admin = CustomUserDetails.from(userRepository.saveAndFlush(User.builder().nickname("operator")
                .email("operator@example.invalid").password("synthetic").role(UserRole.ADMIN).build()));
        var current = userSubscriptionRepository.findByUser_Id(owner).orElseThrow();
        var end = current.getExpiresAt();
        var wrong = subscriptionRepository.saveAndFlush(Subscription.builder().name("DELUXE")
                .userType(UserType.INDIVIDUAL).priceMonthly(BigDecimal.valueOf(110000))
                .priceYearly(BigDecimal.valueOf(1100000)).downloadPerDay(20).maxWhitelistChannels(2).build());
        var before = db.queryForList("SELECT * FROM sales_payment_period");
        var grants = db.queryForList("SELECT * FROM sales_entitlement");
        db.update("""
                UPDATE user_subscriptions SET subscription_id=?,billing_cycle='MONTHLY',expires_at=?,
                pending_subscription_id=?,pending_billing_cycle='MONTHLY' WHERE id=?
                """, wrong.getId(), end.minusDays(1), plan, current.getId());
        var request = new AdminSubscriptionCorrectionRequest(current.getId(), plan, BillingCycle.YEARLY,
                SubscriptionStatus.ACTIVE, end, false, false, "restore paid terms");
        for (var invalid : List.of(
                new AdminSubscriptionCorrectionRequest(current.getId(), plan, BillingCycle.YEARLY,
                        SubscriptionStatus.ACTIVE, end.plusDays(1), false, false, "extend"),
                new AdminSubscriptionCorrectionRequest(current.getId(), plan, BillingCycle.YEARLY,
                        SubscriptionStatus.CANCELLED, end, false, false, "change status"),
                new AdminSubscriptionCorrectionRequest(current.getId(), plan, BillingCycle.YEARLY,
                        SubscriptionStatus.ACTIVE, end, false, true, "stop renewal"),
                new AdminSubscriptionCorrectionRequest(current.getId(), plan, BillingCycle.YEARLY,
                        SubscriptionStatus.ACTIVE, end, true, false, "clear schedule"),
                new AdminSubscriptionCorrectionRequest(current.getId(), plan, BillingCycle.MONTHLY,
                        SubscriptionStatus.ACTIVE, end, false, false, "wrong cycle"),
                new AdminSubscriptionCorrectionRequest(current.getId(), wrong.getId(), BillingCycle.YEARLY,
                        SubscriptionStatus.ACTIVE, end, false, false, "wrong tier"))) {
            assertThat(corrections.previewCorrection(admin, invalid).getData().executable()).isFalse();
            assertThatThrownBy(() -> corrections.requestCorrection(admin, invalid)).isInstanceOf(BusinessException.class);
        }
        assertThat(corrections.previewCorrection(admin, request).getData().executable()).isTrue();
        long id = corrections.requestCorrection(admin, request).getData().id();
        db.update("""
                INSERT INTO sales_entitlement (order_id,user_subscription_id,cycle_start,valid_from,valid_until)
                SELECT 'ambiguous',user_subscription_id,cycle_start,valid_from,valid_until FROM sales_entitlement
                """);
        var approve = new AdminSubscriptionCorrectionApproveRequest("reviewed");
        assertThatThrownBy(() -> corrections.approveCorrection(id, admin, approve)).isInstanceOf(BusinessException.class);
        assertThat(corrections.getCorrection(admin, id).getData().status()).isEqualTo(AdminSubscriptionCorrectionStatus.REQUESTED);
        db.update("DELETE FROM sales_entitlement WHERE order_id='ambiguous'");
        assertThat(corrections.approveCorrection(id, admin, approve).getData().status())
                .isEqualTo(AdminSubscriptionCorrectionStatus.APPROVED);
        var execute = new AdminSubscriptionCorrectionExecuteRequest("verified");
        db.update("UPDATE subscription_payments SET payment_status='REFUND'");
        assertThatThrownBy(() -> corrections.executeCorrection(id, admin, execute)).isInstanceOf(BusinessException.class);
        assertThat(corrections.getCorrection(admin, id).getData().status()).isEqualTo(AdminSubscriptionCorrectionStatus.APPROVED);
        assertThat(userSubscriptionRepository.findByUser_Id(owner).orElseThrow().getSubscription().getId()).isEqualTo(wrong.getId());
        db.update("UPDATE subscription_payments SET payment_status='DONE'");
        for (int i=0;i<2;i++) {
            assertThat(corrections.executeCorrection(id, admin, execute).getData().status())
                    .isEqualTo(AdminSubscriptionCorrectionStatus.SUCCEEDED);
        }
        new org.springframework.transaction.support.TransactionTemplate(manager).executeWithoutResult(tx -> {
            var restored = userSubscriptionRepository.findByUser_Id(owner).orElseThrow();
            assertThat(restored.getSubscription().getId()).isEqualTo(plan);
            assertThat(restored.getBillingCycle()).isEqualTo(BillingCycle.YEARLY);
            assertThat(restored.getExpiresAt()).isEqualTo(end);
            assertThat(restored.getStartedAt()).isEqualTo(current.getStartedAt());
            assertThat(restored.getStatus()).isEqualTo(SubscriptionStatus.ACTIVE);
            assertThat(restored.renewalSubscription().getId()).isEqualTo(plan);
            assertThat(restored.renewalBillingCycle()).isEqualTo(BillingCycle.MONTHLY);
            evidence.checkChange(restored);
            var grant = licenseEvidence.grant(restored.getUser(), restored, LocalDate.now(PilotAccess.SEOUL));
            assertThat(grant.orderId()).isEqualTo(result.orderId());
            assertThat(grant.terms().endsOn()).isEqualTo(end);
            var agreement = billingAgreementRepository.findAll().get(0);
            assertThat(agreement.getNextBillingAt()).isEqualTo(end);
            assertThat(agreement.getStatus()).isEqualTo(BillingAgreementStatus.ACTIVE);
        });
        assertThat(db.queryForList("SELECT * FROM sales_payment_period")).isEqualTo(before);
        assertThat(db.queryForList("SELECT * FROM sales_entitlement")).isEqualTo(grants);
        assertThat(db.queryForObject("SELECT COUNT(*) FROM admin_operation_audit_logs WHERE outcome='SUCCEEDED'", Integer.class)).isOne();
        assertThat(db.queryForObject("SELECT COUNT(*) FROM billing_mail_notices WHERE event_key LIKE '%admin-correction-%'", Integer.class)).isOne();
        assertThat(recurringPaymentProvider.calls()).containsExactly("prepare","confirm","charge");
        assertThat(paymentOrderRepository.count()).isOne();
        assertThat(subscriptionPaymentRepository.count()).isOne();
    }

    @Test void paidUpgradeKeepsPeriodAndChangesCycleOnlyAtRenewal() {
        accept();
        confirm();
        var target = subscriptionRepository.saveAndFlush(Subscription.builder().name("DELUXE").description("test")
                .userType(UserType.INDIVIDUAL).priceMonthly(BigDecimal.valueOf(110000))
                .priceYearly(BigDecimal.valueOf(1100000)).downloadPerDay(20).maxWhitelistChannels(2).build());
        recurringPaymentProvider.chargeProbe(() -> {
            db.update("UPDATE subscriptions SET price_monthly=115000 WHERE id=?",target.getId());
            recurringPaymentProvider.chargeResult(success("upgrade"));
        });
        subscriptions.changeSubscription(userDetails(owner),
                new com.atstudio.atstudio.dto.subscription.ChangeSubscriptionRequest(target.getId(),BillingCycle.MONTHLY));
        var current = userSubscriptionRepository.findAll().get(0);
        assertThat(current.getBillingCycle()).isEqualTo(BillingCycle.YEARLY);
        assertThat(current.getPendingBillingCycle()).isEqualTo(BillingCycle.MONTHLY);
        assertThat(current.getExpiresAt()).isEqualTo(result.expectedNextBillingDate());
        assertThat(db.queryForObject("select monthly_list_price from sales_payment_period where purpose='UPGRADE'",
                BigDecimal.class)).isEqualByComparingTo("110000");
        assertThat(subscriptionPaymentRepository.count()).isEqualTo(2);
    }

    @Test void zeroUpgradeOnlyAfterSelectionAndWithoutCharge() {
        dueOn(LocalDate.now(PilotAccess.SEOUL));
        var target = subscriptionRepository.saveAndFlush(Subscription.builder().name("DELUXE").description("test")
                .userType(UserType.INDIVIDUAL).priceMonthly(BigDecimal.valueOf(110000))
                .priceYearly(BigDecimal.valueOf(1100000)).downloadPerDay(20).maxWhitelistChannels(2).build());
        subscriptions.changeSubscription(userDetails(owner),
                new com.atstudio.atstudio.dto.subscription.ChangeSubscriptionRequest(target.getId(),BillingCycle.MONTHLY));
        assertThat(recurringPaymentProvider.calls()).containsExactly("prepare","confirm","charge");
        assertThat(db.queryForObject("select count(*) from sales_payment_period where purpose='UPGRADE' "
                + "and amount=0 and approved_at is null", Integer.class)).isOne();
        assertThat(subscriptionPaymentRepository.count()).isOne();
        var upgrade = paymentOrderRepository.findAll().stream()
                .filter(o -> o.getPurpose()==PaymentPurpose.UPGRADE).findFirst().orElseThrow();
        var from = LocalDateTime.now().minusDays(1);
        assertThat(reconciliation.reconcileDoneOrderBatch(0L,10).issues()).isEmpty();
        assertThat(reconciliation.loadCompletedProviderLookup(upgrade.getId(),from)).isEmpty();
        db.update("DELETE FROM sales_order_terms WHERE order_id=?",upgrade.getOrderId());
        assertThat(reconciliation.reconcileDoneOrderBatch(0L,10).issues()).hasSize(1);
        assertThat(reconciliation.loadCompletedProviderLookup(upgrade.getId(),from)).isPresent();
    }

    @Test void retryReconciliationRequiresActualFailedOrderAndDateWindow() {
        var due = LocalDate.now(PilotAccess.SEOUL).minusDays(1);
        var id = dueOn(due);
        var claim = commands.claimRenewal(id,due,due.atStartOfDay());
        commands.recordRenewalProviderFailure(id,claim.orderID(),"DECLINE","synthetic",
                PaymentCommandTransactionService.ProviderFailureDisposition.FAILED,due);
        assertThat(reconciliation.reconcileActiveAgreementBatch(0L,10,due.plusDays(1)).issues()).isEmpty();
        assertThat(reconciliation.reconcileActiveAgreementBatch(0L,10,due.plusDays(3)).issues()).isEmpty();
        assertThat(reconciliation.reconcileActiveAgreementBatch(0L,10,due.plusDays(4)).issues()).hasSize(1);
        db.update("UPDATE payment_orders SET provider_attempt=3 WHERE order_id=?",claim.orderID());
        assertThat(reconciliation.reconcileActiveAgreementBatch(0L,10,due.plusDays(1)).issues()).hasSize(1);
    }

    @Test void retriesDoNotExtendAccessAndThirdDeclineStops() {
        var due = LocalDate.now(PilotAccess.SEOUL).minusDays(2);
        var id = dueOn(due);
        // Prior upgrade declines on the agreement must not consume this period's renewal attempts.
        db.update("UPDATE billing_agreements SET failure_count=2 WHERE id=?",id);
        for (int i=0;i<3;i++) {
            var day = due.plusDays(i);
            assertThat(dueIds(day)).containsExactly(id);
            var claim = commands.claimRenewal(id,day,day.atStartOfDay());
            commands.recordRenewalProviderFailure(id,claim.orderID(),"DECLINE","synthetic",
                    PaymentCommandTransactionService.ProviderFailureDisposition.FAILED,day);
            assertThat(userSubscriptionRepository.findAll().get(0).getExpiresAt()).isEqualTo(due);
        }
        assertThat(dueIds(due.plusDays(3))).isEmpty();
        assertThat(billingAgreementRepository.findById(id).orElseThrow().getStatus())
                .isEqualTo(BillingAgreementStatus.SUSPENDED);
        var order = db.queryForObject("SELECT order_id FROM payment_orders WHERE purpose='RENEWAL'", String.class);
        assertThat(outbox.claim(onlyNotice("RENEWAL_FAILED", order))).isEmpty();
        assertThat(outbox.claim(onlyNotice("SUBSCRIPTION_STOPPED", order)).orElseThrow().details())
                .contains("유료 이용 종료일 " + due, "더 이상 재시도하지 않습니다").doesNotContain("다음 결제 시도");
    }

    @Test void recoveryOnLastRetryDayKeepsAnchorAndOnlyOneNewGrant() {
        var today = LocalDate.now(PilotAccess.SEOUL);
        var due = today.minusDays(3);
        var id = dueOn(due);
        var first = commands.claimRenewal(id,due,due.atStartOfDay());
        commands.recordRenewalProviderFailure(id,first.orderID(),"DECLINE","synthetic",
                PaymentCommandTransactionService.ProviderFailureDisposition.FAILED,due);
        assertThat(dueIds(today.plusDays(1))).isEmpty();
        var retry = commands.claimRenewal(id,today,today.atStartOfDay());
        assertThat(retry.orderID()).isEqualTo(first.orderID());
        commands.authorizeRenewalProviderCall(id,retry.orderID());
        commands.recordProviderSuccess(id,retry.orderID(),"second",payload(),"CARD","1234");
        commands.finalizeRenewal(id,retry.orderID());
        commands.finalizeRenewal(id,retry.orderID());
        assertThat(outbox.claim(onlyNotice("RENEWAL_FAILED", first.orderID()))).isEmpty();
        assertThat(outbox.claim(onlyNotice("PAYMENT_SUCCEEDED", retry.orderID())).orElseThrow().details())
                .contains("재결제 성공", today + " ~ " + due.plusYears(1), "소급되지 않습니다");
        assertThat(db.queryForObject("select starts_on from sales_payment_period where purpose='RENEWAL'",
                LocalDate.class)).isEqualTo(due);
        assertThat(db.queryForObject("select count(*) from sales_entitlement where replaced_by is null",
                Integer.class)).isOne();
    }

    // Exercise the transaction listener and the actual dispatch claim, never a transport.
    private long onlyNotice(String kind, String order) {
        return db.queryForObject("""
                SELECT id FROM billing_mail_notices WHERE user_id=? AND kind=? AND event_key=?
                """, Long.class, owner, kind, order);
    }

    // Real JSON binding, controllers, payment transactions and evidence. The synthetic principal
    // and deterministic provider do not exercise the HTTP release gate or contact any service.
    @Test void checkoutJsonRoundTripBindsOneOrderToMemberAndNotice() throws Exception {
        var fixture = new PaymentProperties();
        fixture.getToss().setClientKey("test_ck_fixture");
        fixture.getToss().setSecretKey("unused-synthetic-marker");
        fixture.getBilling().setAuthSuccessUrl("http://localhost:5173/subscriptions/checkout/success");
        fixture.getBilling().setAuthFailUrl("http://localhost:5173/subscriptions/checkout/fail");
        recurringPaymentProvider.prepareResponder(new TossBillingProvider(fixture)::prepareAgreement);
        var mvc = MockMvcBuilders.standaloneSetup(new PaymentController(service, keys, recovery),
                        new PurchaseConsentController(evidence), new UserSubscriptionController(subscriptions))
                .setCustomArgumentResolvers(new AuthenticationPrincipalArgumentResolver()).build();
        String base = "/api/payments/billing-agreements";
        var json = tools.jackson.databind.json.JsonMapper.builder().build();
        var prior = SecurityContextHolder.getContext();
        var context = SecurityContextHolder.createEmptyContext();
        context.setAuthentication(UsernamePasswordAuthenticationToken.authenticated(userDetails(owner), null, List.of()));
        SecurityContextHolder.setContext(context);
        try {
            // Leave the fixture's unconfirmed prepare untouched. Exercise a fresh checkout through MVC.
            var prepare = json.readTree(mvc.perform(post(base + "/prepare").contentType(MediaType.APPLICATION_JSON)
                            .header("Idempotency-Key", UUID.randomUUID().toString())
                            .content(json.writeValueAsBytes(Map.of("subscriptionId", plan, "billingCycle", "YEARLY",
                                    "purpose", "SUBSCRIBE"))))
                    .andExpect(status().isCreated()).andReturn().getResponse().getContentAsByteArray()).required("data");
            String order = prepare.required("orderId").asString();
            var purchase = prepare.required("purchaseQuote");
            String quote = purchase.required("quoteId").asString();
            var checkout = prepare.required("checkout");
            assertThat(order).isNotBlank().isNotEqualTo(result.orderId());
            assertThat(quote).isNotBlank().isNotEqualTo(result.purchaseQuote().quoteId());
            assertThat(purchase.required("confirmations").size()).isEqualTo(5);
            assertThat(prepare.required("amount").decimalValue()).isEqualByComparingTo("999000");
            assertThat(checkout.required("clientKey").asString()).isEqualTo(fixture.getToss().getClientKey());
            assertThat(checkout.required("successUrl").asString()).isEqualTo(fixture.getBilling().getAuthSuccessUrl());
            assertThat(checkout.required("failUrl").asString()).isEqualTo(fixture.getBilling().getAuthFailUrl());
            var consent = json.readTree(mvc.perform(post(base + "/consent").contentType(MediaType.APPLICATION_JSON)
                            .content(json.writeValueAsBytes(Map.of("orderId", order, "quoteId", quote,
                                    "confirmations", yes, "renewalAccepted", true))))
                    .andExpect(status().isOk()).andReturn().getResponse().getContentAsByteArray()).required("data");
            assertThat(consent.asString()).isEqualTo(quote);
            assertThat(subscriptionPaymentRepository.count()).isZero();
            var body = json.writeValueAsBytes(Map.of("orderId", order, "quoteId", quote,
                    "authKey", "synthetic", "customerKey", checkout.required("customerKey"),
                    "amount", prepare.required("amount")));
            var confirmed = json.readTree(mvc.perform(post(base + "/confirm")
                            .contentType(MediaType.APPLICATION_JSON).content(body))
                    .andExpect(status().isOk()).andReturn().getResponse().getContentAsByteArray()).required("data");
            mvc.perform(post(base + "/confirm").contentType(MediaType.APPLICATION_JSON).content(body))
                    .andExpect(status().isOk());
            var outcome = json.readTree(mvc.perform(get("/api/payments/orders/{orderID}/outcome", order))
                    .andExpect(status().isOk()).andReturn().getResponse().getContentAsByteArray()).required("data");
            var agreement = json.readTree(mvc.perform(get(base + "/me"))
                    .andExpect(status().isOk()).andReturn().getResponse().getContentAsByteArray()).required("data");
            var member = json.readTree(mvc.perform(get("/api/user-subscriptions/me"))
                    .andExpect(status().isOk()).andReturn().getResponse().getContentAsByteArray()).required("data");
            assertThat(confirmed.required("orderId").asString()).isEqualTo(order);
            assertThat(confirmed.required("orderStatus").asString()).isEqualTo("DONE");
            assertThat(outcome.required("orderStatus").asString()).isEqualTo("DONE");
            assertThat(outcome.required("targetSubscriptionId").asLong()).isEqualTo(plan);
            assertThat(outcome.required("userSubscriptionId")).isEqualTo(member.required("id"));
            assertThat(agreement.required("status").asString()).isEqualTo("ACTIVE");
            assertThat(agreement.required("nextBillingAt")).isEqualTo(prepare.required("expectedNextBillingDate"));
            for (var pass : List.of(member, agreement.required("subscription"), confirmed.required("subscription"))) {
                assertThat(pass.required("userId").asLong()).isEqualTo(owner);
                assertThat(pass.required("id")).isEqualTo(member.required("id"));
                assertThat(pass.required("status").asString()).isEqualTo("ACTIVE");
                assertThat(pass.required("expiresAt")).isEqualTo(agreement.required("nextBillingAt"));
            }
            assertThat(recurringPaymentProvider.calls()).containsExactly("prepare", "prepare", "confirm", "charge");
            assertThat(subscriptionPaymentRepository.count()).isOne();
            assertThat(db.queryForObject("select count(*) from billing_mail_notices", Integer.class)).isOne();
            assertThat(outbox.claim(onlyNotice("PAYMENT_SUCCEEDED", order)).orElseThrow().details()).contains(order);
        } finally {
            SecurityContextHolder.setContext(prior);
        }
    }

    @Test void consentAndRepeatedConfirmationQueueOneReceiptBoundToPaidOrder() {
        accept();
        assertThat(db.queryForObject("SELECT COUNT(*) FROM billing_mail_notices", Integer.class)).isZero();
        confirm();
        confirm();
        long id = onlyNotice("PAYMENT_SUCCEEDED", result.orderId());
        var delivery = outbox.claim(id).orElseThrow();
        var period = userSubscriptionRepository.findAll().get(0);
        assertThat(delivery.recipient()).isEqualTo("trial@example.invalid");
        assertThat(delivery.details()).contains(result.orderId(), "999,000원", "PREMIUM 연간",
                period.getStartedAt() + " ~ " + period.getExpiresAt(), "다음 결제 예정 " + period.getExpiresAt());
        assertThat(outbox.claim(id)).isEmpty();
        assertThat(subscriptionPaymentRepository.count()).isOne();
    }

    @org.junit.jupiter.params.ParameterizedTest
    @org.junit.jupiter.params.provider.EnumSource(BillingCycle.class)
    void postNoticeFailureDuringRenewalRecoversOnlyLocalSettlement(BillingCycle cycle) {
        var due = LocalDate.now(PilotAccess.SEOUL);
        var price = BigDecimal.valueOf(cycle==BillingCycle.YEARLY ? 1050000 : 109900);
        var agreement = scheduledIncrease(cycle,due,price,"ACCEPT");
        var original = db.queryForMap("SELECT * FROM sales_entitlement WHERE order_id=?",result.orderId());
        recurringPaymentProvider.chargeResult(success("renewal"));
        org.mockito.Mockito.doAnswer(invocation -> {
            PaymentOrder order = invocation.getArgument(0);
            assertThat(order.getPurpose()).isEqualTo(PaymentPurpose.RENEWAL);
            assertThat(onlyNotice("PAYMENT_SUCCEEDED",order.getOrderId())).isPositive();
            assertThat(db.queryForObject("SELECT COUNT(*) FROM sales_payment_period",Integer.class)).isEqualTo(2);
            throw new IllegalStateException("synthetic post-notice failure");
        }).doNothing().when(paymentReceiptEvidenceService).publishSuccessfulChargeEvidence(
                org.mockito.ArgumentMatchers.any(), org.mockito.ArgumentMatchers.any(), org.mockito.ArgumentMatchers.any());
        assertThat(renewals.processDueRenewals(due).failed()).isOne();
        var order = db.queryForObject("SELECT order_id FROM payment_orders WHERE purpose='RENEWAL'",String.class);
        assertThat(paymentOrderRepository.findByOrderId(order).orElseThrow().getStatus())
                .isEqualTo(PaymentOrderStatus.PROVIDER_SUCCEEDED);
        assertThat(subscriptionPaymentRepository.count()).isOne();
        assertThat(userSubscriptionRepository.findAll().get(0).getExpiresAt()).isEqualTo(due);
        assertThat(db.queryForMap("SELECT * FROM sales_entitlement WHERE order_id=?",result.orderId())).isEqualTo(original);
        assertThat(db.queryForObject("SELECT COUNT(*) FROM billing_mail_notices WHERE event_key=?",Integer.class,order))
                .isZero();
        assertThat(db.queryForObject("SELECT COUNT(*) FROM sales_payment_period",Integer.class)).isOne();
        assertThat(renewals.processDueRenewals(due.plusDays(1)).succeeded()).isOne();
        commands.finalizeRenewal(agreement,order);
        assertThat(renewals.processDueRenewals(due.plusDays(1)).attempted()).isZero();
        assertThat(Collections.frequency(recurringPaymentProvider.calls(),"charge")).isEqualTo(2);
        assertThat(subscriptionPaymentRepository.count()).isEqualTo(2);
        assertThat(db.queryForObject("SELECT amount FROM sales_payment_period WHERE order_id=?",BigDecimal.class,order))
                .isEqualByComparingTo(price);
        assertThat(db.queryForObject("SELECT order_id FROM sales_entitlement WHERE replaced_by IS NULL",String.class))
                .isEqualTo(order);
        assertThat(billingAgreementRepository.findById(agreement).orElseThrow().getNextBillingAt())
                .isEqualTo(cycle.nextBillingDate(due));
        var receipt = onlyNotice("PAYMENT_SUCCEEDED",order);
        assertThat(outbox.claim(receipt).orElseThrow().details()).contains(order,BillingNotices.money(price));
        assertThat(outbox.claim(receipt)).isEmpty();
    }

    @Test void postNoticeFailureRollsBackGrantAndReceiptAndRecoveryDoesNotRecharge() {
        accept();
        org.mockito.Mockito.doAnswer(invocation -> {
            assertThat(onlyNotice("PAYMENT_SUCCEEDED", result.orderId())).isPositive();
            assertThat(db.queryForObject("SELECT COUNT(*) FROM sales_payment_period", Integer.class)).isOne();
            throw new IllegalStateException("synthetic post-notice failure");
        }).doNothing().when(paymentReceiptEvidenceService).publishSuccessfulChargeEvidence(
                org.mockito.ArgumentMatchers.any(), org.mockito.ArgumentMatchers.any(), org.mockito.ArgumentMatchers.any());
        assertThatThrownBy(this::confirm).isInstanceOf(IllegalStateException.class)
                .hasMessage("synthetic post-notice failure");
        assertThat(paymentOrderRepository.findByOrderId(result.orderId()).orElseThrow().getStatus())
                .isEqualTo(PaymentOrderStatus.PROVIDER_SUCCEEDED);
        assertThat(subscriptionPaymentRepository.count()).isZero();
        assertThat(userSubscriptionRepository.count()).isZero();
        for (var table : List.of("sales_order_period", "sales_payment_period", "sales_entitlement", "billing_mail_notices")) {
            assertThat(db.queryForObject("SELECT COUNT(*) FROM " + table, Integer.class)).isZero();
        }
        confirm();
        confirm();
        assertThat(recurringPaymentProvider.calls()).containsExactly("prepare", "confirm", "charge");
        assertThat(subscriptionPaymentRepository.count()).isOne();
        assertThat(db.queryForObject("SELECT COUNT(*) FROM sales_entitlement", Integer.class)).isOne();
        var id = onlyNotice("PAYMENT_SUCCEEDED", result.orderId());
        assertThat(outbox.claim(id).orElseThrow().details()).contains(result.orderId());
        assertThat(outbox.claim(id)).isEmpty();
    }

    @org.junit.jupiter.params.ParameterizedTest
    @org.junit.jupiter.params.provider.ValueSource(strings={"VERSION","MONTHLY_PRICE","LIMIT","MISSING","INACTIVE"})
    void queuedRetryRequiresOriginalRenewalTerms(String change) {
        var due = LocalDate.now(PilotAccess.SEOUL);
        var id = scheduledIncrease(BillingCycle.YEARLY,due,BigDecimal.valueOf(1050000),"ACCEPT");
        recurringPaymentProvider.chargeResult(BillingChargeResult.failure("REJECT_CARD_PAYMENT","synthetic"));
        assertThat(renewals.processDueRenewals(due).failed()).isOne();
        var order = db.queryForObject("SELECT order_id FROM payment_orders WHERE purpose='RENEWAL'",String.class);
        var retry = onlyNotice("RENEWAL_FAILED",order);
        switch (change) {
            case "VERSION" -> db.update("UPDATE sales_order_terms SET price_version='candidate-123-0' WHERE order_id=?",order);
            case "MONTHLY_PRICE" -> db.update("UPDATE subscriptions SET price_monthly=199900 WHERE id=?",plan);
            case "LIMIT" -> db.update("UPDATE subscriptions SET download_per_day=25 WHERE id=?",plan);
            case "MISSING" -> db.update("DELETE FROM sales_order_terms WHERE order_id=?",order);
            case "INACTIVE" -> db.update("UPDATE subscriptions SET is_active=FALSE WHERE id=?",plan);
            default -> throw new AssertionError(change);
        }
        boolean stale = outbox.claim(retry).isPresent();
        var run = renewals.processDueRenewals(due.plusDays(1));
        assertThat(Collections.frequency(recurringPaymentProvider.calls(),"charge")).isEqualTo(2);
        assertThat(subscriptionPaymentRepository.count()).isOne();
        assertThat(userSubscriptionRepository.findAll().get(0).getExpiresAt()).isEqualTo(due);
        assertThat(paymentOrderRepository.findByOrderId(order).orElseThrow().getProviderAttempt()).isOne();
        var agreement = billingAgreementRepository.findById(id).orElseThrow();
        org.assertj.core.api.SoftAssertions.assertSoftly(check -> {
            check.assertThat(stale).isFalse();
            check.assertThat(db.queryForObject("SELECT status FROM billing_mail_notices WHERE id=?",String.class,retry))
                    .isEqualTo("SUPPRESSED");
            check.assertThat(run.skipped()).isOne();
            check.assertThat(agreement.getStatus()).isEqualTo(BillingAgreementStatus.SUSPENDED);
            check.assertThat(agreement.getRenewalRetryAt()).isNull();
            check.assertThat(dueIds(due.plusDays(1))).isEmpty();
        });
        assertThat(outbox.claim(onlyNotice("SUBSCRIPTION_STOPPED",order)).orElseThrow().details())
                .contains("기존 갱신 조건",due.toString()).doesNotContain("결제 수단","동의가 없어");
    }

    @org.junit.jupiter.params.ParameterizedTest
    @org.junit.jupiter.params.provider.ValueSource(strings={"TOSS_BILLING_CHARGE_ERROR","TOSS_SECRET_KEY_MISSING",
            "TOSS_BILLING_CHARGE_INVALID","UNRECOGNIZED"})
    void ambiguousRenewalIsNotAConfirmedCardDecline(String code) {
        var due = LocalDate.now(PilotAccess.SEOUL);
        var id = scheduledIncrease(BillingCycle.MONTHLY,due,BigDecimal.valueOf(109900),"ACCEPT");
        recurringPaymentProvider.chargeResult(BillingChargeResult.failure(code,"synthetic"));
        assertThat(renewals.processDueRenewals(due).failed()).isOne();
        assertThat(db.queryForObject("SELECT status FROM payment_orders WHERE purpose='RENEWAL'", String.class))
                .isEqualTo("PENDING_PROVIDER_CONFIRMATION");
        var agreement = billingAgreementRepository.findById(id).orElseThrow();
        assertThat(agreement.getRenewalRetryAt()).isNull();
        assertThat(agreement.getFailureCount()).isZero();
        assertThat(db.queryForObject("SELECT COUNT(*) FROM billing_mail_notices WHERE kind IN " +
                "('RENEWAL_FAILED','SUBSCRIPTION_STOPPED')",Integer.class)).isZero();
        assertThat(renewals.processDueRenewals(due.plusDays(1)).attempted()).isZero();
        assertThat(subscriptionPaymentRepository.count()).isOne();
        assertThat(Collections.frequency(recurringPaymentProvider.calls(),"charge")).isEqualTo(2);
    }

    @Test void activeFirstDeclineCanActuallyDeliverItsOneRetryNotice() {
        var due = LocalDate.now(PilotAccess.SEOUL);
        var agreement = dueOn(due);
        var first = commands.claimRenewal(agreement, due, due.atStartOfDay());
        commands.recordRenewalProviderFailure(agreement, first.orderID(), "DECLINE", "synthetic",
                PaymentCommandTransactionService.ProviderFailureDisposition.FAILED, due);
        long retry = onlyNotice("RENEWAL_FAILED", first.orderID());
        var delivery = outbox.claim(retry).orElseThrow();
        assertThat(delivery.recipient()).isEqualTo("trial@example.invalid");
        assertThat(delivery.details()).contains("유료 이용 종료일 " + due, "다음 결제 시도 예정일 " + due.plusDays(1));
        assertThat(outbox.claim(retry)).isEmpty();
    }

    @Test void pendingRetryIsSuppressedAfterCancellationWithoutChangingPaidEnd() {
        var due = LocalDate.now(PilotAccess.SEOUL);
        var agreement = dueOn(due);
        var first = commands.claimRenewal(agreement, due, due.atStartOfDay());
        commands.recordRenewalProviderFailure(agreement, first.orderID(), "DECLINE", "synthetic",
                PaymentCommandTransactionService.ProviderFailureDisposition.FAILED, due);
        long retry = onlyNotice("RENEWAL_FAILED", first.orderID());
        subscriptions.selfCancel(userDetails(owner));
        subscriptions.selfCancel(userDetails(owner));
        assertThat(outbox.claim(retry)).isEmpty();
        assertThat(db.queryForObject("SELECT status FROM billing_mail_notices WHERE id=?", String.class, retry))
                .isEqualTo("SUPPRESSED");
        var cancellation = db.queryForObject("""
                SELECT id FROM billing_mail_notices WHERE user_id=? AND kind='CANCELLATION_REQUESTED'
                """, Long.class, owner);
        assertThat(outbox.claim(cancellation).orElseThrow().details())
                .contains("이용 종료일 " + due, "자동 갱신을 해제", "환불이 처리되지는");
        assertThat(dueIds(due.plusDays(1))).isEmpty();
    }

    @Test void duplicateReminderCaptureKeepsOneCurrentNoticeWithSameCancellationMethod() {
        var due = reminders.reminderDueDate();
        var agreement = dueOn(due);
        reminders.capture(agreement, due);
        reminders.capture(agreement, due);
        var id = db.queryForObject("""
                SELECT id FROM billing_mail_notices WHERE user_id=? AND kind='RENEWAL_REMINDER'
                """, Long.class, owner);
        assertThat(outbox.claim(id).orElseThrow().details())
                .contains("3일 뒤 " + due, "PREMIUM 연간", "999,000원", result.purchaseQuote().cancellationMethod());
        reminders.capture(agreement, due);
        assertThat(outbox.claim(id)).isEmpty();
    }

    @Test void approvedOnce() {
        assertThat(prepare().purchaseQuote()).isEqualTo(result.purchaseQuote());
        assertThat(result.purchaseQuote().monthlyListPrice()).isEqualByComparingTo("99900");
        assertThat(result.purchaseQuote().planName()).isEqualTo("PREMIUM");
        assertThat(result.purchaseQuote().userType()).isEqualTo(UserType.INDIVIDUAL);
        assertThat(result.purchaseQuote().downloadPerDay()).isEqualTo(10);
        assertThat(result.purchaseQuote().maxWhitelistChannels()).isEqualTo(2);
        assertThat(result.purchaseQuote().maxPlaylists()).isEqualTo(3);
        accept();
        accept();
        confirm();
        confirm();
        assertThat(recurringPaymentProvider.calls()).containsExactly("prepare","prepare","confirm","charge");
        new org.springframework.transaction.support.TransactionTemplate(manager).executeWithoutResult(tx -> {
            var member = userRepository.findById(owner).orElseThrow();
            var pass = paymentOrderRepository.findByOrderId(result.orderId()).orElseThrow().getUserSubscription();
            var proofs = new SalesLicenseEvidence(db);
            var grant = proofs.grant(member, pass, java.time.LocalDate.now(PilotAccess.SEOUL));
            db.update("INSERT INTO sales_recording VALUES (2,0,?,?)",
                    "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad","KRABC2600001");
            var track = Track.builder().id(2L).title("Original").audioFile("a.wav").isActive(true).build();
            var license = License.builder().user(member).track(track).id(5L).licenseCode("test").build();
            proofs.record(license, grant, new org.springframework.core.io.ByteArrayResource("abc".getBytes()), false);
            assertThat(proofs.history(license).get(0).orderId()).isEqualTo(result.orderId());
        });
        assertThat(db.queryForObject("""
                SELECT COUNT(*) FROM sales_order_quote JOIN sales_order_consent USING(quote_id)
                JOIN sales_order_period USING(quote_id) WHERE amount=999000 AND monthly_list_price=99900
                AND accepted_at IS NOT NULL AND ends_on=next_date AND user_id=?
                """, Integer.class, owner)).isOne();
    }

    @Test void rejectWrongOwnerOrMissingChecks() {
        String q = result.purchaseQuote().quoteId();
        String id = result.orderId();
        assertThatThrownBy(() -> evidence.accept(owner+1,id,q,yes,true)).isInstanceOf(BusinessException.class);
        assertThatThrownBy(() -> evidence.accept(owner,id,"wrong",yes,true)).isInstanceOf(BusinessException.class);
        assertThatThrownBy(() -> evidence.accept(owner,id,q,yes,false)).isInstanceOf(BusinessException.class);
        for (int i=0;i<5;i++) {
            var missing = new ArrayList<>(yes);
            missing.set(i,false);
            assertThatThrownBy(() -> evidence.accept(owner,id,q,missing,true)).isInstanceOf(BusinessException.class);
        }
        assertThatThrownBy(this::confirm).isInstanceOf(BusinessException.class);
        assertThat(recurringPaymentProvider.calls()).containsExactly("prepare");
    }

    @Test void versionChangedByCase() {
        accept();
        db.update("UPDATE sales_order_quote SET terms_version=UPPER(terms_version)");
        assertThatThrownBy(this::confirm).isInstanceOf(BusinessException.class);
        assertThat(recurringPaymentProvider.calls()).containsExactly("prepare");
    }

    @Test void expiredOrder() {
        db.update("UPDATE payment_orders SET expires_at=?", java.time.LocalDateTime.now().minusMinutes(1));
        assertThatThrownBy(this::accept).isInstanceOf(BusinessException.class);
        assertThatThrownBy(this::confirm).isInstanceOf(BusinessException.class);
        assertThat(recurringPaymentProvider.calls()).containsExactly("prepare");
    }

    @Test void changedMonthlyPriceInvalidatesAnnualQuote() {
        accept();
        db.update("UPDATE subscriptions SET price_monthly=99000");
        assertThatThrownBy(this::confirm).isInstanceOf(BusinessException.class);
        assertThat(recurringPaymentProvider.calls()).containsExactly("prepare");
    }

    @Test void termsChangedDuringAuthenticationCannotCharge() {
        accept();
        recurringPaymentProvider.confirmProbe(() -> db.update("UPDATE subscriptions SET download_per_day=1"));
        assertThatThrownBy(this::confirm).isInstanceOf(BusinessException.class);
        assertThat(recurringPaymentProvider.calls()).doesNotContain("charge");
    }
}
