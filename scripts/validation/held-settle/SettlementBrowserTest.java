package com.atstudio.atstudio.security;

import com.atstudio.atstudio.entity.*;
import com.atstudio.atstudio.entity.enums.*;
import com.atstudio.atstudio.repository.*;
import com.atstudio.atstudio.service.mail.AuthenticatedBillingRelay;
import com.atstudio.atstudio.service.mail.NcpMailTransport;
import com.atstudio.atstudio.service.payment.provider.recurring.TossBillingProvider;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.Timeout;
import org.junit.jupiter.api.io.TempDir;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.mail.javamail.JavaMailSender;
import org.springframework.security.crypto.password.PasswordEncoder;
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
        "spring.datasource.url=jdbc:h2:mem:heldSettle;MODE=MySQL",
        "spring.jpa.hibernate.ddl-auto=create-drop", "spring.sql.init.mode=never",
        "spring.config.location=classpath:/application.yml",
        "app.listening.enabled=false", "app.bootstrap.test-users.enabled=false",
        "app.background-tasks.enabled=false", "app.audio.worker-enabled=false",
        "app.mail.transport=ncp", "app.mail.base-url=http://127.0.0.1:19452",
        "cors.allowed-origins=http://127.0.0.1:19452",
        "app.consent.policy.bind-at-signup=true", "app.consent.policy.terms-of-service-text=Local terms",
        "app.consent.policy.privacy-collection-and-use-text=Local privacy",
        "app.consent.policy.marketing-text=Local marketing", "logging.level.root=WARN"
})
class SettlementBrowserTest {
    @TempDir static Path storage;

    @DynamicPropertySource
    static void paths(DynamicPropertyRegistry properties) {
        properties.add("app.storage.public-path", () -> storage.resolve("public").toString());
        properties.add("app.storage.private-path", () -> storage.resolve("private").toString());
    }

    @Autowired UserRepository users;
    @Autowired SubscriptionRepository plans;
    @Autowired UserSubscriptionRepository grants;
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
        return provider;
    }

    private final String password = "Fixture9!" + UUID.randomUUID().toString().substring(0, 11);
    @Autowired PaymentReconciliationIncidentRepository incidents;
    private User admin;
    private final LocalDate today = LocalDate.now();

    private User account(String name, UserRole role, UserType type) {
        return users.saveAndFlush(User.builder().nickname(name).role(role).userType(type)
                .email(name + "@example.invalid").isVerified(true).password(encoder.encode(password)).build());
    }

    private void seed() {
        assertThat(jdbc.queryForObject("select count(*) from users", Integer.class)).isZero();
        var member = account("member", UserRole.USER, UserType.INDIVIDUAL);
        admin = account("operator", UserRole.ADMIN, UserType.INDIVIDUAL);
        var plan = plans.saveAndFlush(Subscription.builder().name("STANDARD").userType(UserType.INDIVIDUAL)
                .priceMonthly(BigDecimal.valueOf(9900)).priceYearly(BigDecimal.valueOf(99000))
                .downloadPerDay(5).maxWhitelistChannels(1).build());
        var grant = grants.saveAndFlush(UserSubscription.builder().user(member).subscription(plan)
                .billingCycle(BillingCycle.MONTHLY).status(SubscriptionStatus.ACTIVE)
                .startedAt(today.minusDays(1)).expiresAt(today.plusDays(29)).build());
        // Historical synthetic evidence only. No checkout, confirmation or refund execution.
        for (int id = 1; id <= 2; id++) {
            var order = PaymentOrder.builder().orderId("local52-" + id).user(member)
                    .purpose(PaymentPurpose.SUBSCRIBE).provider(PaymentProviderType.TOSS).subscription(plan)
                    .billingCycle(BillingCycle.MONTHLY).amount(plan.getPriceMonthly())
                    .expiresAt(LocalDateTime.now().plusMinutes(10)).build();
            order.markDone("fixture52-" + id, grant, "{}");
            orders.saveAndFlush(order);
            var payment = payments.saveAndFlush(SubscriptionPayment.builder().user(member).userSubscription(grant)
                    .subscription(plan).paymentOrder(order).billingCycle(BillingCycle.MONTHLY)
                    .provider(PaymentProviderType.TOSS).paymentStatus(PaymentStatus.DONE)
                    .amount(plan.getPriceMonthly()).pgTransactionId("fixture52-" + id).build());
            assertThat(payment.getId()).isEqualTo((long) id);
            LocalDateTime boundary = today.atStartOfDay();
            assertThat(jdbc.update("update subscription_payments set created_at=? where id=?",
                    id == 1 ? boundary.minusNanos(1_000) : boundary, id)).isOne();
            if (id == 2) {
                var now = LocalDateTime.now();
                incidents.saveAndFlush(PaymentReconciliationIncident.builder().dedupeKey("local52")
                        .issueType(PaymentReconciliationIssueType.AMOUNT_MISMATCH)
                        .severity(PaymentReconciliationIncidentSeverity.CRITICAL)
                        .paymentOrder(order).orderId(order.getOrderId()).user(member)
                        .provider(PaymentProviderType.TOSS).purpose(PaymentPurpose.SUBSCRIBE)
                        .localAmount(plan.getPriceMonthly()).providerAmount(BigDecimal.valueOf(8900))
                        .firstDetectedAt(now).lastDetectedAt(now).build());
            }
        }
        count(0, "payment_settlements");
        count(0, "payment_settlement_import_attempts");
        count(0, "payment_operation_audit_logs");
    }

    private void count(int expected, String from, Object... args) {
        assertThat(jdbc.queryForObject("select count(*) from " + from, Integer.class, args))
                .as(from).isEqualTo(expected);
    }

    private void check(String checkpoint) {
        boolean first = checkpoint.equals("CSV");
        boolean edited = Set.of("EDITED", "DENIED").contains(checkpoint);
        boolean resolved = edited || Set.of("RESOLVED", "STALE").contains(checkpoint);
        boolean recovered = resolved || checkpoint.equals("RECOVERED");
        boolean gap = recovered || Set.of("GAP", "REPEATED").contains(checkpoint);
        count(2, "subscription_payments");
        count(2, "subscription_payments where amount=9900 and payment_status='DONE'");
        count(first ? 1 : recovered ? 3 : 2, "payment_settlement_import_attempts");
        String attempted = "payment_settlement_import_attempts where actor_user_id=? and state='COMPLETED' "
                + "and length(key_digest)=64 and completed_at is not null and operator_note='Synthetic review' ";
        count(1, attempted + "and total_rows=2 and imported_rows=1 and duplicate_rows=0 and failed_rows=1", admin.getId());
        if (!first) {
            count(1, attempted + "and total_rows=1 and imported_rows=0 and duplicate_rows=1 and failed_rows=0",
                    admin.getId());
        }
        count(recovered ? 4 : gap ? 2 : 1, "payment_settlements");
        String settlement = "payment_settlements where gross_amount=9900 and net_settlement_amount=9900 "
                + "and reconciled_at is not null ";
        count(1, settlement + "and subscription_payment_id=1 and source='CSV_MANUAL' and status='MATCHED' "
                + "and order_id='alias52-1' and payment_order_id=1");
        count(edited ? 6 : resolved ? 5 : recovered ? 4 : gap ? 2 : 1, "payment_operation_audit_logs");
        String audit = "payment_operation_audit_logs where actor_user_id=? ";
        count(recovered ? 2 : 1, audit + "and action='PAYMENT_SETTLEMENT_IMPORTED' and subscription_payment_id=1 "
                + "and after_status='MATCHED'", admin.getId());
        if (gap) {
            count(1, settlement + "and subscription_payment_id=2 and source='SYSTEM_RECONCILIATION' "
                    + "and status='PROVIDER_SETTLEMENT_NOT_FOUND'");
            count(1, audit + "and action='PAYMENT_SETTLEMENT_RECONCILED' and subscription_payment_id=2 "
                    + "and after_status='PROVIDER_SETTLEMENT_NOT_FOUND'", admin.getId());
        }
        if (recovered) {
            count(1, attempted + "and total_rows=2 and imported_rows=2 and duplicate_rows=0 and failed_rows=0",
                    admin.getId());
            count(1, settlement + "and subscription_payment_id=1 and source='CSV_MANUAL' and status='MATCHED' "
                    + "and order_id='local52-1' and payment_order_id=1");
            count(1, settlement + "and subscription_payment_id=1 and source='CSV_MANUAL' and status='MISMATCHED' "
                    + "and mismatch_reason like 'provider_payment_key%' and mismatch_reason not like '%fixture52%'");
            count(1, audit + "and action='PAYMENT_SETTLEMENT_IMPORTED' and subscription_payment_id=1 "
                    + "and after_status='MISMATCHED'", admin.getId());
        }
        count(1, "payment_reconciliation_incidents");
        if (resolved) {
            count(1, "payment_reconciliation_incidents where id=1 and status='RESOLVED' "
                    + "and resolution_note=? and resolved_at is not null",
                    edited ? "Synthetic revised" : "Synthetic resolved");
            count(1, audit + "and action='RECONCILIATION_INCIDENT_STATUS_UPDATE' and reconciliation_incident_id=1 "
                    + "and before_status='OPEN' and after_status='RESOLVED' and note='Synthetic resolved'", admin.getId());
            if (edited) {
                count(1, audit + "and action='RECONCILIATION_INCIDENT_STATUS_UPDATE' and reconciliation_incident_id=1 "
                        + "and before_status='RESOLVED' and after_status='RESOLVED' and note='Synthetic revised'",
                        admin.getId());
            }
            if (checkpoint.equals("EDITED")) {
                // Simulate a revoked administrator while the edit form remains open.
                assertThat(jdbc.update("update users set role='USER' where id=? and role='ADMIN'", admin.getId()))
                        .isOne();
            } else if (checkpoint.equals("DENIED")) {
                count(1, "users where id=? and role='USER'", admin.getId());
            }
        } else {
            count(1, "payment_reconciliation_incidents where id=1 and status='OPEN' and resolved_at is null");
        }
        System.out.println("DATABASE " + checkpoint);
    }

    @Test @Timeout(180)
    void workflow() throws Exception {
        seed();
        var stages = List.of("CSV", "DUPLICATE", "INVALID_RANGE", "END_OF_DAY", "GAP", "REPEATED",
                "RECOVERED", "RESOLVED", "STALE", "EDITED", "DENIED");
        var node = new ProcessBuilder("node", "scripts/validation/held-settle/screens.cjs")
                .redirectError(ProcessBuilder.Redirect.INHERIT).start();
        try (var out = new PrintWriter(node.getOutputStream(), true, StandardCharsets.UTF_8);
             var in = node.inputReader(StandardCharsets.UTF_8)) {
            out.println(port + " " + password + " " + today.minusDays(1));
            for (var stage : stages) {
                String line;
                while ((line = in.readLine()) != null && line.startsWith("UI ")) System.out.println(line);
                assertThat(line).isEqualTo(stage);
                check(stage);
                out.println("ok");
            }
            assertThat(in.readLine()).isNull();
            assertThat(node.waitFor()).isZero();
            verifyNoInteractions(mail, smtp, relay);
            assertThat(mockingDetails(toss).getInvocations()).allMatch(call ->
                    Set.of("getProviderType", "supportsPureDeterministicPrepare").contains(call.getMethod().getName()));
        } finally {
            // Closing stdin lets the browser child clean up after a failed database assertion.
            if (!node.waitFor(10, TimeUnit.SECONDS)) {
                node.descendants().forEach(ProcessHandle::destroyForcibly);
                node.destroyForcibly().waitFor();
            }
        }
    }
}
