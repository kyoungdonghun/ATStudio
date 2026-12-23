package com.atstudio.atstudio.security;

import com.atstudio.atstudio.entity.*;
import com.atstudio.atstudio.entity.enums.*;
import com.atstudio.atstudio.repository.*;
import com.atstudio.atstudio.service.mail.AuthenticatedBillingRelay;
import com.atstudio.atstudio.service.mail.NcpMailTransport;
import com.atstudio.atstudio.service.payment.provider.recurring.TossBillingProvider;
import com.atstudio.atstudio.service.payment.provider.refund.PaymentRefundProviderResult;
import com.atstudio.atstudio.service.payment.provider.refund.PaymentRefundProviderCommand;
import org.junit.jupiter.api.Timeout;
import org.junit.jupiter.api.io.TempDir;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.ValueSource;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.mail.javamail.JavaMailSender;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.test.annotation.DirtiesContext;
import org.springframework.test.context.DynamicPropertyRegistry;
import org.springframework.test.context.DynamicPropertySource;
import org.springframework.test.context.bean.override.convention.TestBean;
import org.springframework.test.context.bean.override.mockito.MockitoBean;

import java.io.*;
import java.math.BigDecimal;
import java.nio.charset.StandardCharsets;
import java.nio.file.Path;
import java.time.LocalDate;
import java.time.LocalDateTime;
import java.util.*;
import java.util.concurrent.TimeUnit;

import static org.assertj.core.api.Assertions.assertThat;
import static org.mockito.Mockito.*;

/** A real HTTP server and database. Only outbound delivery and payment transports are inert. */
@SpringBootTest(webEnvironment = SpringBootTest.WebEnvironment.RANDOM_PORT, properties = {
        "server.address=127.0.0.1", "server.ssl.enabled=false",
        "spring.datasource.url=jdbc:h2:mem:heldRefund;MODE=MySQL",
        "spring.jpa.hibernate.ddl-auto=create-drop", "spring.sql.init.mode=never",
        "spring.config.location=classpath:/application.yml",
        "app.listening.enabled=false", "app.bootstrap.test-users.enabled=false",
        "app.background-tasks.enabled=false", "app.audio.worker-enabled=false",
        "app.mail.transport=ncp", "app.mail.base-url=http://127.0.0.1:19451",
        "cors.allowed-origins=http://127.0.0.1:19451",
        "app.consent.policy.bind-at-signup=true", "app.consent.policy.terms-of-service-text=Local terms",
        "app.consent.policy.privacy-collection-and-use-text=Local privacy",
        "app.consent.policy.marketing-text=Local marketing", "logging.level.root=WARN"
})
@DirtiesContext(classMode = DirtiesContext.ClassMode.AFTER_EACH_TEST_METHOD)
class HeldRefundTest {
    @TempDir static Path storage;

    @DynamicPropertySource
    static void paths(DynamicPropertyRegistry properties) {
        properties.add("app.storage.public-path", () -> storage.resolve("public").toString());
        properties.add("app.storage.private-path", () -> storage.resolve("private").toString());
    }

    @Autowired UserRepository users;
    @Autowired SubscriptionRepository plans;
    @Autowired UserSubscriptionRepository grants;
    @Autowired BillingAgreementRepository agreements;
    @Autowired PaymentOrderRepository orders;
    @Autowired SubscriptionPaymentRepository payments;
    @Autowired JdbcTemplate jdbc;
    @Autowired PasswordEncoder encoder;
    @Value("${local.server.port}") int port;
    @MockitoBean NcpMailTransport mail;
    @MockitoBean JavaMailSender smtp;
    @MockitoBean AuthenticatedBillingRelay relay;
    @TestBean TossBillingProvider toss;

    static TossBillingProvider toss() {
        var provider = mock(TossBillingProvider.class);
        when(provider.getProviderType()).thenReturn(PaymentProviderType.TOSS);
        when(provider.cancelPayment(any())).thenReturn(PaymentRefundProviderResult.success("simulated-51", "{}"));
        return provider;
    }

    private final String password = "Fixture9!" + UUID.randomUUID().toString().substring(0, 11);
    private final LocalDate today = LocalDate.now();
    private User member;
    private User admin;

    private User account(String name, UserRole role, UserType type) {
        return users.saveAndFlush(User.builder().nickname(name).role(role).userType(type)
                .email(name + "@example.invalid").isVerified(true).password(encoder.encode(password)).build());
    }

    private void seed() {
        assertThat(jdbc.queryForObject("select count(*) from users", Integer.class)).isZero();
        member = account("member", UserRole.USER, UserType.INDIVIDUAL);
        admin = account("operator", UserRole.ADMIN, UserType.INDIVIDUAL);
        var plan = plans.saveAndFlush(Subscription.builder().name("STANDARD").userType(UserType.INDIVIDUAL)
                .priceMonthly(BigDecimal.valueOf(9900)).priceYearly(BigDecimal.valueOf(99000))
                .downloadPerDay(5).maxWhitelistChannels(1).build());
        var agreement = BillingAgreement.builder().user(member).provider(PaymentProviderType.TOSS)
                .providerCustomerKey("synthetic-51").build();
        agreement.activate("inert", "synthetic", "CARD", "synthetic", today.plusDays(29));
        agreements.saveAndFlush(agreement);
        var grant = grants.saveAndFlush(UserSubscription.builder().user(member).subscription(plan)
                .billingCycle(BillingCycle.MONTHLY).status(SubscriptionStatus.ACTIVE)
                .pendingSubscription(plan).pendingBillingCycle(BillingCycle.YEARLY)
                .startedAt(today.minusDays(1)).expiresAt(today.plusDays(29)).build());
        // Simulate a completed order. The only refund transport is the test double.
        var order = PaymentOrder.builder().orderId("local-synthetic-51").user(member)
                .billingAgreement(agreement).purpose(PaymentPurpose.SUBSCRIBE).provider(PaymentProviderType.TOSS).subscription(plan)
                .billingCycle(BillingCycle.MONTHLY).amount(plan.getPriceMonthly())
                .expiresAt(LocalDateTime.now().plusMinutes(10)).build();
        order.markDone("fixture-51", grant, "{}");
        orders.saveAndFlush(order);
        var payment = payments.saveAndFlush(SubscriptionPayment.builder().user(member).userSubscription(grant)
                .subscription(plan).paymentOrder(order).billingCycle(BillingCycle.MONTHLY)
                .provider(PaymentProviderType.TOSS).paymentStatus(PaymentStatus.DONE)
                .amount(plan.getPriceMonthly()).pgTransactionId("fixture-51").build());
        assertThat(payment.getId()).isEqualTo(1L);
    }

    private void count(int expected, String from, Object... args) {
        assertThat(jdbc.queryForObject("select count(*) from " + from, Integer.class, args))
                .as(from).isEqualTo(expected);
    }

    private void check(String checkpoint, boolean invalidated) {
        int events = switch (checkpoint) {
            case "REFUND_REQUESTED" -> 1;
            case "REFUND_APPROVED", "REFUND_WRONG_PHRASE" -> 2;
            case "REFUNDED", "REFUND_STALE", "PENDING", "PENDING_READ", "PENDING_STALE",
                    "PENDING_RELOADED", "PENDING_NO_CORRECTION" -> 4;
            case "CORRECTION_REQUESTED", "DUPLICATE_REJECTED" -> 5;
            case "CORRECTION_APPROVED", "APPROVAL_REJECTED", "CORRECTION_WRONG_PHRASE" -> 6;
            case "INVALID_TARGET_FAILED" -> 7;
            case "CORRECTED", "CORRECTION_STALE", "RELOADED", "IDENTICAL_BLOCKED", "REPLACEMENT_REQUESTED" -> 8;
            case "REPLACEMENT_APPROVED" -> 9;
            default -> throw new AssertionError("Unexpected checkpoint");
        };
        boolean pending = checkpoint.startsWith("PENDING");
        var actions = List.of("REFUND_REQUESTED", "REFUND_APPROVED", "REFUND_PROCESSING",
                pending ? "REFUND_PENDING_PROVIDER_CONFIRMATION" : "REFUND_SUCCEEDED",
                "ENTITLEMENT_CORRECTION_REQUESTED", "ENTITLEMENT_CORRECTION_APPROVED",
                invalidated ? "ENTITLEMENT_CORRECTION_FAILED" : "ENTITLEMENT_CORRECTION_PROCESSING",
                invalidated ? "ENTITLEMENT_CORRECTION_REQUESTED" : "ENTITLEMENT_CORRECTION_SUCCEEDED",
                "ENTITLEMENT_CORRECTION_APPROVED");
        assertThat(jdbc.queryForList("select action from payment_operation_audit_logs order by id", String.class))
                .containsExactlyElementsOf(actions.stream().limit(events).map(action -> "PAYMENT_" + action).toList());

        count(1, "subscription_payments where id=1 and user_id=? and amount=9900 and payment_status='DONE'", member.getId());
        count(1, "payment_refunds");
        String status = switch (events) {
            case 1 -> "REQUESTED";
            case 2 -> "APPROVED";
            default -> pending ? "PENDING_PROVIDER_CONFIRMATION" : "SUCCEEDED";
        };
        count(1, "payment_refunds where id=1 and requested_by=? and user_id=? and amount=9900 and status=?",
                admin.getId(), member.getId(), status);
        if (events >= 2) count(1, "payment_refunds where approved_by=? and approved_at is not null", admin.getId());
        if (events >= 4) {
            if (pending) {
                count(1, "payment_refunds where executed_by=? and executed_at is null "
                        + "and provider_refund_transaction_id is null and failure_code='REFUND_PROVIDER_EXCEPTION' "
                        + "and processing_started_at is null", admin.getId());
            } else {
                count(1, "payment_refunds where executed_by=? and executed_at is not null "
                        + "and provider_refund_transaction_id='simulated-51'", admin.getId());
            }
            var captor = org.mockito.ArgumentCaptor.forClass(PaymentRefundProviderCommand.class);
            verify(toss, times(1)).cancelPayment(captor.capture());
            var command = captor.getValue();
            assertThat(command.orderId()).isEqualTo("local-synthetic-51");
            assertThat(command.providerPaymentKey()).isEqualTo("fixture-51");
            assertThat(command.amount()).isEqualByComparingTo("9900");
            count(1, "payment_refunds where idempotency_key=?", command.idempotencyKey());
        } else {
            verify(toss, never()).cancelPayment(any());
            count(1, "payment_refunds where executed_by is null and executed_at is null");
        }

        boolean corrected = events == 8 && !invalidated;
        boolean replacement = invalidated && events >= 8;
        count(replacement ? 2 : events >= 5 ? 1 : 0, "payment_entitlement_corrections");
        if (events >= 5) {
            count(1, "payment_entitlement_corrections where id=1 and payment_refund_id=1 and subscription_payment_id=1 "
                    + "and user_id=? and requested_by=? and reason_note='Synthetic adjustment' "
                    + "and before_status='ACTIVE' and before_expires_at=? and before_pending_billing_cycle='YEARLY' "
                    + "and target_status='EXPIRED' and target_expires_at=? and target_billing_cycle='MONTHLY' "
                    + "and clear_pending_change and cancel_billing_agreement and before_billing_agreement_status='ACTIVE' "
                    + "and target_subscription_id=? and after_billing_agreement_status=? and status=?",
                    member.getId(), admin.getId(), today.plusDays(29), today, invalidated ? 2 : 1,
                    corrected ? "CANCELLED" : "ACTIVE",
                    events == 5 ? "REQUESTED" : events == 6 ? "APPROVED" : corrected ? "SUCCEEDED" : "FAILED");
        }
        if (events >= 6) count(1, "payment_entitlement_corrections where id=1 and approved_by=? and approved_at is not null", admin.getId());
        if (invalidated && events >= 7) {
            count(1, "payment_entitlement_corrections where id=1 and failure_code='TARGET_PLAN_INACTIVE' "
                    + "and failure_message='Target subscription is inactive.' and executed_by is null and executed_at is null");
            count(1, "payment_operation_audit_logs where target_id=1 and actor_user_id=? and target_user_id=? "
                    + "and action='PAYMENT_ENTITLEMENT_CORRECTION_FAILED' and before_status='APPROVED' "
                    + "and after_status='FAILED' and note='TARGET_PLAN_INACTIVE'", admin.getId(), member.getId());
        }
        if (replacement) {
            count(1, "payment_entitlement_corrections where id=2 and payment_refund_id=1 and user_subscription_id=1 "
                    + "and target_subscription_id=1 and requested_by=? and executed_at is null and status=?",
                    admin.getId(), events == 8 ? "REQUESTED" : "APPROVED");
            if (events == 8) count(1, "payment_entitlement_corrections where id=2 and approved_by is null");
            else count(1, "payment_entitlement_corrections where id=2 and approved_by=? and approved_at is not null", admin.getId());
        }
        if (corrected) {
            count(1, "payment_entitlement_corrections where executed_by=? and executed_at is not null", admin.getId());
            count(1, "user_subscriptions where user_id=? and status='EXPIRED' and expires_at=? "
                    + "and pending_subscription_id is null and pending_billing_cycle is null", member.getId(), today);
            count(1, "billing_agreements where user_id=? and status='CANCELLED' and cancelled_at is not null "
                    + "and renewal_retry_at is null and billing_key_ciphertext is not null", member.getId());
        } else {
            count(1, "user_subscriptions where user_id=? and status='ACTIVE' and expires_at=? "
                    + "and pending_subscription_id=subscription_id and pending_billing_cycle='YEARLY'",
                    member.getId(), today.plusDays(29));
            count(1, "billing_agreements where user_id=? and status='ACTIVE' and cancelled_at is null "
                    + "and next_billing_at=?", member.getId(), today.plusDays(29));
        }
        System.out.println("DATABASE " + checkpoint);
    }

    @ParameterizedTest
    @ValueSource(strings = {"invalidated", "success", "pending"})
    @Timeout(180)
    void workflow(String scenario) throws Exception {
        seed();
        boolean invalidated = scenario.equals("invalidated");
        if (invalidated) {
            var target = plans.saveAndFlush(Subscription.builder().name("TEMPORARY").userType(UserType.INDIVIDUAL)
                    .priceMonthly(BigDecimal.valueOf(11000)).priceYearly(BigDecimal.valueOf(110000))
                    .downloadPerDay(5).maxWhitelistChannels(1).build());
            assertThat(target.getId()).isEqualTo(2L);
        }
        var stages = new ArrayList<>(List.of("REFUND_REQUESTED", "REFUND_APPROVED", "REFUND_WRONG_PHRASE"));
        if (scenario.equals("pending")) {
            doThrow(new IllegalStateException("synthetic timeout")).when(toss).cancelPayment(any());
            stages.addAll(List.of("PENDING", "PENDING_READ", "PENDING_STALE", "PENDING_RELOADED", "PENDING_NO_CORRECTION"));
        } else {
            stages.addAll(List.of("REFUNDED", "REFUND_STALE", "CORRECTION_REQUESTED"));
            stages.addAll(invalidated
                    ? List.of("CORRECTION_APPROVED", "INVALID_TARGET_FAILED", "REPLACEMENT_REQUESTED", "REPLACEMENT_APPROVED")
                    : List.of("DUPLICATE_REJECTED", "CORRECTION_APPROVED", "APPROVAL_REJECTED",
                            "CORRECTION_WRONG_PHRASE", "CORRECTED", "CORRECTION_STALE", "RELOADED", "IDENTICAL_BLOCKED"));
        }
        var node = new ProcessBuilder("node", "scripts/validation/held-refund/screens.cjs")
                .redirectError(ProcessBuilder.Redirect.INHERIT).start();
        try (var out = new PrintWriter(node.getOutputStream(), true, StandardCharsets.UTF_8);
             var in = node.inputReader(StandardCharsets.UTF_8)) {
            out.println(port + " " + password + " " + today + " " + scenario);
            for (var stage : stages) {
                String line;
                while ((line = in.readLine()) != null && line.startsWith("UI ")) System.out.println(line);
                assertThat(line).isEqualTo(stage);
                check(stage, invalidated);
                if (invalidated && stage.equals("CORRECTION_APPROVED")) {
                    assertThat(jdbc.update("update subscriptions set is_active=false where id=2 and is_active=true")).isOne();
                }
                out.println("ok");
            }
            assertThat(in.readLine()).isNull();
            assertThat(node.waitFor()).isZero();
            verifyNoInteractions(mail, smtp, relay);
            assertThat(mockingDetails(toss).getInvocations()).allMatch(call ->
                    Set.of("getProviderType", "supportsPureDeterministicPrepare", "cancelPayment").contains(call.getMethod().getName()));
        } finally {
            // Closing stdin lets the browser child clean up after a failed database assertion.
            if (!node.waitFor(10, TimeUnit.SECONDS)) {
                node.descendants().forEach(ProcessHandle::destroyForcibly);
                node.destroyForcibly().waitFor();
            }
        }
    }
}
