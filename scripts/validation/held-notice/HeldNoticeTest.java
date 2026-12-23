package com.atstudio.atstudio.service.campaign;

import com.atstudio.atstudio.service.mail.OperationalMailSender;

import com.atstudio.atstudio.entity.*;
import com.atstudio.atstudio.entity.enums.*;
import com.atstudio.atstudio.repository.*;
import com.atstudio.atstudio.service.mail.AuthenticatedBillingRelay;
import com.atstudio.atstudio.service.mail.NcpMailTransport;
import com.atstudio.atstudio.service.payment.provider.recurring.TossBillingProvider;
import jakarta.mail.Session;
import jakarta.mail.internet.InternetAddress;
import jakarta.mail.internet.MimeMessage;
import org.mockito.ArgumentCaptor;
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
        "app.mail.campaigns.dispatch-enabled=false", "app.mail.billing.contact-email=fixture.contact@gmail.com",
        "app.mail.transport=ncp", "app.mail.base-url=http://127.0.0.1:19559",
        "cors.allowed-origins=http://127.0.0.1:19559",
        "app.consent.policy.bind-at-signup=true", "app.consent.policy.terms-of-service-text=Local terms",
        "app.consent.policy.privacy-collection-and-use-text=Local privacy",
        "app.consent.policy.marketing-text=Local marketing", "logging.level.root=WARN"
})
class HeldNoticeTest {
    @TempDir static Path storage;

    @DynamicPropertySource
    static void paths(DynamicPropertyRegistry properties) {
        properties.add("app.storage.public-path", () -> storage.resolve("public").toString());
        properties.add("app.storage.private-path", () -> storage.resolve("private").toString());
    }

    @Autowired UserRepository users;
    @Autowired CampaignService service;
    @Autowired CampaignDelivery delivery;
    @Autowired CampaignAudience audience;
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
    private User admin;
    private User member;

    private User account(String name, UserRole role, UserType type) {
        return users.saveAndFlush(User.builder().nickname(name).role(role).userType(type)
                .email(name + "@example.invalid").isVerified(true).password(encoder.encode(password)).build());
    }

    private void seed() {
        assertThat(jdbc.queryForObject("select count(*) from users", Integer.class)).isZero();
        member = account("member", UserRole.USER, UserType.INDIVIDUAL);
        admin = account("operator", UserRole.ADMIN, UserType.INDIVIDUAL);
        account("unverified", UserRole.USER, UserType.INDIVIDUAL);
        jdbc.update("update users set is_verified=false where nickname='unverified'");
    }

    private void count(int expected, String from, Object... args) {
        assertThat(jdbc.queryForObject("select count(*) from " + from, Integer.class, args))
                .as(from).isEqualTo(expected);
    }

    private void check(String stage) throws Exception {
        String kind = stage.substring(0, stage.lastIndexOf('_'));
        int previous = List.of("TERMS", "PRIVACY", "ADVERSE_TERMS").indexOf(kind);
        count(previous + 1, "mail_campaigns");
        long id = jdbc.queryForObject("select id from mail_campaigns where kind=? and created_by=? and revision=?",
                Long.class, kind, admin.getId(), "wi059");
        var campaign = service.get(id);
        assertThat(campaign.sendOn()).isEqualTo(CampaignService.now().toLocalDate());
        if (stage.endsWith("_DRAFT")) {
            assertThat(campaign.state()).isEqualTo(MailCampaign.State.DRAFT);
            assertThat(campaign.eligibleNow()).isEqualTo(1);
            count(previous, "notices");
            count(previous, "campaign_recipients");
        } else {
            assertThat(campaign.state()).isEqualTo(MailCampaign.State.PUBLISHED);
            assertThat(campaign.audienceFixedAt()).isNotNull();
            assertThat(service.publish(id, admin.getId()).noticeId()).isEqualTo(campaign.noticeId());
            count(previous + 1, "notices");
            count(1, "notices where id=? and title=? and content=?", campaign.noticeId(), campaign.title(), campaign.details());
            count(previous + 1, "campaign_recipients");
            count(1, "campaign_recipients where campaign_id=? and user_id=? and status='PENDING'", id, member.getId());
            var worker = new CampaignDispatcher(delivery, audience, service, new OperationalMailSender(smtp, relay));
            worker.dispatch();
            worker.dispatch();
            count(previous + 1, "campaign_recipients where status='ACCEPTED'");
            var messages = ArgumentCaptor.forClass(MimeMessage.class);
            verify(relay, times(previous + 1)).send(messages.capture());
            verify(smtp, times(previous + 1)).createMimeMessage();
            var message = messages.getValue();
            assertThat(message.getAllRecipients()).containsExactly(new InternetAddress(member.getEmail()));
            assertThat(message.getHeader("X-ATStudio-Billing-Event", null)).isEqualTo(
                    MarketingPreferenceService.digest("mail-campaign/" + id + "/member/" + member.getId()));
            assertThat(message.getSubject()).isEqualTo(
                    kind.equals("PRIVACY") ? "[AT.M] 개인정보처리방침 변경 안내" : "[AT.M] 이용약관 변경 안내");
            assertThat(message.getContent().toString()).contains("/notices/" + campaign.noticeId(),
                    campaign.title(), "Revised").doesNotContain("unsubscribe", "Synthetic advertising");
        }
        verifyNoMoreInteractions(smtp, relay);
        System.out.println("DATABASE " + stage);
    }

    @Test @Timeout(180)
    void workflow() throws Exception {
        seed();
        when(smtp.createMimeMessage()).thenAnswer(call -> new MimeMessage(Session.getInstance(new Properties())));
        var stages = List.of("TERMS_DRAFT", "TERMS_SENT", "PRIVACY_DRAFT", "PRIVACY_SENT",
                "ADVERSE_TERMS_DRAFT", "ADVERSE_TERMS_SENT");
        var node = new ProcessBuilder("node", "scripts/validation/held-notice/screens.cjs")
                .redirectError(ProcessBuilder.Redirect.INHERIT).start();
        try (var out = new PrintWriter(node.getOutputStream(), true, StandardCharsets.UTF_8);
             var in = node.inputReader(StandardCharsets.UTF_8)) {
            out.println(port + " " + password);
            for (var stage : stages) {
                String line;
                while ((line = in.readLine()) != null && line.startsWith("UI ")) System.out.println(line);
                assertThat(line).isEqualTo(stage);
                check(stage);
                out.println("ok");
            }
            String last;
            while ((last = in.readLine()) != null && last.startsWith("UI ")) System.out.println(last);
            assertThat(last).isNull();
            assertThat(node.waitFor()).isZero();
            verifyNoInteractions(mail);
            verifyNoMoreInteractions(smtp, relay);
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
