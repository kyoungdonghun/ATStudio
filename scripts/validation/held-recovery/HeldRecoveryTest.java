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
import java.nio.charset.StandardCharsets;
import java.nio.file.Path;
import java.time.LocalDateTime;
import java.util.*;
import java.util.concurrent.TimeUnit;

import static org.assertj.core.api.Assertions.assertThat;
import static org.mockito.Mockito.*;

/** A real HTTP server and database. Only outbound delivery and payment transports are inert. */
@SpringBootTest(webEnvironment = SpringBootTest.WebEnvironment.RANDOM_PORT, properties = {
        "server.address=127.0.0.1", "server.ssl.enabled=false",
        "spring.datasource.url=jdbc:h2:mem:heldRecovery;MODE=MySQL",
        "spring.jpa.hibernate.ddl-auto=create-drop", "spring.sql.init.mode=never",
        "spring.config.location=classpath:/application.yml",
        "app.listening.enabled=false", "app.bootstrap.test-users.enabled=false",
        "app.background-tasks.enabled=false", "app.audio.worker-enabled=false",
        "app.mail.transport=ncp", "app.mail.base-url=http://127.0.0.1:19453",
        "cors.allowed-origins=http://127.0.0.1:19453",
        "app.consent.policy.bind-at-signup=true", "app.consent.policy.terms-of-service-text=Local terms",
        "app.consent.policy.privacy-collection-and-use-text=Local privacy",
        "app.consent.policy.marketing-text=Local marketing", "logging.level.root=OFF",
        "logging.level.com.atstudio.atstudio.service.EmailService=INFO",
        "spring.main.banner-mode=off", "spring.jpa.show-sql=false", "app.mail.from=test@example.invalid"
})
class HeldRecoveryTest {
    @TempDir static Path storage;

    @DynamicPropertySource
    static void paths(DynamicPropertyRegistry properties) {
        properties.add("app.storage.public-path", () -> storage.resolve("public").toString());
        properties.add("app.storage.private-path", () -> storage.resolve("private").toString());
    }

    @Autowired UserRepository users;
    @Autowired EmailVerificationTokenRepository verification;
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
    private final List<String> links = new java.util.concurrent.CopyOnWriteArrayList<>();
    private volatile boolean unconfirmed;
    private String initialVerification;
    private String originalRefresh;
    private String reset;
    private String changedHash;

    private void seed() throws IOException {
        assertThat(users.count()).isZero();
        member = users.saveAndFlush(User.builder().nickname("member").email("member@example.invalid")
                .password(encoder.encode(password)).build());
        initialVerification = UUID.randomUUID().toString();
        verification.saveAndFlush(EmailVerificationToken.builder().user(member).token(initialVerification)
                .createdAt(LocalDateTime.now().minusMinutes(3)).expiresAt(LocalDateTime.now().plusHours(1)).build());

        when(mail.isEnabled()).thenReturn(true);
        // Capture only the app-generated anchor. Never send, print or persist the HTML.
        when(mail.submit(anyString(), anyString(), anyString(), anyString())).thenAnswer(call -> {
            assertThat(member.getEmail().equals(call.getArgument(1))).isTrue();
            String body = call.getArgument(3);
            var anchor = java.util.regex.Pattern.compile("href=\"([^\"]+)\"").matcher(body);
            assertThat(anchor.find()).isTrue();
            String lifetime = anchor.group(1).contains("/email-verify?") ? "24시간" : "1시간";
            assertThat(body.contains("이 링크는 " + lifetime + " 후 만료됩니다.")).isTrue();
            links.add(anchor.group(1));
            if (unconfirmed) throw new IOException("Submission unconfirmed");
            return new NcpMailTransport.Accepted("fixture");
        });
    }

    private void rows(int expected, String from, Object... args) {
        assertThat(jdbc.queryForObject("select count(*) from " + from, Integer.class, args))
                .as(from).isEqualTo(expected);
    }

    private String issued(String table, String path, int index) {
        rows(1, table);
        rows(1, table + " where user_id=? and used=false and expires_at>current_timestamp", member.getId());
        int hours = path.equals("email-verify") ? 24 : 1;
        rows(1, table + " where abs(datediff('SECOND',created_at,expires_at) - ?) <= 1", hours * 3600);
        String token = jdbc.queryForObject("select token from " + table, String.class);
        assertThat(links.size()).isEqualTo(index + 1);
        assertThat(links.get(index).equals("http://127.0.0.1:19453/" + path + "?token=" + token)).isTrue();
        return token;
    }

    private String check(String stage) {
        var user = users.findById(member.getId()).orElseThrow();
        boolean verified = !Set.of("ABSENT", "RESEND_UNCONFIRMED", "COOLDOWN", "RESENT").contains(stage);
        assertThat(user.isVerified()).isEqualTo(verified);
        rows(1, "email_verification_tokens");
        rows(1, "email_verification_tokens where used=? and user_id=?", verified, member.getId());
        if (stage.equals("SIGNED_IN")) {
            originalRefresh = user.getRefreshToken();
            assertThat(originalRefresh != null && !originalRefresh.isBlank()).isTrue();
        }
        if (stage.equals("CHANGED")) {
            changedHash = user.getPassword();
            assertThat(encoder.matches(next, changedHash)).isTrue();
            assertThat(encoder.matches(password, changedHash)).isFalse();
        }
        if (changedHash == null) {
            assertThat(member.getPassword().equals(user.getPassword())).isTrue();
            assertThat(Objects.equals(user.getRefreshToken(), originalRefresh)).isTrue();
        } else {
            assertThat(changedHash.equals(user.getPassword())).isTrue();
            if (stage.equals("NEW_LOGIN")) {
                assertThat(user.getRefreshToken() != null && !originalRefresh.equals(user.getRefreshToken())).isTrue();
            } else {
                assertThat(user.getRefreshToken() == null).isTrue();
            }
        }

        switch (stage) {
            case "ABSENT" -> {
                rows(1, "email_verification_tokens where token=?", initialVerification);
                assertThat(links.size()).isZero();
                unconfirmed = true;
            }
            case "RESEND_UNCONFIRMED", "COOLDOWN", "RESENT" -> {
                unconfirmed = false;
                // Ordinary mode replaces the previous link even if the transport lost its receipt.
                boolean accepted = stage.equals("RESENT");
                var token = issued("email_verification_tokens", "email-verify", accepted ? 1 : 0);
                assertThat(token.equals(initialVerification)).isFalse();
                if (accepted) {
                    assertThat(links.get(0).equals(links.get(1))).isFalse();
                    return links.get(1);
                }
                if (stage.equals("COOLDOWN")) {
                    // Only age the synthetic issuance time to pass the one-minute wait.
                    assertThat(jdbc.update("update email_verification_tokens set created_at=? where user_id=?",
                            LocalDateTime.now().minusMinutes(2), member.getId())).isOne();
                }
            }
            case "VERIFIED", "ALREADY_VERIFIED", "SIGNED_IN", "UNKNOWN" -> {
                rows(0, "password_reset_tokens");
                assertThat(links.size()).isEqualTo(2);
            }
            case "EXPIRY_SETUP", "REQUESTED", "RESET_UNCONFIRMED", "REPLACED" -> {
                int index = switch (stage) {
                    case "EXPIRY_SETUP" -> 2;
                    case "REQUESTED" -> 3;
                    case "RESET_UNCONFIRMED" -> 4;
                    default -> 5;
                };
                String token = issued("password_reset_tokens", "password-reset", index);
                assertThat(token.equals(reset)).isFalse();
                reset = token;
                unconfirmed = stage.equals("REQUESTED");
                if (stage.equals("RESET_UNCONFIRMED")) return "ok";
                if (stage.equals("EXPIRY_SETUP")) {
                    // Age only this synthetic row after confirming real issuance.
                    assertThat(jdbc.update("update password_reset_tokens set expires_at=? where user_id=?",
                            LocalDateTime.now().minusMinutes(1), member.getId())).isOne();
                }
                return links.get(index);
            }
            case "EXPIRED", "SUPERSEDED", "MISMATCH", "CHANGED", "REUSED", "OLD_LOGIN", "NEW_LOGIN" -> {
                assertThat(links.size()).isEqualTo(stage.equals("EXPIRED") ? 3 : 6);
                rows(1, "password_reset_tokens");
                rows(1, "password_reset_tokens where user_id=? and token=? and used=?",
                        member.getId(), reset, changedHash != null);
            }
            default -> throw new AssertionError("Unexpected stage");
        }
        return "ok";
    }

    @Test @Timeout(180)
    void workflow() throws Exception {
        seed();
        var stages = List.of("ABSENT", "RESEND_UNCONFIRMED", "COOLDOWN", "RESENT", "VERIFIED",
                "ALREADY_VERIFIED", "SIGNED_IN", "UNKNOWN", "EXPIRY_SETUP", "EXPIRED", "REQUESTED",
                "RESET_UNCONFIRMED", "REPLACED", "SUPERSEDED", "MISMATCH",
                "CHANGED", "REUSED", "OLD_LOGIN", "NEW_LOGIN");
        var node = new ProcessBuilder("node", "scripts/validation/held-recovery/screens.cjs")
                .redirectError(ProcessBuilder.Redirect.INHERIT).start();
        try (var out = new PrintWriter(node.getOutputStream(), true, StandardCharsets.UTF_8);
             var in = node.inputReader(StandardCharsets.UTF_8)) {
            out.println(port + " " + password + " " + next);
            for (var stage : stages) {
                String line;
                while ((line = in.readLine()) != null && line.matches("UI (Chrome [0-9.]+|(GET|POST) /api/auth/[a-z-]+ [0-9]{3})")) {
                    System.out.println(line);
                }
                assertThat(stage.equals(line)).as("Browser reached %s", stage).isTrue();
                out.println(check(stage));
                System.out.println("DATABASE " + stage);
            }
            assertThat(in.readLine() == null).isTrue();
            assertThat(node.waitFor()).isZero();
            assertThat(mockingDetails(smtp).getInvocations()).isEmpty();
            assertThat(mockingDetails(relay).getInvocations()).isEmpty();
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
