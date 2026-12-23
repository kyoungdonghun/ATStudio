package com.atstudio.atstudio.security;

import com.atstudio.atstudio.entity.*;
import com.atstudio.atstudio.entity.enums.*;
import com.atstudio.atstudio.repository.*;
import com.atstudio.atstudio.service.mail.AuthenticatedBillingRelay;
import com.atstudio.atstudio.service.mail.NcpMailTransport;
import com.atstudio.atstudio.service.payment.provider.recurring.TossBillingProvider;
import com.atstudio.atstudio.service.payment.provider.recurring.BillingChargeResult;
import com.atstudio.atstudio.service.payment.billing.BillingKeyCrypto;
import org.junit.jupiter.api.Timeout;
import org.junit.jupiter.api.io.TempDir;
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
        "spring.datasource.url=jdbc:h2:mem:heldSubscription;MODE=MySQL",
        "spring.jpa.hibernate.ddl-auto=create-drop", "spring.sql.init.mode=never",
        "spring.config.location=classpath:/application.yml",
        "app.listening.enabled=false", "app.bootstrap.test-users.enabled=false",
        "app.background-tasks.enabled=false", "app.audio.worker-enabled=false",
        "app.mail.transport=ncp", "app.mail.base-url=http://127.0.0.1:19458",
        "cors.allowed-origins=http://127.0.0.1:19458",
        "app.consent.policy.bind-at-signup=true", "app.consent.policy.terms-of-service-text=Local terms",
        "app.consent.policy.privacy-collection-and-use-text=Local privacy",
        "app.consent.policy.marketing-text=Local marketing", "logging.level.root=WARN"
})
@DirtiesContext(classMode = DirtiesContext.ClassMode.AFTER_EACH_TEST_METHOD)
class HeldSubscriptionTest {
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
    @Autowired BillingKeyCrypto crypto;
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
        when(provider.charge(any())).thenReturn(BillingChargeResult.success("simulated-58", "CARD", "1234", "{}"));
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
                .providerCustomerKey("synthetic-58").build();
        var key = crypto.encrypt("synthetic-58");
        agreement.activate(key.ciphertext(), key.fingerprint(), "CARD", "synthetic", today.plusDays(29));
        agreements.saveAndFlush(agreement);
        grants.saveAndFlush(UserSubscription.builder().user(member).subscription(plan)
                .billingCycle(BillingCycle.MONTHLY).status(SubscriptionStatus.ACTIVE)
                .startedAt(today.minusDays(1)).expiresAt(today.plusDays(29)).build());
        plans.saveAndFlush(Subscription.builder().name("DELUXE").userType(UserType.INDIVIDUAL)
                .priceMonthly(BigDecimal.valueOf(18900)).priceYearly(BigDecimal.valueOf(189000))
                .downloadPerDay(8).maxWhitelistChannels(2).build());
    }

    private void count(int expected, String from, Object... args) {
        assertThat(jdbc.queryForObject("select count(*) from " + from, Integer.class, args))
                .as(from).isEqualTo(expected);
    }

    @Value("${app.mail.billing.enabled:false}") boolean enabled;

    private void check(String stage) {
        boolean upgrade = !stage.equals("YEARLY");
        boolean corrected = stage.equals("SUCCEEDED");
        boolean cleared = stage.equals("UPGRADED") || corrected;
        count(1, "user_subscriptions where user_id=? and subscription_id=? and billing_cycle='MONTHLY' "
                + "and status=? and expires_at=? and " + (cleared
                ? "pending_subscription_id is null and pending_billing_cycle is null"
                : "pending_subscription_id=1 and pending_billing_cycle='YEARLY'"),
                member.getId(), upgrade ? 2 : 1, corrected ? "EXPIRED" : "ACTIVE", corrected ? today : today.plusDays(29));
        count(1, "billing_agreements where user_id=? and billing_key_ciphertext is not null and "
                + (corrected ? "status='CANCELLED' and cancelled_at is not null"
                : "status='ACTIVE' and cancelled_at is null and next_billing_at=?"),
                corrected ? new Object[]{member.getId()} : new Object[]{member.getId(), today.plusDays(29)});
        count(upgrade ? 1 : 0, "payment_orders");
        count(upgrade ? 1 : 0, "subscription_payments");
        count(upgrade ? 1 : 0, "subscription_payments where amount=8700 and payment_status='DONE' and subscription_id=2");
        verify(toss, times(upgrade ? 1 : 0)).charge(any());
        boolean request = List.of("REQUESTED", "APPROVED", "SUCCEEDED").contains(stage);
        count(request ? 1 : 0, "admin_subscription_corrections");
        if (request) {
            count(1, "admin_subscription_corrections where requested_by=? and user_id=? and status=? "
                    + "and reason_note='Synthetic adjustment' and clear_pending_change and cancel_billing_agreement "
                    + "and before_pending_billing_cycle='YEARLY' and before_status='ACTIVE' and target_status='EXPIRED' "
                    + "and before_billing_agreement_status='ACTIVE' and after_billing_agreement_status=?",
                    admin.getId(), member.getId(), stage, corrected ? "CANCELLED" : "ACTIVE");
            if (!stage.equals("REQUESTED")) count(1, "admin_subscription_corrections where approved_by=? and approved_at is not null", admin.getId());
            if (corrected) count(1, "admin_subscription_corrections where executed_by=? and executed_at is not null", admin.getId());
        }
        count(corrected ? 1 : 0, "admin_operation_audit_logs where action='USER_SUBSCRIPTION_CORRECTION'");
        if (corrected) {
            count(1, "admin_operation_audit_logs where actor_user_id=? and target_id=1 and outcome='SUCCEEDED' "
                    + "and before_state like '%YEARLY%' and after_state like '%EXPIRED%' and after_state like '%CANCELLED%'",
                    admin.getId());
        }
        count(corrected && enabled ? 1 : 0, "billing_mail_notices where event_key like '%admin-correction-1%' and status='PENDING'");
        System.out.println("DATABASE " + stage + " mail=" + enabled);
    }

    @org.junit.jupiter.api.Test
    @Timeout(180)
    void workflow() throws Exception {
        seed();
        var stages = List.of("YEARLY", "UPGRADED", "DOWNGRADE", "REQUESTED", "APPROVED", "SUCCEEDED");
        var node = new ProcessBuilder("node", "scripts/validation/held-subscription/screens.cjs")
                .redirectError(ProcessBuilder.Redirect.INHERIT).start();
        try (var out = new PrintWriter(node.getOutputStream(), true, StandardCharsets.UTF_8);
             var in = node.inputReader(StandardCharsets.UTF_8)) {
            out.println(port + " " + password + " " + today);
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
                    Set.of("getProviderType", "supportsPureDeterministicPrepare", "charge").contains(call.getMethod().getName()));
        } finally {
            // Closing stdin lets the browser child clean up after a failed database assertion.
            if (!node.waitFor(10, TimeUnit.SECONDS)) {
                node.descendants().forEach(ProcessHandle::destroyForcibly);
                node.destroyForcibly().waitFor();
            }
        }
    }
}

@org.springframework.test.context.TestPropertySource(properties = "app.mail.billing.enabled=true")
class HeldSubscriptionMailTest extends HeldSubscriptionTest {}
