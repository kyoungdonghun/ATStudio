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
import java.nio.file.Files;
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
        "spring.datasource.url=jdbc:h2:mem:heldBrowser;MODE=MySQL",
        "spring.jpa.hibernate.ddl-auto=create-drop", "spring.sql.init.mode=never",
        "spring.config.location=classpath:/application.yml",
        "app.listening.enabled=false", "app.bootstrap.test-users.enabled=false",
        "app.background-tasks.enabled=false", "app.audio.worker-enabled=false",
        "app.mail.transport=ncp", "app.mail.base-url=http://127.0.0.1:19444",
        "cors.allowed-origins=http://127.0.0.1:19444",
        "app.consent.policy.bind-at-signup=true", "app.consent.policy.terms-of-service-text=Local terms",
        "app.consent.policy.privacy-collection-and-use-text=Local privacy",
        "app.consent.policy.marketing-text=Local marketing", "logging.level.root=WARN"
})
class HeldBrowserTest {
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
    private final String next = "Change9!" + UUID.randomUUID().toString().substring(0, 11);
    private User member;
    private User admin;
    private User business;
    private long pendingVersion;
    private Path submittedDocument;

    private User account(String name, UserRole role, UserType type) {
        return users.saveAndFlush(User.builder().nickname(name).role(role).userType(type)
                .email(name + "@example.invalid").isVerified(true).password(encoder.encode(password)).build());
    }

    private void seed() {
        assertThat(jdbc.queryForObject("select count(*) from users", Integer.class)).isZero();
        member = account("member", UserRole.USER, UserType.INDIVIDUAL);
        admin = account("operator", UserRole.ADMIN, UserType.INDIVIDUAL);
        business = account("business", UserRole.USER, UserType.BUSINESS);
        var plan = plans.saveAndFlush(Subscription.builder().name("STANDARD").userType(UserType.INDIVIDUAL)
                .priceMonthly(BigDecimal.valueOf(9900)).priceYearly(BigDecimal.valueOf(99000))
                .downloadPerDay(5).maxWhitelistChannels(1).build());
        var today = LocalDate.now();
        var grant = grants.saveAndFlush(UserSubscription.builder().user(member).subscription(plan)
                .billingCycle(BillingCycle.MONTHLY).status(SubscriptionStatus.ACTIVE)
                .startedAt(today.minusDays(1)).expiresAt(today.plusDays(29)).build());
        // Historical synthetic evidence only. No checkout, confirmation or refund execution.
        var order = PaymentOrder.builder().orderId("local-synthetic-44").user(member)
                .purpose(PaymentPurpose.SUBSCRIBE).provider(PaymentProviderType.TOSS).subscription(plan)
                .billingCycle(BillingCycle.MONTHLY).amount(plan.getPriceMonthly())
                .expiresAt(LocalDateTime.now().plusMinutes(10)).build();
        order.markDone("fixture-44", grant, "{}");
        orders.saveAndFlush(order);
        var payment = payments.saveAndFlush(SubscriptionPayment.builder().user(member).userSubscription(grant)
                .subscription(plan).paymentOrder(order).billingCycle(BillingCycle.MONTHLY)
                .provider(PaymentProviderType.TOSS).paymentStatus(PaymentStatus.DONE)
                .amount(plan.getPriceMonthly()).pgTransactionId("fixture-44").build());
        assertThat(payment.getId()).isEqualTo(1L);
    }

    private void count(int expected, String from, Object... args) {
        assertThat(jdbc.queryForObject("select count(*) from " + from, Integer.class, args))
                .as(from).isEqualTo(expected);
    }

    private void channel(String status) {
        count(1, "whitelist_channels");
        count(1, "whitelist_channels where user_id=? and status=? and channel_name='Synthetic44'",
                member.getId(), status);
    }

    private void export() {
        count(1, "whitelist_export_batches");
        count(1, "whitelist_export_items");
        count(1, "whitelist_export_items where channel_name_snapshot='Synthetic44' and user_email_snapshot=?",
                member.getEmail());
    }

    private void document(boolean revised) throws IOException {
        String name = revised ? "revision.pdf" : "synthetic.pdf";
        byte[] expected = ("%PDF-1.7\n% " + name + "\n1 0 obj\n<<>>\nendobj\n%%EOF\n")
                .getBytes(StandardCharsets.US_ASCII);
        count(1, "company_certification_documents");
        count(1, "company_certification_documents d join company_certifications c on d.certification_id=c.id "
                + "where c.user_id=? and d.original_filename=? and d.size_bytes=?", business.getId(), name, expected.length);
        String key = jdbc.queryForObject("select stored_path from company_certification_documents", String.class);
        Path root = storage.resolve("private").toRealPath();
        Path current = root.resolve(key).toRealPath();
        assertThat(current.startsWith(root.resolve("company-docs"))).isTrue();
        assertThat(Files.readAllBytes(current)).isEqualTo(expected);
        if (revised) {
            assertThat(current).isNotEqualTo(submittedDocument);
            assertThat(submittedDocument).doesNotExist();
        } else if (submittedDocument == null) {
            submittedDocument = current;
        } else {
            assertThat(current).isEqualTo(submittedDocument);
        }
    }

    private void check(String checkpoint) throws IOException {
        switch (checkpoint) {
            case "DENIED" -> count(0, "whitelist_channels");
            case "DRAFT" -> channel("DRAFT");
            case "PENDING" -> {
                channel("PENDING");
                pendingVersion = jdbc.queryForObject("select version from whitelist_channels", Long.class);
            }
            case "STALE" -> {
                channel("PENDING");
                count(1, "whitelist_channels where version=? and requested_at is not null", pendingVersion);
            }
            case "EXPORTED", "REDOWNLOADED" -> {
                channel("EXPORTED");
                export();
            }
            case "REGISTERED" -> {
                channel("REGISTERED");
                count(1, "whitelist_channels where processed_by=? and admin_note='Synthetic review'", admin.getId());
                export();
            }
            case "REMOVAL" -> channel("REMOVAL_REQUESTED");
            case "CANCELLED", "ARCHIVE" -> {
                channel("CANCELLED");
                export();
            }
            case "SETTINGS" -> count(1, "site_settings where setting_key='COMPANY_CERT_GUIDE' and setting_value='Synthetic guide'");
            case "OPTIN" -> count(1, "marketing_choices where user_id=? and allowed=true and source='PROFILE'", member.getId());
            case "OPTOUT" -> {
                count(2, "marketing_choices");
                count(1, "marketing_choices where user_id=? and allowed=false and source='PROFILE'", member.getId());
            }
            case "REFUND_REQUESTED" -> {
                count(1, "payment_refunds where status='REQUESTED' and requested_by=? and user_id=? and amount=9900",
                        admin.getId(), member.getId());
                count(1, "payment_operation_audit_logs where action='PAYMENT_REFUND_REQUESTED'");
            }
            case "REFUND_APPROVED", "APPROVAL_REJECTED" -> {
                count(1, "payment_refunds");
                count(1, "payment_refunds where status='APPROVED' and approved_by=? and executed_by is null and executed_at is null",
                        admin.getId());
                count(1, "payment_operation_audit_logs where action='PAYMENT_REFUND_APPROVED'");
                count(1, "subscription_payments where payment_status='DONE' and amount=9900");
            }
            case "APPLIED", "MISSING_REASON", "RESUBMITTED" -> {
                boolean revised = checkpoint.equals("RESUBMITTED");
                count(1, "company_certifications where user_id=? and status='PENDING'", business.getId());
                document(revised);
                count(revised ? 1 : 0, "company_certification_audit_logs");
            }
            case "REVISION", "CERTIFIED" -> {
                boolean approved = checkpoint.equals("CERTIFIED");
                document(approved);
                String status = approved ? "APPROVED" : "REVISION_REQUESTED";
                count(1, "company_certifications where user_id=? and status=? and admin_note='Synthetic review'",
                        business.getId(), status);
                count(1, "company_certification_audit_logs where actor_user_id=? and from_status='PENDING' and to_status=?",
                        admin.getId(), status);
                if (approved) count(1, "company_certifications where approved_at is not null and certification_code like 'BIZ-%'");
            }
            case "PASSWORD" -> {
                var saved = users.findById(member.getId()).orElseThrow();
                assertThat(encoder.matches(next, saved.getPassword())).isTrue();
                assertThat(encoder.matches(password, saved.getPassword())).isFalse();
                assertThat(saved.getRefreshToken()).isNull();
            }
            case "LOGIN" -> count(1, "users where id=? and refresh_token is not null", member.getId());
            case "MAIL_DRAFT", "DUPLICATE_DRAFT" -> {
                count(1, "mail_campaigns");
                count(1, "mail_campaigns where state='DRAFT' and kind='TERMS' and revision='wi048' and created_by=? "
                        + "and title='Synthetic terms' and notice_id is null and published_by is null "
                        + "and published_at is null and audience_fixed_at is null", admin.getId());
                count(0, "notices");
                count(0, "campaign_recipients");
            }
            default -> throw new AssertionError("Unexpected test checkpoint");
        }
        System.out.println("DATABASE " + checkpoint);
    }

    @Test @Timeout(180)
    void workflow() throws Exception {
        seed();
        var stages = List.of("DENIED", "DRAFT", "PENDING", "STALE", "EXPORTED", "REDOWNLOADED",
                "REGISTERED", "REMOVAL", "CANCELLED", "ARCHIVE", "SETTINGS", "OPTIN", "OPTOUT", "PASSWORD", "LOGIN",
                "REFUND_REQUESTED", "REFUND_APPROVED", "APPROVAL_REJECTED",
                "APPLIED", "MISSING_REASON", "REVISION", "RESUBMITTED", "CERTIFIED", "MAIL_DRAFT", "DUPLICATE_DRAFT");
        var node = new ProcessBuilder("node", "scripts/validation/held-browser/screens.cjs")
                .redirectError(ProcessBuilder.Redirect.INHERIT).start();
        try (var out = new PrintWriter(node.getOutputStream(), true, StandardCharsets.UTF_8);
             var in = node.inputReader(StandardCharsets.UTF_8)) {
            out.println(port + " " + password + " " + next);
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
