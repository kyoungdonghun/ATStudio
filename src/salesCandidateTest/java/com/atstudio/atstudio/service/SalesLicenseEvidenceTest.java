package com.atstudio.atstudio.service;

import com.atstudio.atstudio.common.exception.BUSINESS_ERROR;
import com.atstudio.atstudio.common.exception.BusinessException;
import com.atstudio.atstudio.entity.*;
import com.atstudio.atstudio.entity.enums.BillingCycle;
import com.atstudio.atstudio.entity.enums.SubscriptionStatus;
import com.atstudio.atstudio.entity.enums.UserRole;
import com.atstudio.atstudio.entity.enums.UserType;
import com.atstudio.atstudio.entity.enums.WhitelistChannelStatus;
import com.atstudio.atstudio.config.WhitelistChannelProperties;
import com.atstudio.atstudio.config.WhitelistExportProperties;
import com.atstudio.atstudio.dto.whitelist.AdminWhitelistExportRequest;
import com.atstudio.atstudio.dto.whitelist.WhitelistChannelRequest;
import com.atstudio.atstudio.dto.payment.AdminPaymentEntitlementCorrectionApproveRequest;
import com.atstudio.atstudio.dto.payment.AdminPaymentEntitlementCorrectionExecuteRequest;
import com.atstudio.atstudio.dto.payment.AdminPaymentEntitlementCorrectionRequest;
import com.atstudio.atstudio.dto.playlist.PlaylistCreateRequest;
import com.atstudio.atstudio.repository.*;
import com.atstudio.atstudio.security.CustomUserDetails;
import com.atstudio.atstudio.service.storage.StorageRoot;
import com.atstudio.atstudio.service.storage.StorageService;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.ValueSource;
import org.springframework.core.io.ByteArrayResource;
import org.springframework.core.io.FileSystemResource;
import org.springframework.dao.DataIntegrityViolationException;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.jdbc.datasource.SingleConnectionDataSource;
import org.springframework.jdbc.datasource.init.ResourceDatabasePopulator;
import org.springframework.test.util.ReflectionTestUtils;

import java.time.LocalDate;
import java.math.BigDecimal;
import com.atstudio.atstudio.entity.enums.PaymentOrderStatus;
import com.atstudio.atstudio.entity.enums.PaymentPurpose;
import com.atstudio.atstudio.entity.enums.PaymentRefundStatus;
import com.atstudio.atstudio.entity.enums.PaymentRefundReasonCode;
import com.atstudio.atstudio.entity.enums.PaymentEntitlementCorrectionStatus;
import org.springframework.transaction.support.TransactionTemplate;
import org.springframework.jdbc.datasource.DataSourceTransactionManager;
import java.util.Optional;
import java.util.List;
import java.util.UUID;

import static org.junit.jupiter.api.Assertions.*;
import static org.mockito.Mockito.*;

class SalesLicenseEvidenceTest {
    private final LocalDate today = LocalDate.now(PilotAccess.SEOUL);
    private final User member = User.builder().id(1L).userType(UserType.BUSINESS).build();
    private final User admin = User.builder().id(9L).role(UserRole.ADMIN).build();
    private final Track track = Track.builder().id(2L).title("Original").audioFile("a.wav").isActive(true).build();
    private final License license = License.builder().user(member).track(track).id(5L).licenseCode("test").build();
    private final UserSubscription pass = UserSubscription.builder().id(4L).user(member)
            .billingCycle(BillingCycle.MONTHLY)
            .subscription(Subscription.builder().id(3L).build()).startedAt(today).expiresAt(today.plusMonths(1)).build();
    private final ByteArrayResource audio = new ByteArrayResource("abc".getBytes());
    private JdbcTemplate db;
    private SalesLicenseEvidence evidence;
    private final SingleConnectionDataSource ds =
            new SingleConnectionDataSource("jdbc:h2:mem:" + UUID.randomUUID() + ";MODE=MySQL", true);

    @AfterEach
    void close() {
        ds.destroy();
    }

    @BeforeEach
    void setup() {
        new ResourceDatabasePopulator(
                new FileSystemResource("src/salesCandidate/resources/sales-order-evidence.sql"),
                new FileSystemResource("src/salesCandidate/resources/sales-license-evidence.sql")).execute(ds);
        db = new JdbcTemplate(ds);
        db.execute("""
                CREATE TABLE payment_orders (order_id VARCHAR(100), user_id BIGINT, subscription_id BIGINT,
                  user_subscription_id BIGINT, status VARCHAR(20), purpose VARCHAR(20), amount INT,
                  currency VARCHAR(3), billing_cycle VARCHAR(20), id BIGINT AUTO_INCREMENT PRIMARY KEY)
                """);
        db.update("""
                INSERT INTO sales_recording VALUES
                (2, 0, 'ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad', 'KRABC2600001')
                """);
        db.execute("CREATE TABLE payment_refunds(id BIGINT, payment_order_id BIGINT, status VARCHAR(40),"
                + "reason_code VARCHAR(40),amount INT)");
        db.execute("CREATE TABLE payment_entitlement_corrections(id BIGINT,payment_refund_id BIGINT,status VARCHAR(40))");
        evidence = new SalesLicenseEvidence(db);
        period("A", today);
    }

    private void period(String id, LocalDate from) {
        db.update("""
                INSERT INTO sales_order_quote VALUES (?, ?, 1, 3, 'STANDARD', 'BUSINESS', 'own', 'r1', 't1',
                'p1', 100, 2, 1, 1, 'MONTHLY', 100, 'KRW', ?, 100, 'account', 'five', 'auto', ?, ?)
                """, id, id, from.plusMonths(1), from.atTime(1, 0), from.atStartOfDay());
        db.update("INSERT INTO sales_order_consent VALUES (?, ?, 31, TRUE)", id, from.atTime(0, 1));
        db.update("INSERT INTO sales_order_period VALUES (?, 4, ?, ?)", id, from, from.plusMonths(1));
        db.update("INSERT INTO payment_orders VALUES (?, 1, 3, 4, 'DONE', 'SUBSCRIBE', 100, 'KRW', 'MONTHLY', DEFAULT)", id);
        db.update("""
                INSERT INTO sales_payment_period SELECT order_id,'SUBSCRIBE',4,?,?,?,?,
                user_id,subscription_id,plan_name,user_type,rights_scope,rights_version,terms_version,
                price_version,monthly_list_price,download_per_day,billing_cycle,amount,currency
                FROM sales_order_quote WHERE order_id=?
                """, from, from.plusMonths(1), from.atStartOfDay(PilotAccess.SEOUL).toOffsetDateTime().toString(),
                from.atStartOfDay(), id);
        db.update("INSERT INTO sales_entitlement VALUES (?,4,?,?,?,NULL,FALSE)", id, from, from, from.plusMonths(1));
    }

    @Test
    void reusedSubscriptionIdMustMatchTheCurrentPeriod() {
        pass.startNewSubscription(pass.getSubscription(), BillingCycle.MONTHLY, today.minusDays(1), pass.getExpiresAt());
        assertThrows(BusinessException.class, () -> evidence.grant(member, pass, today));
    }

    @Test
    void adjustedEndDateRequiresSeparateReconciliation() {
        pass.adminUpdate(null, null, today.plusDays(1));
        assertThrows(BusinessException.class, () -> evidence.grant(member, pass, today));
    }

    @Test
    void changedCycleRequiresSeparateReconciliation() {
        pass.adminUpdate(null, BillingCycle.YEARLY, null);
        assertThrows(BusinessException.class, () -> evidence.grant(member, pass, today));
    }

    @ParameterizedTest
    @ValueSource(strings = {"RENEWAL", "UPGRADE"})
    void unsupportedOrderPurposesDoNotGrantDelivery(String purpose) {
        db.update("UPDATE payment_orders SET purpose=?", purpose);
        assertThrows(BusinessException.class, () -> evidence.grant(member, pass, today));
    }

    @Test
    void cancelledSubscriptionRemainsValidThroughItsEndDateButExpiredDoesNot() {
        pass.cancel();
        assertEquals(2, evidence.grant(member, pass, pass.getExpiresAt()).dailyLimit());
        pass.adminUpdate(SubscriptionStatus.EXPIRED, null, null);
        assertThrows(BusinessException.class, () -> evidence.grant(member, pass, today));
    }

    @Test
    void repeatDoesNotSilentlyUseChangedRightsForTheSameOrder() {
        var grant = evidence.grant(member, pass, today);
        evidence.record(license, grant, audio, false);
        db.update("UPDATE sales_order_quote SET rights_scope='new rights'");
        assertThrows(BusinessException.class, () -> evidence.record(license, evidence.grant(member, pass, today), audio, true));
        assertEquals("own", evidence.history(license).get(0).rightsScope());
    }

    @Test
    void anotherUsersSubscriptionCannotBeUsedAsAHandleForTheSameId() {
        ReflectionTestUtils.setField(pass, "user", User.builder().id(9L).build());
        assertThrows(BusinessException.class, () -> evidence.grant(member, pass, today));
    }

    private final class DownloadFixture {
        final UserRepository users = mock(UserRepository.class);
        final TrackRepository tracks = mock(TrackRepository.class);
        final UserSubscriptionRepository grants = mock(UserSubscriptionRepository.class);
        final LicenseRepository licenses = mock(LicenseRepository.class);
        final TrackDownloadRepository downloads = mock(TrackDownloadRepository.class);
        final StorageService files = mock(StorageService.class);
        final CustomUserDetails principal = mock(CustomUserDetails.class);
        final DownloadService service = new DownloadService(tracks, users, grants, downloads,
                mock(TrackTagRepository.class), licenses, files);

        DownloadFixture() {
            ReflectionTestUtils.setField(service, "evidence", evidence);
            when(principal.getId()).thenReturn(1L);
            when(users.findByIdForUpdate(1L)).thenReturn(Optional.of(member));
            when(tracks.findByIdForUpdate(2L)).thenReturn(Optional.of(track));
            when(tracks.incrementDownloadCountAtomically(2L)).thenReturn(1);
            when(grants.findActiveByUserForUpdate(member, today)).thenReturn(Optional.of(pass));
            when(licenses.findByUserAndTrack(member, track)).thenReturn(Optional.empty()).thenReturn(Optional.of(license));
            when(licenses.save(any())).thenReturn(license);
            when(files.loadAsResource(StorageRoot.PUBLIC, "a.wav")).thenReturn(audio);
        }
    }

    @Test
    void candidateAdminWithoutAPaidPeriodCannotFetchOriginalOrCreateALicense() {
        member.updateByAdmin(UserRole.ADMIN, true);
        var f = new DownloadFixture();
        when(f.grants.findActiveByUserForUpdate(member, today)).thenReturn(Optional.empty());
        assertThrows(BusinessException.class, () -> f.service.download(2L, f.principal));
        assertThrows(BusinessException.class, () -> f.service.download(2L, f.principal));
        verify(f.grants, times(2)).findActiveByUserForUpdate(member, today);
        verify(f.licenses, never()).save(any());
        verifyNoInteractions(f.downloads, f.files);
    }

    @Test
    void quotedQuotaDeniesNewTrackEvenIfCatalogNowAllowsMore() {
        ReflectionTestUtils.setField(pass.getSubscription(), "downloadPerDay", 99);
        var f = new DownloadFixture();
        when(f.downloads.countInPeriod(eq(member), any(), any())).thenReturn(2L);
        var failure = assertThrows(BusinessException.class, () -> f.service.download(2L, f.principal));
        assertEquals(BUSINESS_ERROR.DOWNLOAD_LIMIT_EXCEEDED, failure.getErrorCode());
        verify(f.licenses, never()).save(any());
        verify(f.downloads, never()).save(any());
        verifyNoInteractions(f.files);
    }

    @Test
    void replacementGenerationCannotBeSilentlyAttributedToAnExistingProof() {
        var grant = evidence.grant(member, pass, today);
        evidence.record(license, grant, audio, false);
        ReflectionTestUtils.setField(track, "audioGeneration", 1L);
        db.update("UPDATE sales_recording SET audio_generation=1");
        assertThrows(BusinessException.class, () -> evidence.record(license, grant, audio, true));
        assertEquals(0, evidence.history(license).get(0).audioGeneration());
    }

    @Test
    void downloadAndRepeatUseOneCodeAndOneQuota() {
        var f = new DownloadFixture();
        assertSame(audio, f.service.download(2L, f.principal));
        ReflectionTestUtils.setField(track, "title", "Renamed");
        assertSame(audio, f.service.download(2L, f.principal));
        assertEquals("Original", evidence.history(license).get(0).title());
        verify(f.licenses).save(any());
        verify(f.downloads).save(any());
        verify(f.tracks).incrementDownloadCountAtomically(2L);
        assertEquals(1, evidence.history(license).size());
        assertTrue(evidence.history(License.builder().id(5L).licenseCode("test").track(track)
                .user(User.builder().id(9L).build()).build()).isEmpty());
    }

    @ParameterizedTest
    @ValueSource(strings = {"quote_id=NULL", "ends_on=DATEADD('DAY',1,ends_on)"})
    void repeatRejectsChangedOriginalContractWithoutRefreshingEvidence(String change) {
        pass.cancel();
        var grant = evidence.grant(member, pass, today);
        evidence.record(license, grant, audio, false);
        var original = today.minusDays(1).atStartOfDay();
        db.update("UPDATE sales_license_period SET last_delivery_at=?, " + change, original);
        assertThrows(BusinessException.class, () -> evidence.record(license, grant, audio, true));
        assertEquals(original, db.queryForObject("SELECT last_delivery_at FROM sales_license_period",
                java.time.LocalDateTime.class));
    }

    @Test
    void repurchaseKeepsPreviousEvidenceWithoutFillingTheGapOrUsingAnotherQuota() {
        var start = today.minusMonths(2);
        period("prior", start);
        db.update("""
                INSERT INTO sales_license_period
                SELECT 5, 'test', 1, 2, 'prior', 'prior', 'STANDARD', 'BUSINESS', 'own', 'r1', 't1',
                       ?, ?, 'Prior title', isrc, audio_generation, audio_sha256, ?, ?
                FROM sales_recording
                """, start, start.plusMonths(1), start.atTime(1, 0), start.atTime(1, 0));
        var f = new DownloadFixture();
        when(f.licenses.findByUserAndTrack(member, track)).thenReturn(Optional.of(license));
        assertThrows(BusinessException.class, () -> evidence.grant(member, pass, today.minusDays(1)));
        assertSame(audio, f.service.download(2L, f.principal));
        var periods = evidence.history(license);
        assertEquals(2, periods.size());
        assertEquals("Original", periods.get(0).title());
        assertEquals(today, periods.get(0).startsOn());
        assertEquals("Prior title", periods.get(1).title());
        assertEquals(start.plusMonths(1), periods.get(1).endsOn());
        verify(f.licenses, never()).save(any());
        verifyNoInteractions(f.downloads);
        verify(f.tracks, never()).incrementDownloadCountAtomically(any());
    }

    @Test
    void historicalEvidenceCannotBeOverlaidWithASecondOrder() {
        evidence.record(license, evidence.grant(member, pass, today), audio, false);
        db.update("UPDATE payment_orders SET status='CANCELED'");
        period("B", today);
        var grant = evidence.grant(member, pass, today);
        assertThrows(BusinessException.class, () -> evidence.record(license, grant, audio, true));
        assertEquals(1, evidence.history(license).size());
        assertThrows(DataIntegrityViolationException.class,
                () -> db.update("DELETE FROM sales_order_period WHERE quote_id='A'"));
    }

    @Test
    void ownerAndAdminSeeExpiredEvidenceOnlyForTheCorrectMember() {
        evidence.record(license, evidence.grant(member, pass, today), audio, false);
        pass.expire();
        var f = new DownloadFixture();
        var licenses = new LicenseService(f.licenses, f.users);
        ReflectionTestUtils.setField(licenses, "evidence", evidence);
        when(f.licenses.findByIdAndUser_Id(5L, 1L)).thenReturn(Optional.of(license));
        assertEquals("A", licenses.getMyLicense(5L, f.principal).periods().get(0).orderId());
        assertEquals("A", licenses.getUserLicense(1L, 5L).periods().get(0).orderId());
        when(f.principal.getId()).thenReturn(9L);
        assertThrows(BusinessException.class, () -> licenses.getMyLicense(5L, f.principal));
        assertThrows(BusinessException.class, () -> licenses.getUserLicense(9L, 5L));
    }

    @Test
    void noLegacyOrChangedRecordingBackfill() {
        var grant = evidence.grant(member, pass, today);
        assertThrows(BusinessException.class, () -> evidence.record(license, grant, audio, true));
        assertThrows(BusinessException.class, () -> evidence.record(license, grant, new ByteArrayResource(new byte[]{1}), false));
        db.update("DELETE FROM sales_recording");
        assertThrows(BusinessException.class, () -> evidence.record(license, grant, audio, false));
        assertTrue(evidence.history(license).isEmpty());
    }

    @Test
    void rejectOtherOwnerMissingPeriodMismatchedChargeAndOverlappingGrants() {
        assertThrows(BusinessException.class, () -> evidence.grant(User.builder().id(9L).build(), pass, today));
        assertThrows(BusinessException.class, () -> evidence.grant(member, pass, today.minusDays(1)));
        assertThrows(BusinessException.class, () -> evidence.grant(member, pass, pass.getExpiresAt().plusDays(1)));
        db.update("UPDATE payment_orders SET amount=50");
        assertThrows(BusinessException.class, () -> evidence.grant(member, pass, today));
        db.update("UPDATE payment_orders SET amount=100");
        period("B", today);
        assertThrows(BusinessException.class, () -> evidence.grant(member, pass, today));
    }

    private PaymentOrder order(String id, PaymentPurpose purpose, int amount) {
        return PaymentOrder.builder().id(1L).orderId(id).purpose(purpose).user(member)
                .subscription(pass.getSubscription()).billingCycle(BillingCycle.MONTHLY)
                .status(PaymentOrderStatus.DONE).amount(BigDecimal.valueOf(amount)).build();
    }

    private void next(PaymentPurpose purpose, LocalDate effective, LocalDate approved, int amount) {
        db.update("""
                INSERT INTO sales_payment_period VALUES ('next',?,4,?,?,?,?,1,?,'DELUXE','BUSINESS',
                'new scope','r2','t2','p2',200,3,'MONTHLY',?,'KRW')
                """, purpose.name(), effective, pass.getExpiresAt(),
                amount == 0 ? null : approved.atStartOfDay(PilotAccess.SEOUL).toOffsetDateTime().toString(),
                approved.atStartOfDay(), pass.getSubscription().getId(), amount);
        db.update("INSERT INTO payment_orders VALUES ('next',1,?,4,'DONE',?,?,'KRW','MONTHLY',DEFAULT)",
                pass.getSubscription().getId(), purpose.name(), amount);
        db.update("""
                INSERT INTO sales_order_terms
                SELECT order_id,purpose,user_subscription_id,starts_on,user_id,subscription_id,plan_name,user_type,
                       rights_scope,rights_version,terms_version,price_version,monthly_list_price,
                       download_per_day,4,7,billing_cycle,amount,currency FROM sales_payment_period WHERE order_id='next'
                """);
        new SalesPeriodGrant(db).bind(order("next", purpose, amount), pass, effective, pass.getExpiresAt());
    }

    @ParameterizedTest
    @ValueSource(ints = {0, 100})
    void upgradeKeepsOriginalProofAndUsesNewScopeOnce(int amount) {
        var first = evidence.grant(member, pass, today);
        evidence.record(license, first, audio, false);
        pass.upgradeKeepingPeriod(Subscription.builder().id(6L).build(), null);
        next(PaymentPurpose.UPGRADE, today, today, amount);
        var grant = evidence.grant(member, pass, today);
        assertEquals("new scope", grant.terms().rightsScope());
        assertEquals(4, grant.maxWhitelistChannels());
        assertEquals(7, grant.maxPlaylists());
        assertNull(grant.quoteId());
        evidence.record(license, grant, audio, true);
        evidence.record(license, grant, audio, true);
        assertEquals(2, evidence.history(license).size());
        assertEquals(today, evidence.history(license).stream().filter(p -> p.orderId().equals("A"))
                .findFirst().orElseThrow().supersededAtKst().toLocalDate());
        assertEquals("own", evidence.history(license).stream().filter(p -> p.orderId().equals("A"))
                .findFirst().orElseThrow().rightsScope());
    }

    @ParameterizedTest
    @ValueSource(ints = {0, 3})
    void renewalHasNoOverlapOrRecoveryBackfill(int delay) {
        var due = pass.getExpiresAt();
        var paid = due.plusDays(delay);
        var periods = new SalesPeriodGrant(db);
        periods.check(pass);
        assertThrows(BusinessException.class, () -> evidence.grant(member, pass, due.plusDays(1)));
        pass.startNewSubscription(pass.getSubscription(), BillingCycle.MONTHLY, due, due.plusMonths(1));
        next(PaymentPurpose.RENEWAL, due, paid, 100);
        periods.check(pass);
        if (delay > 0) assertThrows(BusinessException.class, () -> evidence.grant(member, pass, paid.minusDays(1)));
        assertEquals(paid, evidence.grant(member, pass, paid).terms().startsOn());
        assertEquals(delay == 0 ? due.minusDays(1) : due, db.queryForObject(
                "SELECT valid_until FROM sales_entitlement WHERE order_id='A'", LocalDate.class));
    }

    private PaymentEntitlementCorrection correction(int amount, LocalDate end) {
        var order = order("A", PaymentPurpose.SUBSCRIBE, 100);
        var payment = SubscriptionPayment.builder().id(11L).paymentOrder(order).userSubscription(pass).user(member).build();
        var refund = PaymentRefund.builder().id(7L).paymentOrder(order).user(member).subscriptionPayment(payment)
                .status(PaymentRefundStatus.SUCCEEDED).reasonCode(PaymentRefundReasonCode.CUSTOMER_REQUEST)
                .amount(BigDecimal.valueOf(amount)).build();
        db.update("INSERT INTO payment_refunds VALUES (7,1,'SUCCEEDED','CUSTOMER_REQUEST',?)", amount);
        return PaymentEntitlementCorrection.builder().id(8L).paymentOrder(order).paymentRefund(refund)
                .user(member).userSubscription(pass).subscriptionPayment(payment)
                .approvedBy(admin).executedBy(admin).status(PaymentEntitlementCorrectionStatus.PROCESSING)
                .targetBillingCycle(BillingCycle.MONTHLY).targetSubscription(pass.getSubscription())
                .targetStatus(amount == 100 ? SubscriptionStatus.EXPIRED : SubscriptionStatus.CANCELLED)
                .targetExpiresAt(end).cancelBillingAgreement(true).clearPendingChange(true).build();
    }

    @Test
    void correctionFailureRollsBackOnlyDispositionAndDoesNotRefundAgain() {
        evidence.record(license, evidence.grant(member, pass, today), audio, false);
        var correction = correction(100, today);
        var periods = new SalesPeriodGrant(db);
        var tx = new TransactionTemplate(new DataSourceTransactionManager(db.getDataSource()));
        assertThrows(BusinessException.class, () -> evidence.grant(member, pass, today));
        assertThrows(IllegalStateException.class, () -> tx.executeWithoutResult(status -> {
            assertTrue(periods.apply(correction, pass));
            throw new IllegalStateException("simulate failed subscription write");
        }));
        assertFalse(evidence.history(license).get(0).revoked());
        assertThrows(BusinessException.class, () -> evidence.grant(member, pass, today));
        tx.executeWithoutResult(status -> assertTrue(periods.apply(correction, pass)));
        db.update("INSERT INTO payment_entitlement_corrections VALUES (8,7,'SUCCEEDED')");
        assertThrows(BusinessException.class, () -> periods.apply(correction, pass));
        assertTrue(evidence.history(license).get(0).revoked());
        assertThrows(BusinessException.class, () -> evidence.grant(member, pass, today));
        assertEquals(1, db.queryForObject("SELECT COUNT(*) FROM payment_refunds", Integer.class));
    }

    @Test
    void partialShorteningKeepsProofAndDeniesAfterApprovedEnd() {
        evidence.record(license, evidence.grant(member, pass, today), audio, false);
        var end = today.plusDays(1);
        var correction = correction(50, end);
        assertTrue(new SalesPeriodGrant(db).apply(correction, pass));
        db.update("INSERT INTO payment_entitlement_corrections VALUES (8,7,'SUCCEEDED')");
        pass.adminUpdate(SubscriptionStatus.CANCELLED, null, end);
        evidence.record(license, evidence.grant(member, pass, today), audio, true);
        assertEquals(end, evidence.history(license).get(0).validUntil());
        assertFalse(evidence.history(license).get(0).revoked());
        assertThrows(BusinessException.class, () -> evidence.grant(member, pass, end.plusDays(1)));
    }

    @Test
    void firstLicenseAfterShorteningStillShowsPaidAndEffectiveEndsSeparately() {
        var original = pass.getExpiresAt();
        var end = today.plusDays(1);
        assertTrue(new SalesPeriodGrant(db).apply(correction(50, end), pass));
        db.update("INSERT INTO payment_entitlement_corrections VALUES (8,7,'SUCCEEDED')");
        pass.adminUpdate(SubscriptionStatus.CANCELLED, null, end);
        evidence.record(license, evidence.grant(member, pass, today), audio, false);
        assertEquals(original, evidence.history(license).get(0).endsOn());
        assertEquals(end, evidence.history(license).get(0).validUntil());
    }

    @Test
    void correctionCannotShortenDelayedRenewalToBeforeItsFirstValidDay() {
        var due = today.minusDays(2);
        pass.startNewSubscription(pass.getSubscription(), BillingCycle.MONTHLY, due, due.plusMonths(1));
        var adjustment = correction(50, due);
        ReflectionTestUtils.setField(adjustment, "targetStatus", SubscriptionStatus.EXPIRED);
        ReflectionTestUtils.setField(adjustment.getPaymentOrder(), "purpose", PaymentPurpose.RENEWAL);
        db.update("UPDATE payment_orders SET purpose='RENEWAL'");
        db.update("UPDATE sales_payment_period SET starts_on=?,ends_on=?,purpose='RENEWAL'", due, pass.getExpiresAt());
        db.update("UPDATE sales_entitlement SET cycle_start=?,valid_until=?", due, pass.getExpiresAt());
        assertThrows(BusinessException.class, () -> new SalesPeriodGrant(db).apply(adjustment, pass));
        assertEquals(0, db.queryForObject("SELECT COUNT(*) FROM sales_entitlement_decision", Integer.class));
    }

    @Test
    void paidBusinessScopeIsNotGrantedToIndividualIdentity() {
        ReflectionTestUtils.setField(member, "userType", UserType.INDIVIDUAL);
        assertThrows(BusinessException.class, () -> evidence.grant(member, pass, today));
    }

    @Test
    void nonAdminCannotApplyPaidCorrection() {
        var adjustment = correction(100, today);
        ReflectionTestUtils.setField(adjustment, "executedBy", member);
        assertThrows(BusinessException.class, () -> new SalesPeriodGrant(db).apply(adjustment, pass));
    }

    @Test
    void nonAdminCannotRequestOrApprovePaidCorrection() {
        var f = new DownloadFixture();
        var records = mock(PaymentEntitlementCorrectionRepository.class);
        var refunds = mock(PaymentRefundRepository.class);
        var plans = mock(SubscriptionRepository.class);
        var service = new AdminPaymentEntitlementCorrectionService(records, refunds, mock(PaymentOrderRepository.class),
                plans, f.grants, mock(BillingAgreementRepository.class), f.users, mock(PaymentOperationAuditLogService.class), null);
        ReflectionTestUtils.setField(service, "periodCorrection", new SalesPeriodGrant(db));
        var adjustment = correction(100, today);
        ReflectionTestUtils.setField(adjustment, "status", PaymentEntitlementCorrectionStatus.REQUESTED);
        ReflectionTestUtils.setField(pass.getSubscription(), "userType", UserType.BUSINESS);
        when(f.users.findById(1L)).thenReturn(Optional.of(member));
        when(f.grants.findByIdForUpdate(4L)).thenReturn(Optional.of(pass));
        when(records.findByIdForUpdate(8L)).thenReturn(Optional.of(adjustment));
        when(refunds.findWithGraphById(7L)).thenReturn(Optional.of(adjustment.getPaymentRefund()));
        when(plans.findById(3L)).thenReturn(Optional.of(pass.getSubscription()));
        var request = new AdminPaymentEntitlementCorrectionRequest(7L, 3L, BillingCycle.MONTHLY,
                SubscriptionStatus.EXPIRED, today, true, true, "test");
        assertEquals(BUSINESS_ERROR.RESOURCE_NOT_ACCESS, assertThrows(BusinessException.class,
                () -> service.createCorrection(f.principal, request)).getErrorCode());
        verify(records, never()).save(any());
        assertEquals(BUSINESS_ERROR.RESOURCE_NOT_ACCESS, assertThrows(BusinessException.class,
                () -> service.approveCorrection(8L, f.principal,
                        new AdminPaymentEntitlementCorrectionApproveRequest("test"))).getErrorCode());
        assertEquals(PaymentEntitlementCorrectionStatus.REQUESTED, adjustment.getStatus());
    }

    private final class AccessFixture {
        final DownloadFixture f = new DownloadFixture();
        final PlaylistRepository playlists = mock(PlaylistRepository.class);
        final WhitelistChannelRepository channels = mock(WhitelistChannelRepository.class);
        final WhitelistExportBatchRepository batches = mock(WhitelistExportBatchRepository.class);
        final WhitelistChannel channel = WhitelistChannel.builder().id(14L).user(member).channelName("original").build();
        final CustomUserDetails actor = mock(CustomUserDetails.class);
        final UtilService util = new UtilService(f.users, f.grants, null, f.downloads, null, null, null);
        final PlaylistService library = new PlaylistService(playlists, mock(PlaylistTrackRepository.class),
                f.users, f.tracks, f.grants, null, null, mock(PilotAccess.class));
        final WhitelistChannelService whitelist = new WhitelistChannelService(channels, f.users, f.grants,
                new WhitelistChannelProperties());
        final AdminWhitelistChannelService operations = new AdminWhitelistChannelService(channels, batches,
                mock(WhitelistExportItemRepository.class), f.users, f.grants, new WhitelistExportProperties());

        AccessFixture() {
            for (Object service : List.of(util, library, whitelist, operations)) {
                ReflectionTestUtils.setField(service, "evidence", evidence);
            }
            when(actor.getId()).thenReturn(9L);
            when(f.users.findById(9L)).thenReturn(Optional.of(admin));
            when(f.users.findById(1L)).thenReturn(Optional.of(member));
            when(f.grants.findActiveByUser(member, today)).thenReturn(Optional.of(pass));
            when(channels.findByIdForUpdate(14L)).thenReturn(Optional.of(channel));
            when(channels.findById(14L)).thenReturn(Optional.of(channel));
            when(channels.findExportCandidates(any(), any(), any())).thenReturn(List.of(channel));
            when(channels.findAllByIdForUpdate(List.of(14L))).thenReturn(List.of(channel));
            when(batches.save(any())).thenAnswer(i -> i.getArgument(0));
            when(playlists.save(any())).thenAnswer(i -> i.getArgument(0));
            ReflectionTestUtils.setField(pass.getSubscription(), "downloadPerDay", -1);
            ReflectionTestUtils.setField(pass.getSubscription(), "maxWhitelistChannels", 25);
        }
    }

    @ParameterizedTest
    @ValueSource(strings = {"PROCESSING", "PENDING_PROVIDER_CONFIRMATION", "SUCCEEDED"})
    void heldPeriodDeniesNewUseAndAdminRegistrationButPreservesRemovalAndEvidence(String status) {
        var a = new AccessFixture();
        var principal = a.f.principal;
        a.f.service.download(2L, principal);
        db.update("INSERT INTO payment_refunds VALUES (7,1,?,'CUSTOMER_REQUEST',50)", status);
        db.update("INSERT INTO payment_entitlement_corrections VALUES (8,7,'SUCCEEDED')");
        assertEquals(0, a.util.getDownloadCount(principal).dailyLimit());
        assertThrows(BusinessException.class, () -> a.f.service.download(2L, principal));
        assertEquals(1, evidence.history(license).size());
        assertThrows(BusinessException.class, () -> a.library.getMyPlaylists(principal));
        assertThrows(BusinessException.class, () -> a.library.createPlaylist(new PlaylistCreateRequest(), null, principal));
        verifyNoInteractions(a.playlists);
        assertThrows(BusinessException.class, () -> a.whitelist.requestRegistration(principal, 14L));
        a.channel.requestRegistration();
        assertThrows(BusinessException.class, () -> a.whitelist.updateChannel(principal, 14L,
                new WhitelistChannelRequest("https://www.youtube.com/@example", "changed")));
        assertEquals("original", a.channel.getChannelName());
        assertThrows(BusinessException.class, () -> a.operations.updateStatus(14L, a.actor, WhitelistChannelStatus.REGISTERED, null));
        assertThrows(BusinessException.class, () -> a.operations.exportChannels(a.actor,
                new AdminWhitelistExportRequest(WhitelistChannelStatus.PENDING, null, null)));
        assertEquals(WhitelistChannelStatus.PENDING, a.channel.getStatus());
        verifyNoInteractions(a.batches);
        a.channel.markExported();
        a.whitelist.deleteChannel(principal, 14L);
        assertEquals(WhitelistChannelStatus.REMOVAL_REQUESTED, a.channel.getStatus());
        assertNotNull(a.operations.exportChannels(a.actor,
                new AdminWhitelistExportRequest(WhitelistChannelStatus.REMOVAL_REQUESTED, null, null)));
    }

    @Test
    void currentPaidLimitsApplyToReadsAndWritesEvenIfCatalogNowAllowsMore() {
        var a = new AccessFixture();
        var principal = a.f.principal;
        db.update("INSERT INTO payment_refunds VALUES (7,1,'APPROVED','CUSTOMER_REQUEST',50)");
        assertEquals(2, a.util.getDownloadCount(principal).dailyLimit());
        assertTrue(a.library.getMyPlaylists(principal).isEmpty());
        assertNotNull(a.library.createPlaylist(new PlaylistCreateRequest(), null, principal));
        when(a.playlists.countByUserAndIsActiveTrue(member)).thenReturn(1);
        assertEquals(BUSINESS_ERROR.PLAYLIST_LIMIT_EXCEEDED, assertThrows(BusinessException.class,
                () -> a.library.createPlaylist(new PlaylistCreateRequest(), null, principal)).getErrorCode());
        when(a.channels.countByUserAndStatusIn(eq(member), any())).thenReturn(1L);
        assertEquals(BUSINESS_ERROR.WHITELIST_CHANNEL_LIMIT_EXCEEDED, assertThrows(BusinessException.class,
                () -> a.whitelist.requestRegistration(principal, 14L)).getErrorCode());
        when(a.channels.countByUserAndStatusIn(eq(member), any())).thenReturn(0L);
        assertEquals(WhitelistChannelStatus.PENDING, a.whitelist.requestRegistration(principal, 14L).status());
        assertNotNull(a.operations.exportChannels(a.actor, new AdminWhitelistExportRequest(WhitelistChannelStatus.PENDING, null, null)));
        assertEquals(WhitelistChannelStatus.EXPORTED, a.channel.getStatus());
        assertEquals(WhitelistChannelStatus.REGISTERED,
                a.operations.updateStatus(14L, a.actor, WhitelistChannelStatus.REGISTERED, null).status());
    }

    @Test
    void repeatAdvancesDeliveryMarkerButNotFirstEvidence() {
        var grant = evidence.grant(member, pass, today);
        evidence.record(license, grant, audio, false);
        var original = evidence.history(license).get(0);
        db.update("UPDATE sales_license_period SET last_delivery_at=?", today.minusDays(1).atStartOfDay());
        evidence.record(license, grant, audio, true);
        assertEquals(original, evidence.history(license).get(0));
        assertFalse(db.queryForObject("SELECT last_delivery_at FROM sales_license_period",
                java.time.LocalDateTime.class).isBefore(original.recordedAt()));
    }

    @Test
    void elapsedPartialCancellationClosesOnlyAfterLockedPaidEvidenceMatches() {
        var start = today.minusDays(4);
        var end = start.plusMonths(1);
        var deadline = today.minusDays(1);
        pass.startNewSubscription(pass.getSubscription(), BillingCycle.MONTHLY, start, end);
        ReflectionTestUtils.setField(pass.getSubscription(), "userType", UserType.BUSINESS);
        db.update("UPDATE sales_payment_period SET starts_on=?,ends_on=?", start, end);
        db.update("UPDATE sales_entitlement SET cycle_start=?,valid_from=?,valid_until=?", start, start, end);
        var adjustment = correction(50, deadline);
        ReflectionTestUtils.setField(adjustment, "status", PaymentEntitlementCorrectionStatus.APPROVED);
        ReflectionTestUtils.setField(adjustment, "executedBy", null);
        ReflectionTestUtils.setField(adjustment, "beforeSubscription", pass.getSubscription());
        ReflectionTestUtils.setField(adjustment, "beforeStatus", pass.getStatus());
        ReflectionTestUtils.setField(adjustment, "beforeBillingCycle", pass.getBillingCycle());
        ReflectionTestUtils.setField(adjustment, "beforeExpiresAt", end);
        var periods = new SalesPeriodGrant(db);
        assertThrows(BusinessException.class, () -> periods.targetsCurrentPeriod(adjustment, pass));
        var approved = start.plusDays(1).atStartOfDay(PilotAccess.SEOUL)
                .withZoneSameInstant(java.time.ZoneId.systemDefault()).toLocalDateTime();
        ReflectionTestUtils.setField(adjustment, "approvedAt", approved);

        var grants = mock(UserSubscriptionRepository.class);
        var records = mock(PaymentEntitlementCorrectionRepository.class);
        var users = mock(UserRepository.class);
        var plans = mock(SubscriptionRepository.class);
        var audit = mock(PaymentOperationAuditLogService.class);
        var service = new AdminPaymentEntitlementCorrectionService(records, mock(PaymentRefundRepository.class),
                mock(PaymentOrderRepository.class), plans, grants, mock(BillingAgreementRepository.class),
                users, audit, null);
        ReflectionTestUtils.setField(service, "periodCorrection", periods);
        when(users.findByIdForUpdate(9L)).thenReturn(Optional.of(admin));
        when(grants.findByIdForUpdate(4L)).thenReturn(Optional.of(pass));
        when(records.findByIdForUpdate(8L)).thenReturn(Optional.of(adjustment));
        when(plans.findByIdForUpdate(3L)).thenReturn(Optional.of(pass.getSubscription()));
        var actor = CustomUserDetails.builder().id(9L).role(UserRole.ADMIN).build();
        var request = new AdminPaymentEntitlementCorrectionExecuteRequest("elapsed partial");
        var tx = new TransactionTemplate(new DataSourceTransactionManager(ds));

        db.update("UPDATE payment_refunds SET status='PENDING_PROVIDER_CONFIRMATION'");
        assertThrows(BusinessException.class, () -> tx.execute(status -> service.executeCorrection(8L, actor, request)));
        assertEquals(PaymentEntitlementCorrectionStatus.APPROVED, adjustment.getStatus());
        verifyNoInteractions(audit);
        db.update("UPDATE payment_refunds SET status='SUCCEEDED'");
        var result = tx.execute(status -> service.executeCorrection(8L, actor, request).getData());
        assertEquals(PaymentEntitlementCorrectionStatus.FAILED, result.status());
        assertEquals("TARGET_EXPIRY_ELAPSED", result.failureCode());
        assertEquals(end, pass.getExpiresAt());
        assertEquals(SubscriptionStatus.ACTIVE, pass.getStatus());
        assertEquals(0, db.queryForObject("SELECT COUNT(*) FROM sales_entitlement_decision", Integer.class));
        var replacement = new AdminPaymentEntitlementCorrectionRequest(7L, 3L, BillingCycle.MONTHLY,
                SubscriptionStatus.EXPIRED, deadline, true, true, "new review");
        assertNull(periods.invalidReason(adjustment.getPaymentRefund(), pass, replacement));
    }

    @Test
    void fullRefundWithPastExpiredTargetStillRecordsItsPaidDisposition() {
        var start = today.minusDays(4);
        var deadline = today.minusDays(1);
        pass.startNewSubscription(pass.getSubscription(), BillingCycle.MONTHLY, start, start.plusMonths(1));
        db.update("UPDATE sales_payment_period SET starts_on=?,ends_on=?", start, pass.getExpiresAt());
        db.update("UPDATE sales_entitlement SET cycle_start=?,valid_from=?,valid_until=?", start, start, pass.getExpiresAt());
        var adjustment = correction(100, deadline);
        assertTrue(new SalesPeriodGrant(db).apply(adjustment, pass));
        assertEquals(deadline, db.queryForObject(
                "SELECT valid_until FROM sales_entitlement_decision WHERE order_id='A' AND revoked=TRUE", LocalDate.class));
    }

    @Test
    void approvedOrderCheckRequiresConfirmedEvidenceAndWritesNoDecision() {
        var adjustment = correction(100, today);
        var periods = new SalesPeriodGrant(db);
        ReflectionTestUtils.setField(adjustment, "status", PaymentEntitlementCorrectionStatus.APPROVED);
        ReflectionTestUtils.setField(adjustment, "executedBy", null);
        ReflectionTestUtils.setField(pass.getSubscription(), "isActive", false);
        assertTrue(periods.targetsCurrentPeriod(adjustment, pass));
        db.update("UPDATE payment_refunds SET status='PENDING_PROVIDER_CONFIRMATION'");
        assertThrows(BusinessException.class, () -> periods.targetsCurrentPeriod(adjustment, pass));
        assertEquals(0, db.queryForObject("SELECT COUNT(*) FROM sales_entitlement_decision", Integer.class));
        assertFalse(db.queryForObject("SELECT revoked FROM sales_entitlement WHERE order_id='A'", Boolean.class));
    }

    @Test
    void historicalRefundCannotCancelCurrentSubscriptionOrBilling() {
        var correction = correction(100, today);
        var periods = new SalesPeriodGrant(db);
        var newStart = today.plusMonths(2);
        pass.startNewSubscription(pass.getSubscription(), BillingCycle.MONTHLY, newStart, newStart.plusMonths(1));
        period("new", newStart);
        assertThrows(BusinessException.class, () -> periods.apply(correction, pass));
        ReflectionTestUtils.setField(correction, "cancelBillingAgreement", false);
        ReflectionTestUtils.setField(correction, "clearPendingChange", false);
        ReflectionTestUtils.setField(correction, "status", PaymentEntitlementCorrectionStatus.APPROVED);
        assertFalse(periods.targetsCurrentPeriod(correction, pass));
        ReflectionTestUtils.setField(correction, "status", PaymentEntitlementCorrectionStatus.PROCESSING);
        assertFalse(periods.apply(correction, pass));
        assertEquals("new", evidence.grant(member, pass, newStart).orderId());
        assertEquals(SubscriptionStatus.ACTIVE, pass.getStatus());
    }

    @Test
    void duplicateChargeCannotBeUsedToRevokeAPaidPeriod() {
        var correction = correction(100, today);
        db.update("UPDATE payment_refunds SET reason_code='DUPLICATE_PAYMENT'");
        assertThrows(BusinessException.class, () -> new SalesPeriodGrant(db).apply(correction, pass));
        assertThrows(BusinessException.class, () -> evidence.grant(member, pass, today));
        db.update("INSERT INTO payment_orders VALUES ('duplicate',1,3,4,'DONE','SUBSCRIBE',100,'KRW','MONTHLY',DEFAULT)");
        db.update("UPDATE payment_refunds SET payment_order_id=2");
        assertEquals("A", evidence.grant(member, pass, today).orderId());
    }
}
