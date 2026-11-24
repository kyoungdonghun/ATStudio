package com.atstudio.atstudio.security;

import com.atstudio.atstudio.entity.*;
import com.atstudio.atstudio.entity.enums.*;
import com.atstudio.atstudio.repository.*;
import com.atstudio.atstudio.service.ReservedSettingPolicy;
import com.atstudio.atstudio.service.RecurringRenewalService;
import com.atstudio.atstudio.service.payment.provider.recurring.TossBillingProvider;
import org.springframework.test.context.bean.override.mockito.MockitoSpyBean;
import com.atstudio.atstudio.testfixture.SyntheticAudioFixtures;
import com.jayway.jsonpath.JsonPath;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.io.TempDir;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.boot.webmvc.test.autoconfigure.AutoConfigureMockMvc;
import org.springframework.http.MediaType;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.test.annotation.DirtiesContext;
import org.springframework.test.context.DynamicPropertyRegistry;
import org.springframework.test.context.DynamicPropertySource;
import org.springframework.test.web.servlet.MockMvc;
import org.springframework.test.web.servlet.ResultActions;

import java.math.BigDecimal;
import java.nio.file.Files;
import java.nio.file.Path;
import java.time.LocalDate;
import java.time.ZoneId;
import java.util.UUID;

import static org.assertj.core.api.Assertions.assertThat;
import static org.mockito.Mockito.*;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.*;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.*;

/** Real login, JWT, request filters, JPA rows and file responses in one isolated application. */
@SpringBootTest(properties = {
        "spring.datasource.url=jdbc:h2:mem:salesPublicationBoundary", "spring.jpa.hibernate.ddl-auto=create-drop",
        "app.listening.enabled=false", "app.listening.catalog-source=DATABASE",
        "app.listening.operator-access=AUTHENTICATED_ADMIN", "app.listening.pilot-enabled=false",
        "app.listening.pilot-user-ids=1,2", "app.security.trusted-client-identity.enabled=true",
        "app.bootstrap.test-users.enabled=false", "app.background-tasks.enabled=false",
        "app.audio.worker-enabled=false", "app.storage.capture-control-enabled=false"
})
@AutoConfigureMockMvc
@DirtiesContext(classMode = DirtiesContext.ClassMode.AFTER_EACH_TEST_METHOD)
class SalesPublicationBoundaryIntegrationTest {
    @TempDir static Path temp;
    @DynamicPropertySource
    static void storage(DynamicPropertyRegistry registry) {
        registry.add("app.storage.public-path", () -> temp.resolve("public").toString());
        registry.add("app.storage.private-path", () -> temp.resolve("private").toString());
    }

    @Autowired MockMvc mvc;
    @Autowired PasswordEncoder encoder;
    @Autowired UserRepository users;
    @Autowired SubscriptionRepository plans;
    @Autowired UserSubscriptionRepository grants;
    @Autowired TrackRepository tracks;
    @Autowired SiteSettingRepository settings;
    @Autowired TrackDownloadRepository history;
    @Autowired LicenseRepository licenses;

    private final String password = UUID.randomUUID().toString();
    private final LocalDate today = LocalDate.now(ZoneId.of("Asia/Seoul"));

    @Autowired RecurringRenewalService renewals;
    @MockitoSpyBean TossBillingProvider toss;
    @Autowired PaymentOrderRepository orders;
    @Autowired SubscriptionPaymentRepository payments;

    /** Sales uses active tracks and validates the membership period on every file request. */
    @Test void salesUsesActiveTracksAndRequiresCurrentAccessForRepeatDownloads() throws Exception {
        doThrow(new AssertionError("An offline grant cannot initiate a charge")).when(toss).charge(any());
        User alice = account("sales-a");
        User bob = account("sales-b");
        User guest = account("no-grant");
        Subscription plan = plans.save(Subscription.builder().name("Synthetic sales plan")
                .userType(UserType.INDIVIDUAL).priceMonthly(BigDecimal.TEN).priceYearly(BigDecimal.TEN)
                .downloadPerDay(1).build());
        UserSubscription aliceGrant = grant(alice, plan, SubscriptionStatus.ACTIVE);
        grant(bob, plan, SubscriptionStatus.CANCELLED);
        byte[] audio = SyntheticAudioFixtures.mp3Cbr(128, 6);
        Track selected = track(alice, "published", audio);
        Track unselected = track(alice, "active-unselected", audio);
        settings.save(new SiteSetting(ReservedSettingPolicy.CATALOG_KEY,
                "{\"revision\":1,\"trackIds\":[" + selected.getId() + "]}"));
        String path = "/api/tracks/" + unselected.getId();
        mvc.perform(get("/api/tracks").header("X-ATStudio-Client-IP", "192.0.2.55"))
                .andExpect(status().isOk()).andExpect(jsonPath("$.dataList.length()").value(2));
        mvc.perform(get("/api/tracks/" + selected.getId() + "/stream")
                        .header("X-ATStudio-Client-IP", "192.0.2.55"))
                .andExpect(status().isOk());
        mvc.perform(get(path).header("X-ATStudio-Client-IP", "192.0.2.55")).andExpect(status().isOk());
        mvc.perform(get(path + "/stream").header("X-ATStudio-Client-IP", "192.0.2.55")).andExpect(status().isOk());
        String aliceToken = login(alice);
        String bobToken = login(bob);
        getAs(path + "/download", login(guest)).andExpect(status().is4xxClientError());
        getAs(path + "/download", aliceToken).andExpect(status().isOk()).andExpect(content().bytes(audio));
        getAs("/api/tracks/" + selected.getId() + "/download", bobToken).andExpect(status().isOk());
        ownHistory(aliceToken, unselected);
        ownHistory(bobToken, selected);
        String licensePath = "/api/licenses/" + licenseId(aliceToken);
        String code = JsonPath.read(getAs(licensePath, aliceToken).andExpect(status().isOk())
                .andReturn().getResponse().getContentAsString(), "$.data.licenseCode");
        getAs(licensePath, bobToken).andExpect(status().isNotFound());
        aliceGrant.adminUpdate(SubscriptionStatus.CANCELLED, null, today);
        grants.saveAndFlush(aliceGrant);
        getAs(path + "/download", aliceToken).andExpect(status().isOk()).andExpect(content().bytes(audio));
        aliceGrant.adminUpdate(SubscriptionStatus.CANCELLED, null, today.minusDays(1));
        grants.saveAndFlush(aliceGrant);
        getAs("/api/tracks/" + selected.getId() + "/download", aliceToken).andExpect(status().is4xxClientError());
        getAs(path + "/download", aliceToken).andExpect(status().isForbidden());
        getAs(licensePath, aliceToken).andExpect(jsonPath("$.data.licenseCode").value(code));
        assertThat(history.count()).isEqualTo(2);
        assertThat(licenses.count()).isEqualTo(2);

        aliceGrant.startNewSubscription(plan, BillingCycle.MONTHLY, today.plusDays(1), today.plusMonths(1));
        grants.saveAndFlush(aliceGrant);
        getAs(path + "/download", aliceToken).andExpect(status().isForbidden());
        aliceGrant.startNewSubscription(plan, BillingCycle.MONTHLY, today, today.plusMonths(1));
        grants.saveAndFlush(aliceGrant);
        getAs(path + "/download", aliceToken).andExpect(status().isOk()).andExpect(content().bytes(audio));
        getAs(licensePath, aliceToken).andExpect(jsonPath("$.data.licenseCode").value(code));
        assertThat(history.count()).isEqualTo(2);
        assertThat(licenses.count()).isEqualTo(2);
        assertThat(renewals.processDueRenewals(today.plusDays(2)).attempted()).isZero();
        verify(toss, never()).charge(any());
        assertThat(orders.count()).isZero();
        assertThat(payments.count()).isZero();
    }
    private void ownHistory(String token, Track track) throws Exception {
        getAs("/api/downloads/history", token).andExpect(status().isOk())
                .andExpect(jsonPath("$.dataList.length()").value(1))
                .andExpect(jsonPath("$.dataList[0].trackId").value(track.getId()));
    }

    private int licenseId(String token) throws Exception {
        String records = getAs("/api/licenses/me", token).andExpect(status().isOk())
                .andExpect(jsonPath("$.dataList.length()").value(1))
                .andReturn().getResponse().getContentAsString();
        return JsonPath.read(records, "$.dataList[0].id");
    }

    private User account(String name) {
        return users.saveAndFlush(User.builder().nickname(name).email(name + "@example.invalid")
                .password(encoder.encode(password)).isVerified(true).build());
    }

    private UserSubscription grant(User user, Subscription plan, SubscriptionStatus status) {
        return grants.saveAndFlush(UserSubscription.builder().user(user).subscription(plan)
                .status(status).billingCycle(BillingCycle.MONTHLY)
                .startedAt(today.minusDays(1)).expiresAt(today.plusDays(1)).build());
    }

    private Track track(User owner, String name, byte[] bytes) throws Exception {
        String key = "tracks/audio/" + name + ".mp3";
        Path file = temp.resolve("public").resolve(key);
        Files.createDirectories(file.getParent());
        Files.write(file, bytes);
        return tracks.saveAndFlush(Track.builder().title(name).tonality("C").bpm(100)
                .audioFile(key).isActive(true).user(owner).build());
    }

    private String login(User account) throws Exception {
        String body = "{\"email\":\"" + account.getEmail() + "\",\"password\":\"" + password + "\"}";
        String result = mvc.perform(post("/api/auth/login").header("X-ATStudio-Client-IP", "192.0.2.55")
                        .contentType(MediaType.APPLICATION_JSON).content(body))
                .andExpect(status().isOk()).andReturn().getResponse().getContentAsString();
        return JsonPath.read(result, "$.data.accessToken");
    }

    private ResultActions getAs(String path, String token) throws Exception {
        return mvc.perform(get(path).header("Authorization", "Bearer " + token)
                .header("X-ATStudio-Client-IP", "192.0.2.55"));
    }
}
