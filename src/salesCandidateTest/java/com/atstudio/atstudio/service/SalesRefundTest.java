package com.atstudio.atstudio.service;

import com.atstudio.atstudio.common.exception.BusinessException;
import com.atstudio.atstudio.config.JpaConfig;
import com.atstudio.atstudio.dto.payment.*;
import com.atstudio.atstudio.entity.*;
import com.atstudio.atstudio.entity.enums.*;
import com.atstudio.atstudio.repository.*;
import com.atstudio.atstudio.security.CustomUserDetails;
import com.atstudio.atstudio.service.payment.provider.refund.*;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.data.jpa.test.autoconfigure.DataJpaTest;
import org.springframework.boot.jdbc.test.autoconfigure.AutoConfigureTestDatabase;
import org.springframework.context.annotation.*;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.transaction.annotation.*;
import org.springframework.core.io.FileSystemResource;
import org.springframework.jdbc.datasource.init.ResourceDatabasePopulator;

import java.math.BigDecimal;
import java.time.*;
import java.util.concurrent.*;
import static org.assertj.core.api.Assertions.*;
import static org.mockito.Mockito.*;

@DataJpaTest
@AutoConfigureTestDatabase(replace = AutoConfigureTestDatabase.Replace.ANY)
@Import({JpaConfig.class, PaymentOperationAuditLogService.class, AdminPaymentRefundService.class,
        PaymentRefundTransactionService.class, SalesRefundTest.Config.class})
@Transactional(propagation = Propagation.NOT_SUPPORTED)
class SalesRefundTest {
    @org.springframework.boot.test.context.TestConfiguration
    static class Config {
        @Bean SalesRefundPolicy policy(JdbcTemplate db, SubscriptionPaymentRepository payments) {
            return new SalesRefundPolicy(db, payments);
        }
        @Bean PaymentRefundProvider provider() {
            return mock(PaymentRefundProvider.class);
        }
    }
    @Autowired JdbcTemplate db;
    @Autowired SalesRefundPolicy policy;
    @Autowired PaymentRefundProvider provider;
    @Autowired AdminPaymentRefundService service;
    @Autowired UserRepository userRepository;
    @Autowired SubscriptionRepository subscriptionRepository;
    @Autowired UserSubscriptionRepository userSubscriptionRepository;
    @Autowired BillingAgreementRepository billingAgreementRepository;
    @Autowired PaymentOrderRepository paymentOrderRepository;
    @Autowired SubscriptionPaymentRepository subscriptionPaymentRepository;

    @Test void annual() throws Exception {
        var ds = db.getDataSource();
        try (var c = ds.getConnection()) {
            assertThat(c.getMetaData().getURL()).startsWith("jdbc:h2:mem:");
        }
        db.execute("SET MODE MySQL");
        for (var file : new String[]{"sales-order-evidence", "sales-license-evidence", "sales-refund"}) {
            new ResourceDatabasePopulator(new FileSystemResource("src/salesCandidate/resources/" + file + ".sql"))
                    .execute(ds);
        }
        var paymentAmount = BigDecimal.valueOf(999000);
        User user = userRepository.saveAndFlush(User.builder()
                .nickname("refund-user")
                .email("refund-user@test.com")
                .password("pw")
                .userType(UserType.INDIVIDUAL)
                .role(UserRole.USER)
                .build());
        User admin = userRepository.saveAndFlush(User.builder()
                .nickname("refund-admin")
                .email("refund-admin@test.com")
                .password("pw")
                .userType(UserType.INDIVIDUAL)
                .role(UserRole.ADMIN)
                .build());
        Subscription subscription = subscriptionRepository.saveAndFlush(Subscription.builder()
                .name("Refund Plan")
                .description("Refund integration plan")
                .userType(UserType.INDIVIDUAL)
                .priceMonthly(paymentAmount)
                .priceYearly(BigDecimal.valueOf(99000))
                .downloadPerDay(10)
                .maxWhitelistChannels(3)
                .maxPlaylists(5)
                .build());
        UserSubscription userSubscription = userSubscriptionRepository.saveAndFlush(UserSubscription.builder()
                .user(user)
                .subscription(subscription)
                .billingCycle(BillingCycle.YEARLY)
                .status(SubscriptionStatus.ACTIVE)
                .startedAt(LocalDate.of(2024, 1, 31))
                .expiresAt(LocalDate.of(2025, 1, 31))
                .build());
        BillingAgreement agreement = BillingAgreement.builder()
                .user(user)
                .provider(PaymentProviderType.TOSS)
                .providerCustomerKey("refund-customer")
                .build();
        agreement.activate("encrypted-key", "fingerprint", "CARD", "1234", userSubscription.getExpiresAt());
        billingAgreementRepository.saveAndFlush(agreement);
        PaymentOrder order = PaymentOrder.builder()
                .orderId("ORDER-REFUND-WI018")
                .user(user)
                .purpose(PaymentPurpose.SUBSCRIBE)
                .provider(PaymentProviderType.TOSS)
                .status(PaymentOrderStatus.DONE)
                .subscription(subscription)
                .userSubscription(userSubscription)
                .billingAgreement(agreement)
                .billingCycle(BillingCycle.YEARLY)
                .amount(paymentAmount)
                .currency("KRW")
                .pgTransactionId("payment_key_wi018")
                .expiresAt(LocalDateTime.of(2026, 6, 1, 10, 0))
                .build();
        paymentOrderRepository.saveAndFlush(order);
        SubscriptionPayment payment = subscriptionPaymentRepository.saveAndFlush(SubscriptionPayment.builder()
                .user(user)
                .userSubscription(userSubscription)
                .subscription(subscription)
                .paymentOrder(order)
                .billingAgreement(agreement)
                .billingCycle(BillingCycle.YEARLY)
                .provider(PaymentProviderType.TOSS)
                .amount(paymentAmount)
                .paymentStatus(PaymentStatus.DONE)
                .pgTransactionId("payment_key_wi018")
                .build());
        var actor = CustomUserDetails.builder().id(admin.getId()).role(UserRole.ADMIN).build();
        var review = new AdminPaymentRefundCreateRequest.Review("R1", "E1",
                LocalDateTime.of(2024,5,1,12,0), BigDecimal.ZERO, true);
        var amount = BigDecimal.valueOf(699300);
        var request = new AdminPaymentRefundCreateRequest(payment.getId(), amount,
                PaymentRefundReasonCode.CUSTOMER_REQUEST, null, review);
        assertThatThrownBy(() -> policy.preview(payment.getId(), review)).isInstanceOf(BusinessException.class);
        db.update("""
                INSERT INTO sales_payment_period VALUES (?, 'SUBSCRIBE', ?, '2024-01-31', '2025-01-31',
                '2024-01-31T12:00:00+09:00',CURRENT_TIMESTAMP, ?, ?, 'Plan','INDIVIDUAL','scope',
                'r','t','v',99900,10,'YEARLY',999000,'KRW')
                """,order.getOrderId(),userSubscription.getId(),user.getId(),subscription.getId());
        db.update("INSERT INTO sales_entitlement VALUES (?,?,'2024-01-31','2024-01-31','2025-01-31',NULL,FALSE)",
                order.getOrderId(), userSubscription.getId());
        db.update("""
                INSERT INTO sales_order_quote SELECT 'refund-quote',order_id,user_id,subscription_id,plan_name,
                    user_type,rights_scope,rights_version,terms_version,price_version,monthly_list_price,
                    download_per_day,2,3,billing_cycle,amount,currency,ends_on,amount,'cancel','five','renewal',
                    '2024-01-31 12:05:00','2024-01-31 11:55:00' FROM sales_payment_period WHERE order_id=?
                """, order.getOrderId());
        db.update("INSERT INTO sales_order_consent VALUES ('refund-quote','2024-01-31 11:59:00',31,TRUE)");
        db.update("INSERT INTO sales_order_period VALUES ('refund-quote',?,'2024-01-31','2025-01-31')",
                userSubscription.getId());
        // The annual average does not match the list price the customer accepted.
        db.update("UPDATE sales_payment_period SET monthly_list_price=83250 WHERE order_id=?",order.getOrderId());
        assertThatThrownBy(() -> policy.preview(payment.getId(), review)).isInstanceOf(BusinessException.class);
        var drifted = new AdminPaymentRefundCreateRequest(payment.getId(),BigDecimal.valueOf(749250),
                request.reasonCode(),null,review);
        assertThatThrownBy(() -> service.createRefund(actor,drifted)).isInstanceOf(BusinessException.class);
        db.update("UPDATE sales_payment_period SET monthly_list_price=99900 WHERE order_id=?",order.getOrderId());
        db.update("UPDATE sales_order_consent SET accepted_at='2024-01-31 12:00:01' WHERE quote_id='refund-quote'");
        assertThatThrownBy(() -> policy.preview(payment.getId(), review)).isInstanceOf(BusinessException.class);
        db.update("UPDATE sales_order_consent SET accepted_at='2024-01-31 11:59:00' WHERE quote_id='refund-quote'");
        assertThatThrownBy(() -> policy.preview(payment.getId(), new AdminPaymentRefundCreateRequest.Review(
                "BEFORE","E",LocalDateTime.of(2024,1,31,11,59),BigDecimal.ZERO,true)))
                .isInstanceOf(BusinessException.class);
        verifySeparateDuplicate(payment, actor, review, userSubscription);
        assertThat(policy.preview(payment.getId(), review).amount()).isEqualByComparingTo(amount);
        var ordinary = CustomUserDetails.from(user);
        var stale = CustomUserDetails.builder().id(user.getId()).role(UserRole.ADMIN).build();
        assertThatThrownBy(() -> service.createRefund(null,request)).isInstanceOf(BusinessException.class);
        assertThatThrownBy(() -> service.createRefund(ordinary,request)).isInstanceOf(BusinessException.class);
        assertThatThrownBy(() -> service.createRefund(stale,request)).isInstanceOf(BusinessException.class);
        assertThatThrownBy(() -> service.createRefund(actor,new AdminPaymentRefundCreateRequest(
                payment.getId(),paymentAmount,PaymentRefundReasonCode.DUPLICATE_PAYMENT,"reviewed",
                new AdminPaymentRefundCreateRequest.Review("D1","E1", review.receivedKst(),null,true))))
                .isInstanceOf(BusinessException.class);
        assertThatThrownBy(() -> service.createRefund(actor,new AdminPaymentRefundCreateRequest(
                payment.getId(),BigDecimal.ONE,request.reasonCode(),null,review))).isInstanceOf(BusinessException.class);
        var changed = service.createRefund(actor,new AdminPaymentRefundCreateRequest(
                payment.getId(),amount,request.reasonCode(),null,new AdminPaymentRefundCreateRequest.Review(
                "CHANGED","E",review.receivedKst(),BigDecimal.ZERO,true))).getData().id();
        service.approveRefund(changed,actor,new AdminPaymentRefundApproveRequest("approved"));
        db.update("""
                INSERT INTO sales_payment_period VALUES ('UP','UPGRADE',?,'2025-01-31','2026-01-31',
                '2025-01-31T12:00:00+09:00',CURRENT_TIMESTAMP, ?, ?, 'Plan','INDIVIDUAL','scope',
                'r','t','v',99900,10,'YEARLY',0,'KRW')
                """, userSubscription.getId(),user.getId(),subscription.getId());
        db.update("INSERT INTO sales_entitlement VALUES ('UP',?,'2024-01-31','2025-01-31','2025-01-31',NULL,FALSE)",
                userSubscription.getId());
        var execute = new AdminPaymentRefundExecuteRequest("execute");
        assertThat(service.executeRefund(changed,actor,execute).getData().status()).isEqualTo(PaymentRefundStatus.FAILED);
        verify(provider,never()).cancelPayment(any());
        // Moving the upgrade to the adjacent renewal cycle must not affect this original term.
        db.update("UPDATE sales_entitlement SET cycle_start='2025-01-31',valid_until='2026-01-31' WHERE order_id='UP'");
        var first = service.createRefund(actor,request).getData().id();
        assertThatThrownBy(() -> service.approveRefund(first,stale,new AdminPaymentRefundApproveRequest("approved")))
                .isInstanceOf(BusinessException.class);
        service.approveRefund(first,actor,new AdminPaymentRefundApproveRequest("approved"));
        db.update("UPDATE users SET is_deleted=TRUE WHERE id=?",admin.getId());
        assertThatThrownBy(() -> service.executeRefund(first,actor,execute)).isInstanceOf(BusinessException.class);
        db.update("UPDATE users SET is_deleted=FALSE WHERE id=?",admin.getId());
        when(provider.getProviderType()).thenReturn(PaymentProviderType.TOSS);
        var executor = Executors.newSingleThreadExecutor();
        try (var inFlight = ds.getConnection()) {
            inFlight.setAutoCommit(false);
            try (var lock = inFlight.prepareStatement("SELECT id FROM user_subscriptions WHERE id=? FOR UPDATE")) {
                lock.setLong(1, userSubscription.getId());
                lock.executeQuery().close();
            }
            var started = new CountDownLatch(1);
            var refund = executor.submit(() -> {
                started.countDown();
                return service.executeRefund(first,actor,execute).getData();
            });
            assertThat(started.await(2,TimeUnit.SECONDS)).isTrue();
            assertThatThrownBy(() -> refund.get(250,TimeUnit.MILLISECONDS)).isInstanceOf(TimeoutException.class);
            var delivery = new JdbcTemplate(new org.springframework.jdbc.datasource.SingleConnectionDataSource(
                    inFlight, true));
            delivery.update("""
                INSERT INTO sales_license_period (license_id, license_code, user_id, track_id, order_id,
                  plan_name, user_type, rights_scope, rights_version, terms_version, starts_on, ends_on,
                  title, isrc, audio_generation, audio_sha256, recorded_at, last_delivery_at)
                VALUES (1,'code',?,1,?,'Plan','INDIVIDUAL','scope','r','t','2024-01-31','2025-01-31',
                  'title','KRABC2600001',1,'digest','2024-02-01','2024-05-02')
                """,user.getId(),order.getOrderId());
            inFlight.commit();
            assertThat(refund.get(5,TimeUnit.SECONDS).failureCode()).isEqualTo("REFUND_SUBSEQUENT_USE");
        } finally {
            executor.shutdownNow();
        }
        verify(provider,never()).cancelPayment(any());
        var next = new AdminPaymentRefundCreateRequest.Review("R2","E2",
                LocalDateTime.of(2024,5,3,12,0),BigDecimal.ZERO,true);
        var id = service.createRefund(actor,new AdminPaymentRefundCreateRequest(payment.getId(),amount,
                request.reasonCode(),null,next)).getData().id();
        assertThatThrownBy(() -> service.createRefund(actor,request)).isInstanceOf(BusinessException.class);
        policy.check(userSubscription);
        service.approveRefund(id,actor,new AdminPaymentRefundApproveRequest("approved"));
        when(provider.getProviderType()).thenReturn(PaymentProviderType.TOSS);
        when(provider.cancelPayment(any())).thenReturn(PaymentRefundProviderResult.pending("LOST","unknown",null),
                PaymentRefundProviderResult.failure("GET_FAILED","cannot establish outcome",null),
                PaymentRefundProviderResult.success("transaction",null));
        assertThat(service.executeRefund(id,actor,execute).getData().status())
                .isEqualTo(PaymentRefundStatus.PENDING_PROVIDER_CONFIRMATION);
        assertThatThrownBy(() -> policy.check(userSubscription)).isInstanceOf(BusinessException.class);
        assertThatThrownBy(() -> service.executeRefund(id,stale,execute)).isInstanceOf(BusinessException.class);
        db.update("UPDATE sales_refund_case SET balance_after=balance_after+1 WHERE refund_id=?",id);
        assertThat(service.executeRefund(id,actor,execute).getData().status())
                .isEqualTo(PaymentRefundStatus.PENDING_PROVIDER_CONFIRMATION);
        verify(provider,times(1)).cancelPayment(any());
        db.update("UPDATE sales_refund_case SET balance_after=balance_after-1 WHERE refund_id=?",id);
        assertThat(service.executeRefund(id,actor,execute).getData().status())
                .isEqualTo(PaymentRefundStatus.PENDING_PROVIDER_CONFIRMATION);
        assertThat(service.executeRefund(id,actor,execute).getData().status()).isEqualTo(PaymentRefundStatus.SUCCEEDED);
        var calls = org.mockito.ArgumentCaptor.forClass(PaymentRefundProviderCommand.class);
        verify(provider,times(3)).cancelPayment(calls.capture());
        assertThat(calls.getAllValues()).extracting(c -> c.verification().lookupOnly()).containsExactly(false,true,true);
        assertThatThrownBy(() -> service.executeRefund(id,actor,execute)).isInstanceOf(BusinessException.class);
        assertThatThrownBy(() -> policy.preview(payment.getId(),next)).isInstanceOf(BusinessException.class);
        assertThatThrownBy(() -> service.createRefund(actor,new AdminPaymentRefundCreateRequest(
                payment.getId(),BigDecimal.ONE,PaymentRefundReasonCode.PAYMENT_ERROR,"reviewed",
                new AdminPaymentRefundCreateRequest.Review("R3","E3",next.receivedKst(),null,true))))
                .isInstanceOf(BusinessException.class);
        assertThatThrownBy(() -> policy.check(userSubscription)).isInstanceOf(BusinessException.class);
        // Changing a reason code cannot release the hold on a real purchase.
        db.update("UPDATE payment_refunds SET reason_code='DUPLICATE_PAYMENT' WHERE id=?",id);
        assertThatThrownBy(() -> policy.check(userSubscription)).isInstanceOf(BusinessException.class);
    }

    private void verifySeparateDuplicate(SubscriptionPayment original, CustomUserDetails actor,
                                         AdminPaymentRefundCreateRequest.Review review, UserSubscription pass) {
        var order = paymentOrderRepository.saveAndFlush(PaymentOrder.builder()
                .orderId("EXTRA-CHARGE").user(original.getUser()).purpose(PaymentPurpose.SUBSCRIBE)
                .provider(PaymentProviderType.TOSS).status(PaymentOrderStatus.DONE)
                .subscription(original.getSubscription()).userSubscription(pass)
                .billingAgreement(original.getBillingAgreement()).billingCycle(BillingCycle.YEARLY)
                .amount(original.getAmount()).currency("KRW").pgTransactionId("separate-payment")
                .expiresAt(LocalDateTime.of(2026,6,1,10,0)).build());
        var extra = subscriptionPaymentRepository.saveAndFlush(SubscriptionPayment.builder()
                .user(original.getUser()).userSubscription(pass).subscription(original.getSubscription())
                .paymentOrder(order).billingAgreement(original.getBillingAgreement()).billingCycle(BillingCycle.YEARLY)
                .provider(PaymentProviderType.TOSS).amount(original.getAmount()).paymentStatus(PaymentStatus.DONE)
                .pgTransactionId(order.getPgTransactionId()).build());
        var id = service.createRefund(actor,new AdminPaymentRefundCreateRequest(extra.getId(),extra.getAmount(),
                PaymentRefundReasonCode.DUPLICATE_PAYMENT,"verified duplicate",
                new AdminPaymentRefundCreateRequest.Review("EXTRA","PROOF",review.receivedKst(),null,true))).getData().id();
        service.approveRefund(id,actor,new AdminPaymentRefundApproveRequest("approved"));
        when(provider.getProviderType()).thenReturn(PaymentProviderType.TOSS);
        when(provider.cancelPayment(any())).thenReturn(PaymentRefundProviderResult.success("extra-return",null));
        assertThat(service.executeRefund(id,actor,new AdminPaymentRefundExecuteRequest("duplicate")).getData().status())
                .isEqualTo(PaymentRefundStatus.SUCCEEDED);
        verify(provider).cancelPayment(argThat(c -> "separate-payment".equals(c.providerPaymentKey())));
        policy.check(pass);
        reset(provider);
    }
}
