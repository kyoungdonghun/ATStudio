package com.atstudio.atstudio.security;

import com.atstudio.atstudio.entity.Subscription;
import com.atstudio.atstudio.entity.Track;
import com.atstudio.atstudio.entity.User;
import com.atstudio.atstudio.entity.enums.*;
import com.atstudio.atstudio.repository.*;
import com.atstudio.atstudio.service.RecurringRenewalService;
import com.atstudio.atstudio.service.SubscriptionScheduler;
import com.atstudio.atstudio.service.mail.NcpMailTransport;
import com.atstudio.atstudio.service.payment.provider.recurring.*;
import com.atstudio.atstudio.testfixture.SyntheticAudioFixtures;
import com.jayway.jsonpath.JsonPath;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.io.TempDir;
import org.mockito.ArgumentCaptor;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.boot.webmvc.test.autoconfigure.AutoConfigureMockMvc;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.mail.javamail.JavaMailSender;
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
        "app.mail.transport=ncp", "app.consent.policy.bind-at-signup=true",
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
    @Autowired RecurringRenewalService renewals;
    @Autowired SubscriptionScheduler scheduler;
    @MockitoBean NcpMailTransport mail;
    @MockitoBean JavaMailSender smtp;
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
        String session = mvc.perform(local(post("/api/auth/login")).content("""
                {"email":"%s","password":"%s"}
                """.formatted(email, password))).andExpect(status().isOk()).andReturn().getResponse().getContentAsString();
        String bearer = "Bearer " + JsonPath.read(session, "$.data.accessToken");

        Subscription plan = plans.saveAndFlush(Subscription.builder().name("Local monthly")
                .userType(UserType.INDIVIDUAL).priceMonthly(BigDecimal.TEN).priceYearly(BigDecimal.valueOf(100))
                .downloadPerDay(1).maxPlaylists(1).build());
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
        mvc.perform(local(post("/api/payments/billing-agreements/confirm")).header("Authorization", bearer)
                .content("""
                        {"orderId":"%s","authKey":"fixture-auth","customerKey":"%s","amount":10}
                        """.formatted(orderId, customerKey))).andExpect(status().isOk())
                .andExpect(jsonPath("$.data.orderStatus").value("DONE"));
        mvc.perform(local(get(download)).header("Authorization", bearer)).andExpect(status().isOk())
                .andExpect(content().bytes(original));
        var license = mvc.perform(local(get("/api/licenses/me")).header("Authorization", bearer)).andExpect(status().isOk())
                .andExpect(jsonPath("$.dataList.length()").value(1)).andReturn().getResponse().getContentAsString();
        String uuid = JsonPath.read(license, "$.dataList[0].licenseCode");
        assertThat(UUID.fromString(uuid).toString()).isEqualTo(uuid);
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
