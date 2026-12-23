package com.atstudio.atstudio.service;

import com.atstudio.atstudio.common.exception.BUSINESS_ERROR;
import com.atstudio.atstudio.common.exception.BusinessException;
import com.atstudio.atstudio.config.JpaConfig;
import com.atstudio.atstudio.config.PaymentProperties;
import com.atstudio.atstudio.entity.BillingAgreement;
import com.atstudio.atstudio.entity.PaymentOrder;
import com.atstudio.atstudio.entity.Subscription;
import com.atstudio.atstudio.entity.SubscriptionPriceChange;
import com.atstudio.atstudio.entity.SubscriptionPriceDecision.Choice;
import com.atstudio.atstudio.repository.SubscriptionPriceChangeRepository;
import com.atstudio.atstudio.repository.SubscriptionPriceDecisionRepository;
import com.atstudio.atstudio.entity.Track;
import com.atstudio.atstudio.entity.User;
import com.atstudio.atstudio.entity.UserSubscription;
import com.atstudio.atstudio.entity.enums.BillingAgreementStatus;
import com.atstudio.atstudio.entity.enums.BillingCycle;
import com.atstudio.atstudio.entity.enums.PaymentOrderStatus;
import com.atstudio.atstudio.entity.enums.PaymentProviderType;
import com.atstudio.atstudio.entity.enums.PaymentPurpose;
import com.atstudio.atstudio.entity.enums.SubscriptionStatus;
import com.atstudio.atstudio.entity.enums.UserRole;
import com.atstudio.atstudio.entity.enums.UserType;
import com.atstudio.atstudio.security.CustomUserDetails;
import com.atstudio.atstudio.service.payment.billing.BillingKeyCrypto;
import com.atstudio.atstudio.service.payment.provider.recurring.BillingChargeResult;
import com.atstudio.atstudio.service.storage.StorageRoot;
import com.atstudio.atstudio.service.storage.StorageService;
import jakarta.persistence.EntityManager;
import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Test;
import org.mockito.MockedStatic;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.data.jpa.test.autoconfigure.DataJpaTest;
import org.springframework.boot.jdbc.test.autoconfigure.AutoConfigureTestDatabase;
import org.springframework.boot.test.context.TestConfiguration;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Import;
import org.springframework.core.io.ByteArrayResource;
import org.springframework.core.io.Resource;
import org.springframework.test.context.bean.override.mockito.MockitoBean;
import org.springframework.transaction.annotation.Propagation;
import org.springframework.transaction.annotation.Transactional;

import javax.sql.DataSource;
import java.math.BigDecimal;
import com.atstudio.atstudio.service.mail.BillingMailEvent;
import org.springframework.test.context.event.ApplicationEvents;
import org.springframework.test.context.event.RecordApplicationEvents;
import java.sql.SQLException;
import java.time.LocalDate;
import java.time.LocalTime;
import java.util.ArrayList;
import java.util.Comparator;
import java.util.List;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.ArgumentMatchers.anyString;
import static org.mockito.ArgumentMatchers.eq;
import static org.mockito.BDDMockito.given;
import static org.mockito.Mockito.CALLS_REAL_METHODS;
import static org.mockito.Mockito.mockStatic;
import static org.mockito.Mockito.never;
import static org.mockito.Mockito.times;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.verifyNoInteractions;

@RecordApplicationEvents
@DataJpaTest(properties = "app.mail.billing.enabled=true")
@AutoConfigureTestDatabase(replace = AutoConfigureTestDatabase.Replace.ANY)
@Import({
        JpaConfig.class,
        PaymentCommandKeyFactory.class,
        PaymentCommandTransactionService.class,
        RecurringRenewalService.class,
        RenewalNoticeService.class,
        SubscriptionScheduler.class,
        DownloadService.class,
        RecurringRenewalCommandIntegrationTest.PaymentConfiguration.class,
        BillingAgreementCommandIntegrationTestSupport.ProviderConfiguration.class
})
@Transactional(propagation = Propagation.NOT_SUPPORTED)
@DisplayName("Recurring renewal payment command integration tests")
class RecurringRenewalCommandIntegrationTest {

    @TestConfiguration(proxyBeanMethods = false)
    static class PaymentConfiguration {

        @Bean
        PaymentProperties paymentProperties() {
            PaymentProperties properties = new PaymentProperties();
            properties.setSchedulerZone("Asia/Seoul");
            return properties;
        }
    }

    @Autowired RecurringRenewalService service;
    @Autowired ApplicationEvents notices;
    @Autowired RenewalNoticeService reminderService;
    @Autowired PricingConsentService pricing;
    @Autowired SubscriptionPriceChangeRepository priceChanges;
    @Autowired SubscriptionPriceDecisionRepository priceDecisions;
    @Autowired PaymentCommandTransactionService paymentCommands;
    @Autowired SubscriptionScheduler scheduler;
    @Autowired DownloadService downloadService;
    @Autowired DataSource dataSource;
    @Autowired com.atstudio.atstudio.repository.UserRepository userRepository;
    @Autowired com.atstudio.atstudio.repository.SubscriptionRepository subscriptionRepository;
    @Autowired com.atstudio.atstudio.repository.UserSubscriptionRepository userSubscriptionRepository;
    @Autowired com.atstudio.atstudio.repository.BillingAgreementRepository billingAgreementRepository;
    @Autowired com.atstudio.atstudio.repository.PaymentOrderRepository paymentOrderRepository;
    @Autowired com.atstudio.atstudio.repository.SubscriptionPaymentRepository subscriptionPaymentRepository;
    @Autowired com.atstudio.atstudio.repository.TrackRepository trackRepository;
    @Autowired com.atstudio.atstudio.repository.TrackDownloadRepository trackDownloadRepository;
    @Autowired com.atstudio.atstudio.repository.LicenseRepository licenseRepository;
    @Autowired BillingAgreementCommandIntegrationTestSupport.TestRecurringPaymentProvider recurringPaymentProvider;
    @Autowired EntityManager entityManager;

    @MockitoBean PilotAccess pilotAccess;
    @MockitoBean BillingKeyCrypto billingKeyCrypto;
    @MockitoBean EmailService emailService;
    @MockitoBean PaymentReceiptEvidenceService paymentReceiptEvidenceService;
    @MockitoBean PaymentReconciliationIncidentService incidentService;
    @MockitoBean PlaylistService playlistService;
    @MockitoBean StorageService storageService;

    @BeforeEach
    void verifyIsolatedDatabase() throws SQLException {
        try (var connection = dataSource.getConnection()) {
            assertThat(connection.getMetaData().getURL()).startsWith("jdbc:h2:mem:");
        }
    }

    @AfterEach
    void cleanDatabase() {
        priceDecisions.deleteAll();
        priceChanges.deleteAll();
        licenseRepository.deleteAll();
        trackDownloadRepository.deleteAll();
        trackRepository.deleteAll();
        subscriptionPaymentRepository.deleteAll();
        paymentOrderRepository.deleteAll();
        billingAgreementRepository.deleteAll();
        userSubscriptionRepository.deleteAll();
        subscriptionRepository.deleteAll();
        userRepository.deleteAll();
    }

    @Test
    void announcedPriceRequiresEachOwnersChoiceAndPreservesPaidThroughDate() {
        LocalDate today = LocalDate.now(java.time.ZoneId.of("Asia/Seoul"));
        LocalDate due = today.plusDays(3);
        Fixture accept = persistRenewalFixture("consenting", due);
        Fixture decline = persistRenewalFixture("declining", due);
        Fixture silent = persistRenewalFixture("silent", due);
        Fixture foreign = persistRenewalFixture("other-plan", due.plusMonths(1));
        for (Fixture other : List.of(decline, silent)) {
            other.userSubscription().startNewSubscription(accept.subscription(), BillingCycle.MONTHLY,
                    due.minusMonths(1), due);
            userSubscriptionRepository.saveAndFlush(other.userSubscription());
        }
        var offer = pricing.schedule(accept.user().getId(), accept.subscription().getId(), BillingCycle.MONTHLY,
                BigDecimal.valueOf(12000), due);
        assertThat(notices.stream(BillingMailEvent.class).toList()).hasSize(3)
                .allSatisfy(e -> assertThat(e.details()).contains("9,900원", "12,000원", due.toString(), "토스", "해지"));
        assertThat(pricing.mine(foreign.user().getId())).isEmpty();
        assertThatThrownBy(() -> pricing.decide(foreign.user().getId(), offer.id(), Choice.ACCEPT))
                .isInstanceOf(BusinessException.class);
        assertThatThrownBy(() -> pricing.decide(accept.user().getId(), offer.id(), Choice.NEW_CHECKOUT))
                .isInstanceOf(BusinessException.class);
        pricing.decide(accept.user().getId(), offer.id(), Choice.ACCEPT);
        pricing.decide(accept.user().getId(), offer.id(), Choice.ACCEPT);
        pricing.decide(decline.user().getId(), offer.id(), Choice.DECLINE);
        assertThat(priceDecisions.count()).isEqualTo(2);
        reminderService.capture(accept.agreementID(), due);
        reminderService.capture(silent.agreementID(), due);
        assertThat(notices.stream(BillingMailEvent.class).filter(e -> e.kind() == BillingMailEvent.Kind.RENEWAL_REMINDER))
                .singleElement().satisfies(e -> assertThat(e.details()).contains("12,000원"));
        given(billingKeyCrypto.decrypt("encrypted-key")).willReturn("billing_raw_key");
        recurringPaymentProvider.chargeResult(BillingChargeResult.success("price-tx", "CARD", "1234", "{}"));
        var run = service.processDueRenewals(due);
        assertThat(run.succeeded()).isOne();
        assertThat(run.skipped()).isEqualTo(2);
        assertThat(recurringPaymentProvider.calls()).containsExactly("charge");
        assertThat(renewalOrderFor(accept.agreementID()).getAmount()).isEqualByComparingTo("12000");
        for (Fixture protectedOwner : List.of(decline, silent)) {
            assertThat(billingAgreementRepository.findById(protectedOwner.agreementID()).orElseThrow().getStatus())
                    .isEqualTo(BillingAgreementStatus.SUSPENDED);
            assertThat(userSubscriptionRepository.findById(protectedOwner.userSubscriptionID()).orElseThrow().getExpiresAt()).isEqualTo(due);
        }
    }

    @Test
    void withdrawalBetweenClaimAndProviderSubmissionCancelsOnlyUnsubmittedOrder() {
        LocalDate due = LocalDate.now(java.time.ZoneId.of("Asia/Seoul")).plusDays(1);
        Fixture owner = persistRenewalFixture("withdraw", due);
        var offer = pricing.schedule(owner.user().getId(), owner.subscription().getId(), BillingCycle.MONTHLY,
                new BigDecimal("12000"), due);
        pricing.decide(owner.user().getId(), offer.id(), Choice.ACCEPT);
        var claim = paymentCommands.claimRenewal(owner.agreementID(), due, due.atStartOfDay());
        assertThat(claim.action()).isEqualTo(PaymentCommandTransactionService.RenewalAction.CALL_PROVIDER);
        pricing.decide(owner.user().getId(), offer.id(), Choice.WITHDRAW);
        assertThatThrownBy(() -> paymentCommands.authorizeRenewalProviderCall(owner.agreementID(), claim.orderID()))
                .isInstanceOf(BusinessException.class);
        assertThat(renewalOrderFor(owner.agreementID()).getStatus()).isEqualTo(PaymentOrderStatus.CANCELLED);
        assertThat(subscriptionPaymentRepository.count()).isZero();
        assertThat(recurringPaymentProvider.calls()).isEmpty();
    }

    @Test
    void consentWindowIsThirtyDaysThroughTheDayBeforeAndFreeToPaidIsVersionBound() {
        LocalDate today = LocalDate.now(java.time.ZoneId.of("Asia/Seoul"));
        var due = today.plusDays(30);
        Fixture owner = persistRenewalFixture("trial-change", due, BigDecimal.ZERO);
        var offer = pricing.schedule(owner.user().getId(), owner.subscription().getId(), BillingCycle.MONTHLY,
                BigDecimal.valueOf(1000), due);
        var revision = priceChanges.findById(offer.id()).orElseThrow();
        assertThat(revision.acceptsDecisionOn(today.minusDays(1))).isFalse();
        assertThat(revision.acceptsDecisionOn(today)).isTrue();
        assertThat(revision.acceptsDecisionOn(due.minusDays(1))).isTrue();
        assertThat(revision.acceptsDecisionOn(due)).isFalse();
        assertThat(offer.previousAmount()).isEqualByComparingTo("0");
        assertThatThrownBy(() -> pricing.schedule(owner.user().getId(), owner.subscription().getId(), BillingCycle.MONTHLY,
                BigDecimal.valueOf(2000), today.plusDays(2))).isInstanceOf(BusinessException.class);
        assertThatThrownBy(() -> pricing.schedule(owner.user().getId(), owner.subscription().getId(), BillingCycle.YEARLY,
                BigDecimal.valueOf(200000), today.plusDays(31))).isInstanceOf(BusinessException.class);
        assertThat(service.processDueRenewals(due).attempted()).isZero();
        assertThat(recurringPaymentProvider.calls()).isEmpty();
        assertThat(paymentOrderRepository.count()).isZero();
    }

    @Test
    void historicalConsentDoesNotTransferAndWithdrawalStopsAFailedRenewalRetry() {
        LocalDate today = LocalDate.now(java.time.ZoneId.of("Asia/Seoul"));
        LocalDate effective = today.plusDays(1);
        Fixture old = persistRenewalFixture("old-version", effective);
        var oldRevision = priceChanges.saveAndFlush(SubscriptionPriceChange.builder()
                .subscription(old.subscription()).billingCycle(BillingCycle.MONTHLY)
                .previousAmount(BigDecimal.valueOf(9900)).newAmount(BigDecimal.valueOf(10000))
                .effectiveOn(today.minusMonths(1)).announcedBy(old.user().getId()).build());
        priceDecisions.saveAndFlush(com.atstudio.atstudio.entity.SubscriptionPriceDecision.builder()
                .ownerId(old.user().getId()).change(oldRevision).choice(Choice.ACCEPT)
                .recordedAt(today.minusMonths(1).minusDays(1).atStartOfDay()).build());
        pricing.schedule(old.user().getId(), old.subscription().getId(), BillingCycle.MONTHLY,
                BigDecimal.valueOf(11000), effective);
        assertThat(service.processDueRenewals(effective).attempted()).isZero();
        assertThat(recurringPaymentProvider.calls()).isEmpty();

        Fixture retry = persistRenewalFixture("retry-version", effective);
        var offer = pricing.schedule(retry.user().getId(), retry.subscription().getId(), BillingCycle.MONTHLY,
                BigDecimal.valueOf(12000), effective);
        pricing.decide(retry.user().getId(), offer.id(), Choice.ACCEPT);
        given(billingKeyCrypto.decrypt("encrypted-key")).willReturn("billing_raw_key");
        recurringPaymentProvider.chargeResult(BillingChargeResult.failure("DECLINED", "Synthetic decline"));
        assertThat(service.processDueRenewals(effective).failed()).isOne();
        pricing.decide(retry.user().getId(), offer.id(), Choice.WITHDRAW);
        assertThat(service.processDueRenewals(effective.plusDays(1)).attempted()).isZero();
        assertThat(recurringPaymentProvider.calls()).containsExactly("charge");
        assertThat(subscriptionPaymentRepository.count()).isZero();
    }

    @Test
    void expiryAfterOfflineRetryWindowSendsOneStopWithoutAnotherCharge() {
        LocalDate due = LocalDate.now(java.time.ZoneId.of("Asia/Seoul")).minusDays(4);
        Fixture fixture = persistRenewalFixture("missed-window", due);
        given(billingKeyCrypto.decrypt("encrypted-key")).willReturn("billing_raw_key");
        recurringPaymentProvider.chargeResult(BillingChargeResult.failure("DECLINED", "Renewal declined."));
        assertThat(service.processDueRenewals(due).failed()).isOne();
        assertThat(service.processDueRenewals(due.plusDays(4)).attempted()).isZero();
        scheduler.processExpiredSubscriptions();
        scheduler.processExpiredSubscriptions();
        assertThat(notices.stream(BillingMailEvent.class).toList()).satisfiesExactly(
                first -> assertThat(first.kind()).isEqualTo(BillingMailEvent.Kind.RENEWAL_FAILED),
                stop -> {
                    assertThat(stop.kind()).isEqualTo(BillingMailEvent.Kind.SUBSCRIPTION_STOPPED);
                    assertThat(stop.details()).contains("만료", due.plusDays(3).toString());
                });
        assertThat(userSubscriptionRepository.findById(fixture.userSubscriptionID()).orElseThrow().getStatus())
                .isEqualTo(SubscriptionStatus.EXPIRED);
        assertThat(recurringPaymentProvider.calls()).containsExactly("charge");
    }

    @Test
    void reminderUsesBothOwnersActualNextCyclesAndRejectsChangedOrCancelledSnapshot() {
        LocalDate due = LocalDate.now(java.time.ZoneId.of("Asia/Seoul")).plusDays(3);
        Fixture monthly = persistRenewalFixture("monthly", due);
        Fixture annual = persistRenewalFixture("annual", due);
        persistRenewalFixture("one-day-later", due.plusDays(1));
        annual.userSubscription().schedulePendingChange(annual.subscription(), BillingCycle.YEARLY);
        userSubscriptionRepository.saveAndFlush(annual.userSubscription());

        var ids = billingAgreementRepository.findReminderIds(due, 0, org.springframework.data.domain.PageRequest.of(0, 100));
        assertThat(ids).containsExactly(monthly.agreementID(), annual.agreementID());
        ids.forEach(id -> reminderService.capture(id, due));
        var mail = notices.stream(BillingMailEvent.class).toList();
        assertThat(mail).extracting(BillingMailEvent::userId).containsExactly(monthly.user().getId(), annual.user().getId());
        assertThat(mail.get(0).details()).contains("월간 9,900원", due.toString());
        assertThat(mail.get(1).details()).contains("연간 99,000원", due.toString());
        assertThat(mail).allMatch(reminderService::matchesCurrent);
        assertThat(reminderService.matchesCurrent(new BillingMailEvent(annual.user().getId(), mail.get(0).kind(),
                mail.get(0).eventKey(), mail.get(0).details()))).isFalse();
        monthly.userSubscription().cancel();
        userSubscriptionRepository.saveAndFlush(monthly.userSubscription());
        annual.userSubscription().clearPendingChange();
        userSubscriptionRepository.saveAndFlush(annual.userSubscription());
        assertThat(mail).noneMatch(reminderService::matchesCurrent);
        assertThat(subscriptionPaymentRepository.count()).isZero();
    }

    @Test
    @DisplayName("old renewal period order is never reused for the current agreement/subscription period")
    void oldPeriodOrderIsNotReused() {
        LocalDate currentDue = LocalDate.of(2026, 8, 17);
        Fixture fixture = persistRenewalFixture("old-period", currentDue);
        PaymentOrder oldOrder = paymentOrderRepository.saveAndFlush(PaymentOrder.builder()
                .orderId("OLD-REN")
                .commandKey("RENEWAL:%d:%d:%s".formatted(
                        fixture.agreementID(),
                        fixture.userSubscriptionID(),
                        currentDue.minusMonths(1)))
                .user(fixture.user())
                .purpose(PaymentPurpose.RENEWAL)
                .provider(PaymentProviderType.TOSS)
                .subscription(fixture.subscription())
                .userSubscription(fixture.userSubscription())
                .billingAgreement(fixture.agreement())
                .billingCycle(BillingCycle.MONTHLY)
                .billingPeriodStart(currentDue.minusMonths(1))
                .amount(BigDecimal.valueOf(9900))
                .currency("KRW")
                .expiresAt(currentDue.minusMonths(1).plusDays(3).atTime(LocalTime.MAX))
                .build());
        oldOrder.markFailed("DECLINED", "Old period failure.");
        paymentOrderRepository.saveAndFlush(oldOrder);
        given(billingKeyCrypto.decrypt("encrypted-key")).willReturn("billing_raw_key");

        RecurringRenewalService.RenewalRunResult result = service.processDueRenewals(currentDue);

        assertThat(result.succeeded()).isEqualTo(1);
        entityManager.clear();
        List<PaymentOrder> orders = paymentOrderRepository.findAll();
        assertThat(orders).hasSize(2);
        PaymentOrder currentOrder = orders.stream()
                .filter(order -> !"OLD-REN".equals(order.getOrderId()))
                .findFirst()
                .orElseThrow();
        assertThat(paymentOrderRepository.findByOrderId("OLD-REN").orElseThrow().getStatus())
                .isEqualTo(PaymentOrderStatus.FAILED);
        assertThat(currentOrder.getBillingPeriodStart()).isEqualTo(currentDue);
        assertThat(currentOrder.getCommandKey()).isEqualTo("RENEWAL:%d:%d:%s".formatted(
                fixture.agreementID(),
                fixture.userSubscriptionID(),
                currentDue));
        assertThat(currentOrder.getStatus()).isEqualTo(PaymentOrderStatus.DONE);
        assertThat(currentOrder.getProviderAttempt()).isEqualTo(1);
    }

    @Test
    void inactiveScheduledPlanCannotStartOrSubmitRenewal() {
        LocalDate due = LocalDate.of(2026, 8, 17);
        Fixture owner = persistRenewalFixture("pending", due, BigDecimal.valueOf(19900));
        Subscription lower = subscriptionRepository.saveAndFlush(Subscription.builder()
                .name("Lower").userType(UserType.INDIVIDUAL)
                .priceMonthly(BigDecimal.valueOf(7900)).priceYearly(BigDecimal.valueOf(79000))
                .downloadPerDay(3).maxWhitelistChannels(1).build());
        owner.userSubscription().schedulePendingChange(lower, BillingCycle.YEARLY);
        userSubscriptionRepository.saveAndFlush(owner.userSubscription());
        var claim = paymentCommands.claimRenewal(owner.agreementID(), due, due.atStartOfDay());
        assertThat(claim.action()).isEqualTo(PaymentCommandTransactionService.RenewalAction.CALL_PROVIDER);
        org.springframework.test.util.ReflectionTestUtils.setField(lower, "isActive", false);
        subscriptionRepository.saveAndFlush(lower);
        assertThatThrownBy(() -> paymentCommands.authorizeRenewalProviderCall(owner.agreementID(), claim.orderID()))
                .isInstanceOf(BusinessException.class);
        assertThat(renewalOrderFor(owner.agreementID()).getStatus()).isEqualTo(PaymentOrderStatus.CANCELLED);
        Fixture other = persistRenewalFixture("blocked", due, BigDecimal.valueOf(19900));
        other.userSubscription().schedulePendingChange(lower, BillingCycle.YEARLY);
        userSubscriptionRepository.saveAndFlush(other.userSubscription());
        assertThat(paymentCommands.claimRenewal(other.agreementID(), due, due.atStartOfDay()).action())
                .isEqualTo(PaymentCommandTransactionService.RenewalAction.SKIPPED);
        for (Fixture fixture : java.util.List.of(owner, other)) {
            var current = userSubscriptionRepository.findById(fixture.userSubscriptionID()).orElseThrow();
            assertThat(current.getExpiresAt()).isEqualTo(due);
            assertThat(current.getSubscription().getId()).isEqualTo(fixture.subscription().getId());
            assertThat(current.getPendingSubscription().getId()).isEqualTo(lower.getId());
            assertThat(billingAgreementRepository.findById(fixture.agreementID()).orElseThrow().getStatus())
                    .isEqualTo(BillingAgreementStatus.SUSPENDED);
        }
        assertThat(paymentOrderRepository.count()).isOne();
        assertThat(subscriptionPaymentRepository.count()).isZero();
        assertThat(recurringPaymentProvider.calls()).isEmpty();
    }

    @Test
    void scheduledDowngradeAndCycleChangeApplyOnlyToSuccessfulRenewal() {
        LocalDate due = LocalDate.of(2026, 8, 17);
        Fixture first = persistRenewalFixture("switch-a", due, BigDecimal.valueOf(19900));
        Fixture second = persistRenewalFixture("switch-b", due, BigDecimal.valueOf(19900));
        Subscription lower = subscriptionRepository.saveAndFlush(Subscription.builder()
                .name("Lower").userType(UserType.INDIVIDUAL)
                .priceMonthly(BigDecimal.valueOf(7900)).priceYearly(BigDecimal.valueOf(79000))
                .downloadPerDay(3).maxWhitelistChannels(1).build());
        for (Fixture fixture : java.util.List.of(first, second)) {
            fixture.userSubscription().schedulePendingChange(lower, BillingCycle.YEARLY);
            userSubscriptionRepository.saveAndFlush(fixture.userSubscription());
        }
        given(billingKeyCrypto.decrypt("encrypted-key")).willReturn("billing_raw_key");
        recurringPaymentProvider.chargeResults(
                BillingChargeResult.success("tx_switch", "CARD", "1234", "{}"),
                BillingChargeResult.failure("DECLINED", "Second renewal declined."));
        var result = service.processDueRenewals(due);
        assertThat(result.succeeded()).isOne();
        assertThat(result.failed()).isOne();
        entityManager.clear();
        var paid = userSubscriptionRepository.findById(first.userSubscription().getId()).orElseThrow();
        assertThat(paid.getSubscription().getId()).isEqualTo(lower.getId());
        assertThat(paid.getBillingCycle()).isEqualTo(BillingCycle.YEARLY);
        assertThat(paid.hasPending()).isFalse();
        assertThat(paid.getExpiresAt()).isEqualTo(due.plusYears(1));
        assertThat(renewalOrderFor(first.agreementID()).getAmount()).isEqualByComparingTo("79000");
        assertThat(subscriptionPaymentRepository.count()).isOne();
        var declined = userSubscriptionRepository.findById(second.userSubscription().getId()).orElseThrow();
        assertThat(declined.getSubscription().getId()).isEqualTo(second.userSubscription().getSubscription().getId());
        assertThat(declined.getBillingCycle()).isEqualTo(BillingCycle.MONTHLY);
        // In the ordinary application a decline extends access only for the three-day retry grace.
        assertThat(declined.getExpiresAt()).isEqualTo(due.plusDays(3));
        var agreement = billingAgreementRepository.findById(second.agreementID()).orElseThrow();
        assertThat(agreement.getNextBillingAt()).isEqualTo(due);
        assertThat(agreement.getRenewalRetryAt()).isEqualTo(due.plusDays(1));
        assertThat(declined.getPendingSubscription().getId()).isEqualTo(lower.getId());
        assertThat(declined.getPendingBillingCycle()).isEqualTo(BillingCycle.YEARLY);
    }

    @Test
    @DisplayName("first agreement success stays committed when a later agreement fails")
    void firstAgreementCommitSurvivesLaterAgreementFailure() {
        LocalDate due = LocalDate.of(2026, 8, 17);
        Fixture first = persistRenewalFixture("batch-a", due);
        Fixture second = persistRenewalFixture("batch-b", due);
        given(billingKeyCrypto.decrypt("encrypted-key")).willReturn("billing_raw_key");
        recurringPaymentProvider.chargeResults(
                BillingChargeResult.success("tx_first", "CARD", "1234", "{\"paymentKey\":\"first\"}"),
                BillingChargeResult.failure("DECLINED", "Second renewal declined."));

        RecurringRenewalService.RenewalRunResult result = service.processDueRenewals(due);

        assertThat(result.succeeded()).isEqualTo(1);
        assertThat(result.failed()).isEqualTo(1);
        assertThat(notices.stream(BillingMailEvent.class).toList()).satisfiesExactly(
                paid -> {
                    assertThat(paid.kind()).isEqualTo(BillingMailEvent.Kind.PAYMENT_SUCCEEDED);
                    assertThat(paid.userId()).isEqualTo(first.user().getId());
                },
                failure -> {
                    assertThat(failure.kind()).isEqualTo(BillingMailEvent.Kind.RENEWAL_FAILED);
                    assertThat(failure.userId()).isEqualTo(second.user().getId());
                });
        entityManager.clear();

        PaymentOrder firstOrder = renewalOrderFor(first.agreementID());
        PaymentOrder secondOrder = renewalOrderFor(second.agreementID());
        assertThat(firstOrder.getStatus()).isEqualTo(PaymentOrderStatus.DONE);
        assertThat(secondOrder.getStatus()).isEqualTo(PaymentOrderStatus.FAILED);
        assertThat(subscriptionPaymentRepository.count()).isEqualTo(1);
        assertThat(subscriptionPaymentRepository.findByPaymentOrder(firstOrder)).isPresent();
        assertThat(subscriptionPaymentRepository.findByPaymentOrder(secondOrder)).isEmpty();
        assertThat(billingAgreementRepository.findById(first.agreementID()).orElseThrow().getNextBillingAt())
                .isEqualTo(due.plusMonths(1));
        assertThat(billingAgreementRepository.findById(second.agreementID()).orElseThrow().getFailureCount())
                .isEqualTo(1);
        assertThat(billingAgreementRepository.findById(second.agreementID()).orElseThrow().getNextBillingAt())
                .isEqualTo(due);
        assertThat(billingAgreementRepository.findById(second.agreementID()).orElseThrow().getRenewalRetryAt())
                .isEqualTo(due.plusDays(1));
    }

    @Test
    @DisplayName("a next-day deterministic retry reuses the period order and advances only attempt identity")
    void deterministicRetryReusesPeriodOrderAndCommand() {
        LocalDate due = LocalDate.of(2026, 8, 17);
        Fixture fixture = persistRenewalFixture("two-day-retry", due);
        given(billingKeyCrypto.decrypt("encrypted-key")).willReturn("billing_raw_key");
        recurringPaymentProvider.chargeResults(
                BillingChargeResult.failure("DECLINED", "First renewal attempt declined."),
                BillingChargeResult.success("tx_retry_success", "CARD", "1234", "{}"));

        RecurringRenewalService.RenewalRunResult first = service.processDueRenewals(due);

        assertThat(first.failed()).isEqualTo(1);
        entityManager.clear();
        PaymentOrder firstAttempt = renewalOrderFor(fixture.agreementID());
        Long retainedOrderID = firstAttempt.getId();
        String retainedOrderReference = firstAttempt.getOrderId();
        String retainedCommandKey = firstAttempt.getCommandKey();
        String firstAttemptKey = firstAttempt.getProviderIdempotencyKey();
        assertThat(firstAttempt.getBillingPeriodStart()).isEqualTo(due);
        assertThat(firstAttempt.getProviderAttempt()).isEqualTo(1);
        assertThat(billingAgreementRepository.findById(fixture.agreementID()).orElseThrow().getNextBillingAt())
                .isEqualTo(due);
        assertThat(billingAgreementRepository.findById(fixture.agreementID()).orElseThrow().getRenewalRetryAt())
                .isEqualTo(due.plusDays(1));

        RecurringRenewalService.RenewalRunResult second = service.processDueRenewals(due.plusDays(1));

        assertThat(second.succeeded()).isEqualTo(1);
        assertThat(notices.stream(BillingMailEvent.class).toList()).satisfiesExactly(
                failed -> assertThat(failed.details()).contains(due.plusDays(3).toString(), due.plusDays(1).toString()),
                recovered -> assertThat(recovered.details()).contains("재결제 성공", due.plusMonths(1).toString()));
        entityManager.clear();
        PaymentOrder retried = renewalOrderFor(fixture.agreementID());
        assertThat(retried.getId()).isEqualTo(retainedOrderID);
        assertThat(retried.getOrderId()).isEqualTo(retainedOrderReference);
        assertThat(retried.getCommandKey()).isEqualTo(retainedCommandKey);
        assertThat(retried.getBillingPeriodStart()).isEqualTo(due);
        assertThat(retried.getProviderAttempt()).isEqualTo(2);
        assertThat(retried.getProviderIdempotencyKey())
                .isNotEqualTo(firstAttemptKey)
                .endsWith("attempt-2");
        assertThat(paymentOrderRepository.count()).isEqualTo(1);
        assertThat(recurringPaymentProvider.calls()).containsExactly("charge", "charge");
        assertThat(billingAgreementRepository.findById(fixture.agreementID()).orElseThrow().getNextBillingAt())
                .isEqualTo(due.plusMonths(1));
        assertThat(billingAgreementRepository.findById(fixture.agreementID()).orElseThrow().getRenewalRetryAt())
                .isNull();
    }

    @Test
    @DisplayName("three failures consume same-day retry gates and suspend one renewal command without a paid ledger")
    void threeConsecutiveFailuresConsumeRetryGateAndSuspend() {
        LocalDate due = LocalDate.of(2026, 9, 8);
        LocalDate graceEndsAt = due.plusDays(3);
        Fixture fixture = persistRenewalFixture("terminal-failure", due);
        given(billingKeyCrypto.decrypt("encrypted-key")).willReturn("billing_raw_key");
        recurringPaymentProvider.chargeResults(
                BillingChargeResult.failure("DECLINED", "First attempt declined."),
                BillingChargeResult.failure("DECLINED", "Second attempt declined."),
                BillingChargeResult.failure("DECLINED", "Third attempt declined."));
        List<PaymentOrder> attempts = new ArrayList<>();

        for (int attempt = 1; attempt <= 3; attempt++) {
            int expectedAttempt = attempt;
            LocalDate runDay = due.plusDays(attempt - 1);
            recurringPaymentProvider.chargeProbe(() -> {
                entityManager.clear();
                PaymentOrder processing = renewalOrderFor(fixture.agreementID());
                BillingAgreement agreement = billingAgreementRepository.findById(fixture.agreementID()).orElseThrow();
                assertThat(processing.getStatus()).isEqualTo(PaymentOrderStatus.PROCESSING);
                assertThat(processing.getProviderAttempt()).isEqualTo(expectedAttempt);
                assertThat(agreement.getRenewalRetryAt()).isNull();
                assertThat(agreement.getFailureCount()).isEqualTo(expectedAttempt - 1);
                assertThat(billingAgreementRepository.findDueRenewalCandidateIDs(
                        BillingAgreementStatus.ACTIVE, runDay, runDay.minusDays(3))).isEmpty();
                assertThat(service.processDueRenewals(runDay))
                        .isEqualTo(new RecurringRenewalService.RenewalRunResult(0, 0, 0, 0));
            });

            assertThat(service.processDueRenewals(runDay))
                    .isEqualTo(new RecurringRenewalService.RenewalRunResult(1, 0, 1, 0));
            entityManager.clear();
            PaymentOrder failed = renewalOrderFor(fixture.agreementID());
            attempts.add(failed);
            BillingAgreement agreement = billingAgreementRepository.findById(fixture.agreementID()).orElseThrow();
            UserSubscription subscription = userSubscriptionRepository.findById(fixture.userSubscriptionID())
                    .orElseThrow();
            assertThat(failed.getStatus()).isEqualTo(PaymentOrderStatus.FAILED);
            assertThat(failed.getFailureCode()).isEqualTo("DECLINED");
            assertThat(failed.getProviderAttempt()).isEqualTo(attempt);
            assertThat(failed.getBillingPeriodStart()).isEqualTo(due);
            assertThat(failed.getCommandKey()).isEqualTo("RENEWAL:%d:%d:%s".formatted(
                    fixture.agreementID(), fixture.userSubscriptionID(), due));
            assertThat(failed.getProviderIdempotencyKey()).endsWith("attempt-" + attempt);
            assertThat(recurringPaymentProvider.lastChargeCommand().orderId()).isEqualTo(failed.getOrderId());
            assertThat(recurringPaymentProvider.lastChargeCommand().idempotencyKey())
                    .isEqualTo(failed.getProviderIdempotencyKey());
            assertThat(agreement.getFailureCount()).isEqualTo(attempt);
            assertThat(agreement.getNextBillingAt()).isEqualTo(due);
            assertThat(agreement.getStatus()).isEqualTo(attempt == 3
                    ? BillingAgreementStatus.SUSPENDED : BillingAgreementStatus.ACTIVE);
            assertThat(agreement.getRenewalRetryAt()).isEqualTo(attempt == 3 ? null : runDay.plusDays(1));
            assertThat(subscription.getStatus()).isEqualTo(SubscriptionStatus.ACTIVE);
            assertThat(subscription.getStartedAt()).isEqualTo(due.minusMonths(1));
            assertThat(subscription.getExpiresAt()).isEqualTo(graceEndsAt);
            assertThat(paymentOrderRepository.count()).isEqualTo(1);
            assertThat(subscriptionPaymentRepository.count()).isZero();
            assertThat(service.processDueRenewals(runDay))
                    .isEqualTo(new RecurringRenewalService.RenewalRunResult(0, 0, 0, 0));
            assertThat(recurringPaymentProvider.calls()).hasSize(attempt);
        }

        assertThat(attempts).extracting(PaymentOrder::getId).containsOnly(attempts.get(0).getId());
        assertThat(attempts).extracting(PaymentOrder::getOrderId).containsOnly(attempts.get(0).getOrderId());
        assertThat(attempts).extracting(PaymentOrder::getProviderIdempotencyKey).doesNotHaveDuplicates();
        assertThat(userSubscriptionRepository.findActiveByUser(fixture.user(), graceEndsAt.minusDays(1))).isPresent();
        assertThat(userSubscriptionRepository.findActiveByUser(fixture.user(), graceEndsAt)).isPresent();
        assertThat(userSubscriptionRepository.findActiveByUser(fixture.user(), graceEndsAt.plusDays(1))).isEmpty();

        for (LocalDate later : List.of(graceEndsAt, graceEndsAt.plusDays(1), due.plusMonths(1))) {
            assertThat(service.processDueRenewals(later))
                    .isEqualTo(new RecurringRenewalService.RenewalRunResult(0, 0, 0, 0));
        }
        entityManager.clear();
        assertThat(renewalOrderFor(fixture.agreementID()).getProviderAttempt()).isEqualTo(3);
        assertThat(billingAgreementRepository.findById(fixture.agreementID()).orElseThrow().getStatus())
                .isEqualTo(BillingAgreementStatus.SUSPENDED);
        assertThat(paymentOrderRepository.count()).isEqualTo(1);
        assertThat(subscriptionPaymentRepository.count()).isZero();
        assertThat(recurringPaymentProvider.calls()).containsExactly("charge", "charge", "charge");
        verify(billingKeyCrypto, times(3)).decrypt("encrypted-key");
        assertThat(notices.stream(BillingMailEvent.class).toList()).extracting(BillingMailEvent::kind)
                .containsExactly(BillingMailEvent.Kind.RENEWAL_FAILED, BillingMailEvent.Kind.SUBSCRIPTION_STOPPED);
        verifyNoInteractions(emailService);
        verifyNoInteractions(paymentReceiptEvidenceService);
    }

    @Test
    @DisplayName("terminal renewal permits downloads through grace end and preserves license records after access ends")
    void terminalRenewalGraceBoundaryControlsDownloadsAndPreservesLicenses() {
        LocalDate due = LocalDate.of(2026, 9, 8);
        LocalDate graceEndsAt = due.plusDays(3);
        Fixture fixture = persistRenewalFixture("download-grace", due);
        given(billingKeyCrypto.decrypt("encrypted-key")).willReturn("billing_raw_key");
        recurringPaymentProvider.chargeResult(BillingChargeResult.failure("DECLINED", "Renewal declined."));
        for (int day = 0; day < 3; day++) {
            assertThat(service.processDueRenewals(due.plusDays(day)))
                    .isEqualTo(new RecurringRenewalService.RenewalRunResult(1, 0, 1, 0));
        }
        assertThat(billingAgreementRepository.findById(fixture.agreementID()).orElseThrow().getStatus())
                .isEqualTo(BillingAgreementStatus.SUSPENDED);
        assertThat(userSubscriptionRepository.findById(fixture.userSubscriptionID()).orElseThrow().getExpiresAt())
                .isEqualTo(graceEndsAt);

        Track beforeBoundary = persistDownloadTrack(fixture.user(), "before-boundary");
        Track onBoundary = persistDownloadTrack(fixture.user(), "on-boundary");
        Track unlicensed = persistDownloadTrack(fixture.user(), "unlicensed");
        CustomUserDetails userDetails = CustomUserDetails.builder()
                .id(fixture.user().getId()).role(UserRole.USER).build();
        Resource audio = new ByteArrayResource(new byte[] {1, 2, 3});
        given(storageService.loadAsResource(eq(StorageRoot.PUBLIC), anyString())).willReturn(audio);

        assertThat(downloadOn(beforeBoundary.getId(), userDetails, graceEndsAt.minusDays(1))).isSameAs(audio);
        assertThat(downloadOn(onBoundary.getId(), userDetails, graceEndsAt)).isSameAs(audio);
        entityManager.clear();
        assertThat(licenseRepository.findByUserAndTrack(fixture.user(), beforeBoundary)).isPresent();
        assertThat(licenseRepository.findByUserAndTrack(fixture.user(), onBoundary)).isPresent();
        assertThat(licenseRepository.count()).isEqualTo(2);
        assertThat(trackDownloadRepository.count()).isEqualTo(2);

        LocalDate expiredDay = graceEndsAt.plusDays(1);
        assertThatThrownBy(() -> downloadOn(unlicensed.getId(), userDetails, expiredDay))
                .isInstanceOfSatisfying(BusinessException.class,
                        exception -> assertThat(exception.getErrorCode())
                                .isEqualTo(BUSINESS_ERROR.NO_ACTIVE_SUBSCRIPTION));
        for (Track licensed : List.of(beforeBoundary, onBoundary)) {
            assertThatThrownBy(() -> downloadOn(licensed.getId(), userDetails, expiredDay))
                    .isInstanceOfSatisfying(BusinessException.class,
                            exception -> assertThat(exception.getErrorCode()).isEqualTo(BUSINESS_ERROR.NO_ACTIVE_SUBSCRIPTION));
            assertThat(licenseRepository.findByUserAndTrack(fixture.user(), licensed)).isPresent();
        }

        entityManager.clear();
        assertThat(licenseRepository.findByUserAndTrack(fixture.user(), unlicensed)).isEmpty();
        assertThat(licenseRepository.count()).isEqualTo(2);
        assertThat(trackDownloadRepository.count()).isEqualTo(2);
        assertThat(trackRepository.findById(beforeBoundary.getId()).orElseThrow().getDownloadCount()).isEqualTo(1);
        assertThat(trackRepository.findById(onBoundary.getId()).orElseThrow().getDownloadCount()).isEqualTo(1);
        assertThat(trackRepository.findById(unlicensed.getId()).orElseThrow().getDownloadCount()).isZero();
        verify(storageService).loadAsResource(StorageRoot.PUBLIC, beforeBoundary.getAudioFile());
        verify(storageService).loadAsResource(StorageRoot.PUBLIC, onBoundary.getAudioFile());
        verify(storageService, never()).loadAsResource(StorageRoot.PUBLIC, unlicensed.getAudioFile());
        assertThat(subscriptionPaymentRepository.count()).isZero();
        assertThat(recurringPaymentProvider.calls()).containsExactly("charge", "charge", "charge");
    }

    @Test
    @DisplayName("an ambiguous renewal is not selected for a later automatic charge")
    void ambiguousRenewalIsNotSelectedForLaterCharge() {
        LocalDate due = LocalDate.of(2026, 8, 17);
        Fixture fixture = persistRenewalFixture("ambiguous-retry", due);
        given(billingKeyCrypto.decrypt("encrypted-key")).willReturn("billing_raw_key");
        recurringPaymentProvider.chargeResults((BillingChargeResult) null);

        RecurringRenewalService.RenewalRunResult first = service.processDueRenewals(due);
        RecurringRenewalService.RenewalRunResult nextDay = service.processDueRenewals(due.plusDays(1));

        assertThat(first.failed()).isEqualTo(1);
        assertThat(nextDay).isEqualTo(new RecurringRenewalService.RenewalRunResult(0, 0, 0, 0));
        entityManager.clear();
        PaymentOrder pending = renewalOrderFor(fixture.agreementID());
        assertThat(pending.getStatus()).isEqualTo(PaymentOrderStatus.PENDING_PROVIDER_CONFIRMATION);
        assertThat(pending.getProviderAttempt()).isEqualTo(1);
        assertThat(notices.stream(BillingMailEvent.class)).isEmpty();
        assertThat(paymentOrderRepository.count()).isEqualTo(1);
        assertThat(recurringPaymentProvider.calls()).containsExactly("charge");
        assertThat(billingAgreementRepository.findById(fixture.agreementID()).orElseThrow().getNextBillingAt())
                .isEqualTo(due);
        assertThat(billingAgreementRepository.findById(fixture.agreementID()).orElseThrow().getRenewalRetryAt())
                .isNull();
    }

    @Test
    @DisplayName("an ambiguous next-day retry consumes the prior retry date and is not charged again")
    void ambiguousDeterministicRetryConsumesRetryDate() {
        LocalDate due = LocalDate.of(2026, 8, 17);
        Fixture fixture = persistRenewalFixture("ambiguous-day-two", due);
        given(billingKeyCrypto.decrypt("encrypted-key")).willReturn("billing_raw_key");
        recurringPaymentProvider.chargeResults(
                BillingChargeResult.failure("DECLINED", "First renewal attempt declined."),
                null);

        RecurringRenewalService.RenewalRunResult first = service.processDueRenewals(due);
        RecurringRenewalService.RenewalRunResult retry = service.processDueRenewals(due.plusDays(1));
        RecurringRenewalService.RenewalRunResult later = service.processDueRenewals(due.plusDays(2));

        assertThat(first.failed()).isEqualTo(1);
        assertThat(retry.failed()).isEqualTo(1);
        assertThat(later).isEqualTo(new RecurringRenewalService.RenewalRunResult(0, 0, 0, 0));
        entityManager.clear();
        PaymentOrder pending = renewalOrderFor(fixture.agreementID());
        BillingAgreement agreement = billingAgreementRepository.findById(fixture.agreementID()).orElseThrow();
        assertThat(pending.getStatus()).isEqualTo(PaymentOrderStatus.PENDING_PROVIDER_CONFIRMATION);
        assertThat(pending.getProviderAttempt()).isEqualTo(2);
        assertThat(agreement.getNextBillingAt()).isEqualTo(due);
        assertThat(agreement.getRenewalRetryAt()).isNull();
        assertThat(recurringPaymentProvider.calls()).containsExactly("charge", "charge");
    }

    @Test
    @DisplayName("null and blank-success provider results become pending and later agreements continue")
    void malformedProviderResultsBecomePendingAndBatchContinues() {
        LocalDate due = LocalDate.of(2026, 8, 17);
        Fixture nullResult = persistRenewalFixture("null-result", due);
        Fixture blankTransaction = persistRenewalFixture("blank-transaction", due);
        Fixture laterSuccess = persistRenewalFixture("later-success", due);
        given(billingKeyCrypto.decrypt("encrypted-key")).willReturn("billing_raw_key");
        recurringPaymentProvider.chargeResults(
                null,
                BillingChargeResult.success(" ", "CARD", "1234", "{\"paymentKey\":\"blank\"}"),
                BillingChargeResult.success("tx_later_success", "CARD", "1234", "{\"paymentKey\":\"later\"}"));

        RecurringRenewalService.RenewalRunResult result = service.processDueRenewals(due);

        assertThat(result.succeeded()).isEqualTo(1);
        assertThat(result.failed()).isEqualTo(2);
        entityManager.clear();

        assertThat(renewalOrderFor(nullResult.agreementID()).getStatus())
                .isEqualTo(PaymentOrderStatus.PENDING_PROVIDER_CONFIRMATION);
        assertThat(renewalOrderFor(blankTransaction.agreementID()).getStatus())
                .isEqualTo(PaymentOrderStatus.PENDING_PROVIDER_CONFIRMATION);
        assertThat(renewalOrderFor(laterSuccess.agreementID()).getStatus())
                .isEqualTo(PaymentOrderStatus.DONE);
        assertThat(subscriptionPaymentRepository.count()).isEqualTo(1);
        assertThat(subscriptionPaymentRepository.findByPaymentOrder(renewalOrderFor(laterSuccess.agreementID())))
                .isPresent();
    }

    private Resource downloadOn(Long trackID, CustomUserDetails userDetails, LocalDate date) {
        // Pin the scheduler and entitlement calendar reads used by the sales download path.
        try (MockedStatic<LocalDate> dates = mockStatic(LocalDate.class, CALLS_REAL_METHODS)) {
            dates.when(LocalDate::now).thenReturn(date);
            dates.when(() -> LocalDate.now(PilotAccess.SEOUL)).thenReturn(date);
            return downloadService.download(trackID, userDetails);
        }
    }

    private Track persistDownloadTrack(User user, String label) {
        return trackRepository.saveAndFlush(Track.builder()
                .user(user)
                .title(label)
                .bpm(120)
                .tonality("C")
                .audioFile("tracks/audio/" + label + ".mp3")
                .isActive(true)
                .build());
    }

    private Fixture persistRenewalFixture(String label, LocalDate due) {
        return persistRenewalFixture(label, due, BigDecimal.valueOf(9900));
    }

    private Fixture persistRenewalFixture(String label, LocalDate due, BigDecimal monthlyAmount) {
        recurringPaymentProvider.reset();
        User user = userRepository.saveAndFlush(User.builder()
                .nickname(label)
                .email(label + "@test.com")
                .password("pw")
                .userType(UserType.INDIVIDUAL)
                .role(UserRole.USER)
                .build());
        Subscription subscription = subscriptionRepository.saveAndFlush(Subscription.builder()
                .name("Basic " + label)
                .description("Renewal integration plan")
                .userType(UserType.INDIVIDUAL)
                .priceMonthly(monthlyAmount)
                .priceYearly(BigDecimal.valueOf(99000))
                .downloadPerDay(10)
                .maxWhitelistChannels(3)
                .maxPlaylists(5)
                .build());
        UserSubscription userSubscription = userSubscriptionRepository.saveAndFlush(UserSubscription.builder()
                .user(user)
                .subscription(subscription)
                .billingCycle(BillingCycle.MONTHLY)
                .status(SubscriptionStatus.ACTIVE)
                .startedAt(due.minusMonths(1))
                .expiresAt(due)
                .build());
        BillingAgreement agreement = BillingAgreement.builder()
                .user(user)
                .provider(PaymentProviderType.TOSS)
                .providerCustomerKey("customer-" + label)
                .build();
        agreement.activate("encrypted-key", "fingerprint", "CARD", "1234", due);
        billingAgreementRepository.saveAndFlush(agreement);
        return new Fixture(user, subscription, userSubscription, agreement);
    }

    private PaymentOrder renewalOrderFor(Long agreementID) {
        return paymentOrderRepository.findAll().stream()
                .filter(order -> order.getCommandKey() != null)
                .filter(order -> order.getCommandKey().startsWith("RENEWAL:" + agreementID + ":"))
                .filter(order -> order.getPurpose() == PaymentPurpose.RENEWAL)
                .max(Comparator.comparing(PaymentOrder::getId))
                .orElseThrow();
    }

    record Fixture(
            User user,
            Subscription subscription,
            UserSubscription userSubscription,
            BillingAgreement agreement) {

        Long agreementID() {
            return agreement.getId();
        }

        Long userSubscriptionID() {
            return userSubscription.getId();
        }
    }
}
