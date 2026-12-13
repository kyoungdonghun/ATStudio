package com.atstudio.atstudio.service;

import com.atstudio.atstudio.config.B2TestRelease;
import com.atstudio.atstudio.config.ConsentPolicyProperties;
import com.atstudio.atstudio.config.PaymentProperties;
import com.atstudio.atstudio.entity.BillingMailNotice;
import com.atstudio.atstudio.entity.PaymentOrder;
import com.atstudio.atstudio.entity.User;
import com.atstudio.atstudio.entity.UserSubscription;
import com.atstudio.atstudio.repository.*;
import com.atstudio.atstudio.service.mail.*;
import com.atstudio.atstudio.service.payment.provider.recurring.PaymentStatusLookupProvider;
import org.junit.jupiter.api.*;
import org.mockito.MockedStatic;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.jdbc.datasource.DriverManagerDataSource;
import org.springframework.mail.javamail.JavaMailSender;
import org.springframework.test.util.ReflectionTestUtils;

import java.time.LocalDate;
import java.util.List;
import java.util.Optional;
import java.util.UUID;
import java.util.concurrent.*;

import static org.assertj.core.api.Assertions.assertThat;
import static org.mockito.Mockito.*;

class B2TrialWorkerTest {
    private final JdbcTemplate db = new JdbcTemplate(new DriverManagerDataSource(
            "jdbc:h2:mem:" + UUID.randomUUID() + ";MODE=MySQL;DB_CLOSE_DELAY=-1"));
    private final B2TrialWorkGate gate = new B2TrialWorkGate(db, true);
    private B2TrialService members;
    private MockedStatic<B2TestRelease> marker;

    @BeforeEach
    void setup() {
        marker = mockStatic(B2TestRelease.class);
        marker.when(B2TestRelease::packaged).thenReturn(true);
        db.execute("CREATE TABLE b2_trial_control(id int, closed_at timestamp)");
        db.execute("INSERT INTO b2_trial_control VALUES (1,null)");
        db.execute("CREATE TABLE users(id bigint, is_deleted boolean, is_verified boolean, role varchar(10))");
        db.execute("CREATE TABLE b2_trial_members(user_id bigint, closing_at timestamp, accepted_at timestamp, terms_version varchar(20), privacy_version varchar(20), source varchar(20), pilot_expires_at date)");
        db.execute("CREATE TABLE billing_agreements(id bigint, user_id bigint)");
        db.execute("CREATE TABLE payment_orders(id bigint, user_id bigint)");
        db.execute("INSERT INTO users SELECT X,false,true,'USER' FROM SYSTEM_RANGE(1,5)");
        db.execute("""
                INSERT INTO b2_trial_members VALUES
                    (1,null,current_timestamp,'v1','v1','SIGNUP',null),
                    (2,current_timestamp,current_timestamp,'v1','v1','SIGNUP',null),
                    (3,null,current_timestamp,'old','v1','SIGNUP',null),
                    (5,null,current_timestamp,'v1','v1','PILOT',date '2099-01-01')
                """);
        db.execute("INSERT INTO billing_agreements SELECT id,id FROM users");
        db.execute("ALTER TABLE b2_trial_members ADD COLUMN trial_key CHAR(36) DEFAULT RANDOM_UUID()");
        db.execute("INSERT INTO payment_orders SELECT id,id FROM users");
        var policies = mock(ConsentPolicyProperties.class);
        var document = new ConsentPolicyProperties.Document("v1", "local");
        when(policies.getSignupPolicies()).thenReturn(new ConsentPolicyProperties.SignupPolicies(document, document, document));
        members = new B2TrialService(db, policies, null, null, gate);
    }

    @AfterEach void close() {
        marker.close();
        db.execute("SHUTDOWN");
    }

    private <W extends B2TrialWorker> W bind(W worker) {
        worker.bindTrial(gate, members, db);
        return worker;
    }

    @Test
    void onlyCurrentMemberReachesRenewalAndReminderClaims() {
        var agreements = mock(BillingAgreementRepository.class);
        var commands = mock(PaymentCommandTransactionService.class);
        var notices = mock(RenewalNoticeService.class);
        var today = LocalDate.of(2026,12,12);
        var ids = List.of(1L,2L,3L,4L,5L);
        when(agreements.findDueRenewalCandidateIDs(any(), any(), any(), anyLong(), any())).thenReturn(ids);
        when(agreements.findReminderIds(any(), anyLong(), any())).thenReturn(ids);
        when(notices.reminderDueDate()).thenReturn(today);
        var skipped = mock(PaymentCommandTransactionService.RenewalClaim.class);
        when(skipped.action()).thenReturn(PaymentCommandTransactionService.RenewalAction.SKIPPED);
        when(commands.claimRenewal(eq(1L), eq(today), any())).thenReturn(skipped);
        var renewals = bind(new RecurringRenewalService(agreements,commands,null,null,List.of(),new PaymentProperties()));
        var reminders = bind(new RenewalNoticeScheduler(agreements, notices));
        renewals.processDueRenewals(today);
        reminders.captureUpcoming();
        verify(commands).claimRenewal(eq(1L), eq(today), any());
        verify(notices).capture(1L, today);
        verifyNoMoreInteractions(commands);
        verify(notices, times(1)).capture(anyLong(), any());
        db.execute("UPDATE b2_trial_control SET closed_at=current_timestamp");
        renewals.processDueRenewals(today);
        reminders.captureUpcoming();
        verifyNoMoreInteractions(commands);
        verify(notices, times(1)).capture(anyLong(), any());
    }

    @Test
    void closedOrderLookupsDoNotClaimOrCallProviderAndRestoreSuspensionBlocksAll() {
        var transactions = mock(PaymentReconciliationTransactionService.class);
        var provider = mock(PaymentStatusLookupProvider.class);
        var props = new PaymentProperties();
        props.getOperations().getReconciliation().setBatchSize(20);
        var jobs = bind(new PaymentReconciliationService(transactions,List.of(provider),null,null,props));
        var ids = List.of(1L,2L,3L,4L);
        when(transactions.findProviderCandidateIDs(any(), anyLong(), anyInt())).thenReturn(ids);
        when(transactions.findCompletedProviderCandidateIDs(any(), anyLong(), anyInt())).thenReturn(ids);
        jobs.reconcileProviderLedger();
        jobs.diagnoseProviderLedger();
        verify(transactions).claimProviderLookup(eq(1L), any());
        verify(transactions).loadProviderLookup(eq(1L), any());
        verify(transactions,times(1)).claimProviderLookup(anyLong(),any());
        verify(transactions,times(1)).loadProviderLookup(anyLong(),any());
        verify(transactions,times(2)).loadCompletedProviderLookup(eq(1L), any());
        verify(transactions,times(2)).loadCompletedProviderLookup(anyLong(),any());
        gate.pause();
        jobs.reconcilePaymentLedgersOnSchedule();
        verify(transactions,times(1)).claimProviderLookup(anyLong(),any());
        verify(transactions,times(2)).loadCompletedProviderLookup(anyLong(),any());
        verifyNoInteractions(provider);
    }

    @Test
    void heldMembersDoNotExpireOrGeneratePriceNotices() {
        var subscriptions = mock(UserSubscriptionRepository.class);
        var orders = mock(PaymentOrderRepository.class);
        var order = mock(PaymentOrder.class);
        var sub = mock(UserSubscription.class);
        var owner = mock(User.class);
        when(owner.getId()).thenReturn(2L);
        when(order.getUser()).thenReturn(owner);
        when(sub.getUser()).thenReturn(owner);
        when(subscriptions.findExpired(any())).thenReturn(List.of(sub));
        when(orders.findByStatusInAndExpiresAtBefore(any(),any())).thenReturn(List.of(order));
        var scheduler = bind(new SubscriptionScheduler(subscriptions,null,orders,null,new PaymentProperties()));
        scheduler.processExpiredPaymentOrders();
        scheduler.processExpiredSubscriptions();
        verify(order,never()).markExpired();
        verify(sub,never()).expire();
        var changes = mock(SubscriptionPriceChangeRepository.class);
        var prices = bind(new PricingConsentService(null,null,null,changes,null,null));
        ReflectionTestUtils.setField(prices,"mailEnabled",true);
        prices.captureUpcoming();
        verify(changes).findByEffectiveOnBetween(any(), any());
        gate.pause();
        prices.captureUpcoming();
        verifyNoMoreInteractions(changes);
    }

    @Test
    void pendingBillingNoticeCannotReachTheRelay() {
        var notices = mock(BillingMailNoticeRepository.class);
        var owner = mock(User.class);
        when(owner.getEmail()).thenReturn("trial@example.invalid");
        when(owner.getId()).thenReturn(2L);
        var row = mock(BillingMailNotice.class);
        when(row.getOwner()).thenReturn(owner);
        when(row.getStatus()).thenReturn(BillingMailNotice.Status.PENDING);
        when(row.getKind()).thenReturn(BillingMailEvent.Kind.PAYMENT_SUCCEEDED);
        db.execute("CREATE TABLE billing_mail_notices(id bigint, user_id bigint, status varchar(20), kind varchar(50))");
        db.execute("INSERT INTO billing_mail_notices SELECT X,4,'PENDING','PAYMENT_SUCCEEDED' FROM SYSTEM_RANGE(1,35)");
        db.execute("INSERT INTO billing_mail_notices VALUES (36,2,'PENDING','PAYMENT_SUCCEEDED')");
        when(notices.lockById(36L)).thenReturn(Optional.of(row));
        var outbox = bind(new BillingMailOutbox(db,notices,null,null));
        assertThat(outbox.pendingTrialIds()).containsExactly(36L);
        var smtp = mock(JavaMailSender.class);
        var relay = mock(AuthenticatedBillingRelay.class);
        var dispatcher = bind(new BillingMailDispatcher(notices,outbox,smtp,relay,"localhost",
                "noreply@atmusic.co.kr","fixture.contact@gmail.com",true,true));
        dispatcher.dispatch();
        verify(row).changeStatus(BillingMailNotice.Status.SUPPRESSED);
        gate.pause();
        dispatcher.dispatch();
        verify(notices,times(1)).lockById(36L);
        verifyNoMoreInteractions(notices);
        verifyNoInteractions(smtp,relay);
    }

    @Test
    void neverReplayKeyDeletionAfterCommitOrOnSchedule() {
        var cleanup = mock(WithdrawalBillingCleanupService.class);
        var worker = new WithdrawalBillingCleanupCoordinator(cleanup);
        worker.cleanupAfterCommit(new WithdrawalBillingCleanupRequestedEvent(1L));
        assertThat(worker.retryFailedCleanups().candidates()).isZero();
        verifyNoInteractions(cleanup);
    }

    @Test
    void closureWaitsForInFlightHandoffThenNoLaterClaimCanStart() throws Exception {
        var worker = bind(new B2TrialWorker() {});
        ReflectionTestUtils.setField(gate, "exclusions", mock(B2TrialExclusions.class));
        var started = new CountDownLatch(1);
        var finish = new CountDownLatch(1);
        var attempts = new java.util.concurrent.atomic.AtomicInteger();
        var pool = Executors.newFixedThreadPool(2);
        try {
            var handoff = pool.submit(() -> worker.whileOpen(() -> {
                started.countDown();
                try { assertThat(finish.await(8,TimeUnit.SECONDS)).isTrue(); }
                catch (InterruptedException ex) { throw new AssertionError(ex); }
                attempts.incrementAndGet();
            }));
            assertThat(started.await(8,TimeUnit.SECONDS)).isTrue();
            var closure = pool.submit(() -> gate.exclusive(() -> {
                db.execute("UPDATE b2_trial_control SET closed_at=current_timestamp");
                return true;
            }));
            org.junit.jupiter.api.Assertions.assertThrows(TimeoutException.class,
                    () -> closure.get(100,TimeUnit.MILLISECONDS));
            finish.countDown();
            handoff.get(8,TimeUnit.SECONDS);
            assertThat(closure.get(8,TimeUnit.SECONDS)).isTrue();
            worker.whileOpen(attempts::incrementAndGet);
            assertThat(attempts.get()).isOne();
        } finally {
            finish.countDown();
            pool.shutdownNow();
        }
    }
}
