package com.atstudio.atstudio.security;

import com.atstudio.atstudio.entity.Subscription;
import com.atstudio.atstudio.entity.BillingMailNotice;
import com.atstudio.atstudio.entity.Track;
import com.atstudio.atstudio.entity.User;
import com.atstudio.atstudio.entity.enums.*;
import com.atstudio.atstudio.repository.*;
import com.atstudio.atstudio.service.RecurringRenewalService;
import com.atstudio.atstudio.service.SubscriptionScheduler;
import com.atstudio.atstudio.service.mail.NcpMailTransport;
import com.atstudio.atstudio.service.mail.AuthenticatedBillingRelay;
import com.atstudio.atstudio.service.mail.BillingMailDispatcher;
import com.atstudio.atstudio.service.mail.BillingMailEvent;
import com.atstudio.atstudio.service.payment.provider.recurring.*;
import com.atstudio.atstudio.testfixture.SyntheticAudioFixtures;
import com.jayway.jsonpath.JsonPath;
import jakarta.mail.Message;
import jakarta.mail.Session;
import jakarta.mail.internet.MimeMessage;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.io.TempDir;
import org.mockito.ArgumentCaptor;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.boot.webmvc.test.autoconfigure.AutoConfigureMockMvc;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.mail.javamail.JavaMailSender;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.test.annotation.DirtiesContext;
import org.springframework.test.context.DynamicPropertyRegistry;
import org.springframework.test.context.DynamicPropertySource;
import org.springframework.test.context.bean.override.convention.TestBean;
import org.springframework.test.context.bean.override.mockito.MockitoBean;
import org.springframework.test.web.servlet.MockMvc;
import org.springframework.test.web.servlet.request.MockHttpServletRequestBuilder;

import java.math.BigDecimal;
import java.nio.file.Files;
import java.nio.file.Path;
import java.time.LocalDate;
import java.time.ZoneId;
import java.util.Map;
import java.util.Properties;
import java.util.UUID;
import java.util.regex.Pattern;

import static org.assertj.core.api.Assertions.assertThat;
import static org.mockito.Mockito.*;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.*;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.*;

@SpringBootTest(properties = {
        "spring.datasource.url=jdbc:h2:mem:salesCandidateJourney",
        "spring.jpa.hibernate.ddl-auto=create-drop", "app.listening.enabled=false",
        "app.bootstrap.test-users.enabled=false", "app.background-tasks.enabled=false",
        "app.audio.worker-enabled=false", "app.security.trusted-client-identity.enabled=true",
        "app.mail.transport=ncp", "app.mail.billing.enabled=true", "app.mail.billing.dispatch-enabled=true",
        "spring.mail.properties.mail.smtp.auth=true", "app.mail.smtp-external-delivery=true",
        "app.mail.from=noreply@atmusic.co.kr", "app.mail.billing.contact-email=test.operator@gmail.com",
        "app.consent.policy.bind-at-signup=true",
        "app.consent.policy.terms-of-service-version=journey-t1", "app.consent.policy.terms-of-service-text=Local terms fixture",
        "app.consent.policy.privacy-collection-and-use-version=journey-p2", "app.consent.policy.privacy-collection-and-use-text=Local privacy fixture",
        "app.consent.policy.marketing-version=journey-m3", "app.consent.policy.marketing-text=Local marketing fixture"
})
@AutoConfigureMockMvc
@DirtiesContext
class SalesCandidateJourneyIntegrationTest {
    @TempDir static Path storage;
    @DynamicPropertySource
    static void storagePaths(DynamicPropertyRegistry registry) {
        registry.add("app.storage.public-path", () -> storage.resolve("public").toString());
        registry.add("app.storage.private-path", () -> storage.resolve("private").toString());
    }

    @Autowired MockMvc mvc;
    @Autowired JdbcTemplate jdbc;
    @Autowired UserRepository users;
    @Autowired SubscriptionRepository plans;
    @Autowired TrackRepository tracks;
    @Autowired SubscriptionPaymentRepository payments;
    @Autowired PaymentOrderRepository orders;
    @Autowired UserSubscriptionRepository grants;
    @Autowired PasswordEncoder passwords;
    @Autowired BillingMailNoticeRepository notices;
    @Autowired BillingMailDispatcher dispatcher;
    @Autowired RecurringRenewalService renewals;
    @Autowired SubscriptionScheduler scheduler;
    @MockitoBean NcpMailTransport mail;
    @MockitoBean JavaMailSender smtp;
    @MockitoBean AuthenticatedBillingRelay relay;
    @TestBean TossBillingProvider toss;

    static TossBillingProvider toss() {
        var fake = mock(TossBillingProvider.class);
        when(fake.getProviderType()).thenReturn(PaymentProviderType.TOSS);
        when(fake.supportsPureDeterministicPrepare()).thenReturn(true);
        when(fake.prepareAgreement(any())).thenAnswer(call -> {
            BillingAgreementPrepareCommand request = call.getArgument(0);
            return new BillingAgreementPrepareResult(PaymentProviderType.TOSS, "BILLING_AUTH", "{}",
                    Map.of("customerKey", request.providerCustomerKey(), "method", "CARD"));
        });
        when(fake.confirmAgreement(any())).thenReturn(BillingAgreementConfirmResult.success(
                "fixture-agreement", "CARD", "****", "{}"));
        when(fake.charge(any())).thenReturn(BillingChargeResult.success("fixture-charge", "CARD", "****", "{}"));
        return fake;
    }

    private MockHttpServletRequestBuilder local(MockHttpServletRequestBuilder request) {
        return request.header("X-ATStudio-Client-IP", "192.0.2.50").contentType("application/json");
    }

    private String login(String email, String password) throws Exception {
        String session = mvc.perform(local(post("/api/auth/login")).content("""
                {"email":"%s","password":"%s"}
                """.formatted(email, password))).andExpect(status().isOk()).andReturn().getResponse().getContentAsString();
        return "Bearer " + JsonPath.read(session, "$.data.accessToken");
    }

    private void confirm(String bearer, String payload) throws Exception {
        mvc.perform(local(post("/api/payments/billing-agreements/confirm")).header("Authorization", bearer)
                        .content(payload)).andExpect(status().isOk())
                .andExpect(jsonPath("$.data.orderStatus").value("DONE"));
    }

    @Test
    void memberCompletesVerifiedSaleAndLosesFileAccessOnlyAfterPaidTerm() throws Exception {
        when(mail.isEnabled()).thenReturn(true);
        String email = "journey@example.invalid";
        String password = UUID.randomUUID() + "Aa!";
        var policy = JsonPath.parse(mvc.perform(local(get("/api/utils/public-capabilities")))
                .andExpect(status().isOk()).andReturn().getResponse().getContentAsString());
        assertThat(policy.read("$.data.signupPolicies.terms.text", String.class)).isEqualTo("Local terms fixture");
        assertThat(policy.read("$.data.signupPolicies.privacy.text", String.class)).isEqualTo("Local privacy fixture");
        String terms = policy.read("$.data.signupPolicies.terms.version");
        String privacy = policy.read("$.data.signupPolicies.privacy.version");
        mvc.perform(local(post("/api/users")).content("""
                {"email":"%s","password":"%s","nickname":"JourneyMember","job":"ARTIST","userType":"INDIVIDUAL",
                 "phonePersonal":"010-0000-2011","termsAgreed":true,"privacyAgreed":true,"marketingAgreed":false,
                 "termsVersion":"%s","privacyVersion":"%s"}
                """.formatted(email, password, terms, privacy))).andExpect(status().isCreated());
        User member = users.findByEmail(email).orElseThrow();
        assertThat(jdbc.queryForList("select policy_version from user_consents where user_id=?", String.class, member.getId()))
                .containsExactlyInAnyOrder(terms, privacy);
        var body = ArgumentCaptor.forClass(String.class);
        verify(mail).submit(anyString(), eq(email), anyString(), body.capture());
        verifyNoInteractions(smtp);
        var link = Pattern.compile("/email-verify\\?token=([a-fA-F0-9-]+)").matcher(body.getValue());
        assertThat(link.find()).isTrue();
        mvc.perform(local(get("/api/auth/verify-email")).param("token", link.group(1))).andExpect(status().isOk());
        String bearer = login(email, password);
        User observer = users.saveAndFlush(User.builder().email("observer@example.invalid").nickname("Observer")
                .password(passwords.encode(password)).isVerified(true).job(UserJob.ARTIST)
                .phonePersonal("010-0000-2012").build());
        String observerBearer = login(observer.getEmail(), password);

        Subscription plan = plans.saveAndFlush(Subscription.builder().name("Local monthly")
                .userType(UserType.INDIVIDUAL).priceMonthly(BigDecimal.ZERO).priceYearly(BigDecimal.valueOf(100))
                .downloadPerDay(1).maxPlaylists(1).build());
        LocalDate today = LocalDate.now(ZoneId.of("Asia/Seoul"));
        jdbc.update("""
                insert into subscription_price_changes(subscription_id,billing_cycle,previous_amount,new_amount,effective_on,announced_by)
                values (?,'MONTHLY',0,10,?,?)
                """, plan.getId(), today.minusDays(2), observer.getId());
        byte[] original = SyntheticAudioFixtures.mp3Cbr(128, 6);
        String key = "tracks/audio/journey.mp3";
        Path file = storage.resolve("public").resolve(key);
        Files.createDirectories(file.getParent());
        Files.write(file, original);
        Track track = tracks.saveAndFlush(Track.builder().title("Journey").user(member).tonality("C")
                .bpm(90).isActive(true).audioFile(key).build());
        String download = "/api/tracks/" + track.getId() + "/download";
        mvc.perform(local(get(download)).header("Authorization", bearer)).andExpect(status().isForbidden());
        String prepared = mvc.perform(local(post("/api/payments/billing-agreements/prepare"))
                .header("Authorization", bearer).header("Idempotency-Key", UUID.randomUUID().toString())
                .content("""
                        {"subscriptionId":%d,"billingCycle":"MONTHLY","purpose":"SUBSCRIBE"}
                        """.formatted(plan.getId()))).andExpect(status().isCreated()).andReturn().getResponse().getContentAsString();
        String orderId = JsonPath.read(prepared, "$.data.orderId");
        String customerKey = JsonPath.read(prepared, "$.data.checkout.customerKey");
        String confirmation = """
                {"orderId":"%s","authKey":"fixture-auth","customerKey":"%s","amount":10}
                """.formatted(orderId, customerKey);
        assertThat(notices.count()).isZero();
        confirm(bearer, confirmation);
        assertThat(grants.findByUser(member).orElseThrow().getStatus()).isEqualTo(SubscriptionStatus.ACTIVE);
        assertThat(notices.findAll()).singleElement().satisfies(notice -> {
            assertThat(notice.getKind()).isEqualTo(BillingMailEvent.Kind.PAYMENT_SUCCEEDED);
            assertThat(notice.getStatus()).isEqualTo(BillingMailNotice.Status.PENDING);
            assertThat(notice.getOwner().getId()).isEqualTo(member.getId());
        });
        when(smtp.createMimeMessage()).thenAnswer(call -> new MimeMessage(Session.getInstance(new Properties())));
        dispatcher.dispatch();
        confirm(bearer, confirmation);
        dispatcher.dispatch();
        var recipientMail = ArgumentCaptor.forClass(MimeMessage.class);
        verify(relay).send(recipientMail.capture());
        var receipt = recipientMail.getValue();
        assertThat(receipt.getAllRecipients()).hasSize(1);
        assertThat(receipt.getRecipients(Message.RecipientType.TO)[0].toString()).isEqualTo(email);
        assertThat(receipt.getSubject()).isEqualTo(BillingMailEvent.Kind.PAYMENT_SUCCEEDED.subject());
        assertThat(receipt.getContent().toString()).contains(orderId, "구독 결제 10원", "Local monthly 월간");
        assertThat(notices.findAll()).extracting(BillingMailNotice::getStatus)
                .containsExactly(BillingMailNotice.Status.ACCEPTED);
        assertThat(jdbc.queryForList("select checkout_order from subscription_price_decisions where owner_id=? and choice='NEW_CHECKOUT'",
                String.class, member.getId())).containsExactly(orderId);
        String mine = "/api/user-subscriptions/me/price-changes";
        mvc.perform(local(get(mine)).header("Authorization", bearer)).andExpect(status().isOk())
                .andExpect(jsonPath("$.dataList[0].decision").value("NEW_CHECKOUT"));
        mvc.perform(local(get(mine)).header("Authorization", observerBearer)).andExpect(status().isOk())
                .andExpect(jsonPath("$.dataList").isEmpty());
        String schedule = "/api/admin/subscriptions/" + plan.getId() + "/price-changes";
        String nextTerms = """
                {"cycle":"MONTHLY","amount":12,"effectiveOn":"%s"}
                """.formatted(today.plusDays(30));
        mvc.perform(local(post(schedule)).header("Authorization", bearer).content(nextTerms))
                .andExpect(status().isForbidden());
        User operator = users.saveAndFlush(User.builder().email("pricing-operator@example.invalid").nickname("PriceOperator")
                .password(passwords.encode(password)).role(com.atstudio.atstudio.entity.enums.UserRole.ADMIN)
                .isVerified(true).job(UserJob.ARTIST).phonePersonal("010-0000-2110").build());
        var announcement = mvc.perform(local(post(schedule)).header("Authorization", login(operator.getEmail(), password))
                        .content(nextTerms)).andExpect(status().isOk()).andReturn().getResponse().getContentAsString();
        String decisionPath = mine + "/" + JsonPath.read(announcement, "$.data.id") + "/decision";
        mvc.perform(local(post(decisionPath)).header("Authorization", bearer).content("{\"choice\":\"ACCEPT\"}"))
                .andExpect(status().isOk()).andExpect(jsonPath("$.data.decision").value("ACCEPT"));
        mvc.perform(local(post(decisionPath)).header("Authorization", bearer).content("{\"choice\":\"WITHDRAW\"}"))
                .andExpect(status().isOk()).andExpect(jsonPath("$.data.decision").value("WITHDRAW"));
        var selected = plans.saveAndFlush(Subscription.builder().name("Other tier")
                .userType(UserType.INDIVIDUAL).priceMonthly(BigDecimal.ONE).priceYearly(BigDecimal.TEN)
                .downloadPerDay(1).maxPlaylists(1).build());
        jdbc.update("""
                insert into subscription_price_changes(subscription_id,billing_cycle,previous_amount,new_amount,effective_on,announced_by)
                values (?,'MONTHLY',1,4,?,?)
                """, selected.getId(), today.minusDays(1), operator.getId());
        long version = jdbc.queryForObject("select id from subscription_price_changes where subscription_id=?",
                Long.class, selected.getId());
        String selection = """
                {"subscriptionId":%d,"billingCycle":"MONTHLY","priceVersion":%d,"quotedAmount":%d,"quotedProratedAmount":0}
                """;
        mvc.perform(local(put("/api/user-subscriptions/me")).header("Authorization", bearer)
                .content(selection.formatted(selected.getId(), version, 3))).andExpect(status().isBadRequest());
        mvc.perform(local(put("/api/user-subscriptions/me")).header("Authorization", bearer)
                .content(selection.formatted(selected.getId(), version, 4))).andExpect(status().isOk());
        assertThat(jdbc.queryForObject("select count(*) from subscription_price_decisions where owner_id=? and change_id=? and choice='PLAN_SELECTION'",
                Long.class, member.getId(), version)).isOne();
        assertThat(grants.findByUser(observer)).isEmpty();
        mvc.perform(local(get(download)).header("Authorization", observerBearer)).andExpect(status().isForbidden());
        mvc.perform(local(get(download)).header("Authorization", bearer)).andExpect(status().isOk())
                .andExpect(content().bytes(original));
        var license = mvc.perform(local(get("/api/licenses/me")).header("Authorization", bearer)).andExpect(status().isOk())
                .andExpect(jsonPath("$.dataList.length()").value(1)).andReturn().getResponse().getContentAsString();
        String uuid = JsonPath.read(license, "$.dataList[0].licenseCode");
        assertThat(UUID.fromString(uuid).toString()).isEqualTo(uuid);
        mvc.perform(local(get("/api/licenses/me")).header("Authorization", observerBearer)).andExpect(status().isOk())
                .andExpect(jsonPath("$.dataList.length()").value(0));
        var paidThrough = grants.findByUser(member).orElseThrow().getExpiresAt();
        mvc.perform(local(delete("/api/user-subscriptions/me")).header("Authorization", bearer)).andExpect(status().isNoContent());
        var cancelled = grants.findByUser(member).orElseThrow();
        assertThat(cancelled.getStatus()).isEqualTo(SubscriptionStatus.CANCELLED);
        assertThat(cancelled.getExpiresAt()).isEqualTo(paidThrough);
        mvc.perform(local(get(download)).header("Authorization", bearer)).andExpect(status().isOk())
                .andExpect(content().bytes(original));
        // Advance the synthetic ledger past expiry and make the cancelled agreement due.
        LocalDate yesterday = LocalDate.now(ZoneId.of("Asia/Seoul")).minusDays(1);
        jdbc.update("update user_subscriptions set started_at=?, expires_at=? where user_id=?",
                yesterday.minusMonths(1), yesterday, member.getId());
        assertThat(jdbc.update("update billing_agreements set next_billing_at=? where user_id=? and status='CANCELLED'",
                yesterday, member.getId())).isOne();
        mvc.perform(local(get(download)).header("Authorization", bearer)).andExpect(status().isForbidden());
        renewals.processDueRenewals();
        scheduler.processExpiredSubscriptions();
        assertThat(grants.findByUser(member).orElseThrow().getStatus()).isEqualTo(SubscriptionStatus.EXPIRED);
        var charge = ArgumentCaptor.forClass(BillingChargeCommand.class);
        verify(toss, times(1)).charge(charge.capture());
        assertThat(charge.getValue().amount()).isEqualByComparingTo(BigDecimal.TEN);
        assertThat(charge.getValue().orderId()).isEqualTo(orderId);
        assertThat(payments.count()).isOne();
        assertThat(orders.count()).isOne();
        mvc.perform(local(get("/api/licenses/me")).header("Authorization", bearer)).andExpect(status().isOk())
                .andExpect(jsonPath("$.dataList.length()").value(1)).andExpect(jsonPath("$.dataList[0].licenseCode").value(uuid));
    }
}
