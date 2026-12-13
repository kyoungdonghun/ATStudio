package com.atstudio.atstudio.service;

import com.atstudio.atstudio.common.exception.BUSINESS_ERROR;
import com.atstudio.atstudio.common.exception.BusinessException;
import com.atstudio.atstudio.config.B2TestRelease;
import com.atstudio.atstudio.config.ConsentPolicyProperties;
import com.atstudio.atstudio.dto.auth.LoginRequest;
import com.atstudio.atstudio.dto.auth.RefreshRequest;
import com.atstudio.atstudio.dto.user.TrialConsentRequest;
import com.atstudio.atstudio.dto.whitelist.AdminWhitelistExportRequest;
import com.atstudio.atstudio.entity.*;
import com.atstudio.atstudio.entity.enums.*;
import com.atstudio.atstudio.repository.*;
import com.atstudio.atstudio.security.CustomUserDetails;
import com.atstudio.atstudio.security.JwtAuthenticationFilter;
import com.atstudio.atstudio.security.JwtTokenProvider;
import com.atstudio.atstudio.security.TokenValidationResult;
import com.atstudio.atstudio.service.auth.AuthService;
import com.atstudio.atstudio.service.campaign.MarketingPreferenceService;
import com.atstudio.atstudio.service.storage.StorageRoot;
import com.atstudio.atstudio.service.storage.StorageService;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.boot.webmvc.test.autoconfigure.AutoConfigureMockMvc;
import org.springframework.core.io.ByteArrayResource;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.mock.web.MockHttpServletRequest;
import org.springframework.mock.web.MockHttpServletResponse;
import org.springframework.test.context.DynamicPropertyRegistry;
import org.springframework.test.context.DynamicPropertySource;
import org.springframework.test.util.ReflectionTestUtils;
import jakarta.servlet.FilterChain;
import org.springframework.test.context.bean.override.mockito.MockitoBean;
import org.springframework.test.context.bean.override.mockito.MockitoSpyBean;
import org.springframework.test.web.servlet.MockMvc;

import java.math.BigDecimal;
import java.time.LocalDate;
import java.util.*;

import static org.assertj.core.api.Assertions.*;
import static org.mockito.Mockito.*;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.*;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.*;

@AutoConfigureMockMvc
@SpringBootTest(properties = {
        "spring.datasource.url=jdbc:h2:mem:b2cohort;MODE=MySQL", "spring.jpa.hibernate.ddl-auto=create-drop",
        "spring.jpa.defer-datasource-initialization=true", "spring.sql.init.mode=always",
        "spring.sql.init.schema-locations=file:./scripts/database/manual-wi20261212-011-b2-trial.sql",
        "app.auth.password-login.enabled=true", "app.background-tasks.enabled=false",
        "app.bootstrap.test-users.enabled=false", "app.audio.worker-enabled=false",
        "app.consent.policy.bind-at-signup=true", "app.consent.policy.terms-of-service-text=Trial terms",
        "app.consent.policy.privacy-collection-and-use-text=Collection", "app.consent.policy.marketing-text=Promotion"
})
class B2TrialConsentIntegrationTest {
    @Autowired JdbcTemplate db;
    @Autowired org.springframework.transaction.PlatformTransactionManager transactions;
    @Autowired MockMvc api;
    @Autowired B2PilotEnrollment enrollment;
    @MockitoSpyBean B2TrialService trial;
    @MockitoSpyBean B2TrialWorkGate gate;
    @Autowired UserService profiles;
    @Autowired UserRepository users;
    @Autowired AuthService auth;
    @Autowired JwtTokenProvider tokens;
    @Autowired PasswordEncoder encoder;
    @Autowired SubscriptionRepository plans;
    @Autowired UserSubscriptionRepository subscriptions;
    @Autowired TrackRepository tracks;
    @Autowired UtilService util;
    @Autowired DownloadService downloads;
    @Autowired BillingAgreementApplicationService billing;
    @Autowired ConsentPolicyProperties policies;
    @Autowired MarketingPreferenceService marketing;
    @Autowired AdminWhitelistChannelService adminChannels;
    @Autowired WhitelistChannelService memberChannels;
    @Autowired WhitelistChannelRepository channels;
    @MockitoSpyBean StorageService storage;
    @MockitoBean EmailService mail;
    static final LocalDate START = LocalDate.of(2026, 11, 23);
    static final LocalDate LAST = LocalDate.of(2026, 12, 22);
    static final String TEST_PASSWORD = "local-only-example";

    @DynamicPropertySource
    static void loopbackTest(DynamicPropertyRegistry registry) {
        String settings = System.getenv("ATS_DISPOSABLE_CONSENT_TEST");
        if (settings == null) return;
        if (!settings.matches("[0-9]{4,5}:ats_consent_[a-f0-9]{16}:[a-f0-9]{48}"))
            throw new IllegalStateException("Invalid local fixture");
        String[] fields = settings.split(":");
        registry.add("spring.datasource.url", () -> "jdbc:mysql://127.0.0.1:" + fields[0] + "/" + fields[1]
                + "?serverTimezone=Asia/Seoul");
        registry.add("spring.datasource.username", () -> "consent_fixture");
        registry.add("spring.datasource.password", () -> fields[2]);
        registry.add("spring.jpa.hibernate.ddl-auto", () -> "validate");
        registry.add("spring.sql.init.mode", () -> "never");
    }

    @Test
    @org.springframework.transaction.annotation.Transactional
    void reusedIdCannotInheritLegacyOrPreviousTrialTokens() throws Exception {
        db.update("update b2_trial_control set closed_at=null where id=1");
        var user = users.saveAndFlush(User.builder().nickname("reused")
                .email("reused@example.invalid").password(encoder.encode(TEST_PASSWORD))
                .role(UserRole.USER).isVerified(true).build());
        var login = new LoginRequest();
        login.setEmail(user.getEmail());
        login.setPassword(TEST_PASSWORD);
        var legacy = auth.login(login);
        var wrongRole = tokens.generateAccessToken(user.getId(),UserRole.ADMIN);
        var refresh = new RefreshRequest();
        String boundAccess;
        String boundRefresh;
        try (var marker = mockStatic(B2TestRelease.class)) {
            marker.when(B2TestRelease::packaged).thenReturn(true);
            trial.register(user);
            for (String stale : List.of(legacy.accessToken(),wrongRole)) {
                api.perform(get("/api/users/me").header("Authorization","Bearer "+stale))
                        .andExpect(status().isUnauthorized());
            }
            refresh.setRefreshToken(legacy.refreshToken());
            rejected(() -> auth.refresh(refresh),BUSINESS_ERROR.REFRESH_TOKEN_INVALID);
            var oldTrial = auth.login(login);
            api.perform(get("/api/users/me").header("Authorization","Bearer "+oldTrial.accessToken()))
                    .andExpect(status().isOk());
            // A stale copy can hold even the same refresh digest. The trial key still differentiates identities.
            db.update("update b2_trial_members set trial_key=? where user_id=?",UUID.randomUUID().toString(),user.getId());
            api.perform(get("/api/users/me").header("Authorization","Bearer "+oldTrial.accessToken()))
                    .andExpect(status().isUnauthorized());
            refresh.setRefreshToken(oldTrial.refreshToken());
            rejected(() -> auth.refresh(refresh),BUSINESS_ERROR.REFRESH_TOKEN_INVALID);
            refresh.setRefreshToken(auth.login(login).refreshToken());
            var renewed = auth.refresh(refresh);
            boundAccess = renewed.accessToken();
            boundRefresh = renewed.refreshToken();
            api.perform(get("/api/users/me").header("Authorization","Bearer "+boundAccess))
                    .andExpect(status().isOk()).andExpect(jsonPath("$.data.trialConsentRequired").value(false));
        }
        assertThat(tokens.validateAccessToken(boundAccess)).isEqualTo(TokenValidationResult.INVALID);
        assertThat(tokens.validateRefreshToken(boundRefresh)).isEqualTo(TokenValidationResult.INVALID);
    }

    @Test
    void staleLedgerPauseDeniesTokenIssuanceAndUseButNotAnonymousPlayback() throws Exception {
        // Simulate the external append succeeding immediately before a DB rollback.
        var paused = new B2TrialWorkGate(db, true);
        paused.pause();
        var filter = new JwtAuthenticationFilter(null, null);
        ReflectionTestUtils.setField(filter, "trialGate", paused);
        try (var marker = mockStatic(B2TestRelease.class)) {
            marker.when(B2TestRelease::packaged).thenReturn(true);
            for (String action : List.of("POST /api/auth/login", "POST /api/auth/refresh", "POST /api/users",
                    "GET /api/users/me", "GET /api/tracks/1/download", "GET /api/tracks/1/stream")) {
                String[] parts = action.split(" ");
                var req = new MockHttpServletRequest(parts[0],parts[1]);
                if (parts[0].equals("GET")) req.addHeader("Authorization","Bearer prior");
                var res = new MockHttpServletResponse();
                var chain = mock(FilterChain.class);
                filter.doFilter(req, res, chain);
                if (action.endsWith("/stream")) verify(chain).doFilter(req, res);
                else {
                    verifyNoInteractions(chain);
                    assertThat(res.getStatus()).isEqualTo(403);
                    assertThat(res.getContentAsString()).contains("TRIAL_CLOSED");
                }
            }
        }
    }

    @Test
    void originalRosterThroughConsentAndLastDay(@org.junit.jupiter.api.io.TempDir java.nio.file.Path root) throws Exception {
        var ledger = java.nio.file.Files.writeString(root.resolve("ledger"),B2TrialExclusions.HEADER);
        var authority = new B2TrialExclusions(ledger.toRealPath(),root.resolve("public"),root.resolve("private"));
        doReturn(authority).when(gate).authority();
        var lastMinute = LAST.atTime(23,59).atZone(PilotAccess.SEOUL);
        doReturn(lastMinute.toLocalDate()).when(trial).today();
        var plan = plans.saveAndFlush(Subscription.builder().name("STANDARD").userType(UserType.INDIVIDUAL)
                .priceMonthly(BigDecimal.TEN).priceYearly(BigDecimal.TEN).downloadPerDay(5).build());
        String password = encoder.encode(TEST_PASSWORD);
        var roster = new HashSet<Long>();
        var list = new ArrayList<B2PilotEnrollment.IssuedGrant>();
        var accounts = new ArrayList<User>();
        for (int i = 0; i < 34; i++) {
            var user = users.saveAndFlush(User.builder().nickname("synthetic" + i)
                    .email("test" + i + "@example.invalid").password(password)
                    .role(i == 33 ? UserRole.ADMIN : UserRole.USER).isVerified(true).build());
            accounts.add(user);
            var grant = subscriptions.saveAndFlush(UserSubscription.builder().user(user).subscription(plan)
                    .status(SubscriptionStatus.CANCELLED).billingCycle(BillingCycle.MONTHLY)
                    .startedAt(START).expiresAt(LAST).build());
            if (i < 30) {
                roster.add(user.getId());
                list.add(new B2PilotEnrollment.IssuedGrant(user.getId(), grant.getId(), plan.getId(),
                        START, LAST, 5, i == 0 ? 1 : 0));
            }
        }
        User user = accounts.get(0);
        long id = user.getId();
        User admin = accounts.get(33);
        Track existing = tracks.saveAndFlush(Track.builder().title("Baseline").user(admin).bpm(90).tonality("C")
                .audioFile("fixture.wav").isActive(true).build());
        Track fresh = tracks.saveAndFlush(Track.builder().title("Second").user(admin).bpm(90).tonality("C")
                .audioFile("second.wav").isActive(true).build());
        db.update("insert into track_downloads(user_id,track_id,downloaded_at) values(?,?,?)", id,
                existing.getId(), LAST.atStartOfDay(PilotAccess.SEOUL).withZoneSameInstant(java.time.ZoneId.systemDefault()).toLocalDateTime());
        db.update("insert into licenses(user_id,track_id,license_code,created_at,updated_at) values(?,?,?,now(),now())",
                id, existing.getId(), UUID.randomUUID().toString());
        var principal = CustomUserDetails.from(user);
        var login = new LoginRequest();
        login.setEmail(user.getEmail());
        login.setPassword(TEST_PASSWORD);
        var previous = auth.login(login);
        String jwt = "Bearer " + previous.accessToken();
        var refresh = new RefreshRequest();
        refresh.setRefreshToken(previous.refreshToken());
        try (var marker = mockStatic(B2TestRelease.class)) {
            marker.when(B2TestRelease::packaged).thenReturn(true);
            var bad = new ArrayList<>(list);
            var last = bad.remove(29);
            bad.add(new B2PilotEnrollment.IssuedGrant(last.userId(), last.grantId(), plan.getId(), START, LAST, 5, 1));
            assertThatThrownBy(() -> enrollment.enroll(roster, bad, LAST)).isInstanceOf(BusinessException.class);
            assertThat(count("b2_trial_members")).isZero();
            db.update("update b2_trial_control set erasure_head=? where id=1", "a".repeat(64));
            rejected(() -> enrollment.enroll(roster, list, LAST), BUSINESS_ERROR.INVALID_STATE_TRANSITION);
            assertThat(count("b2_trial_members")).isZero();
            db.update("update b2_trial_control set erasure_head=? where id=1", B2TrialExclusions.EMPTY);
            enrollment.enroll(roster, list, LAST);
            assertThat(authority.read().pilotSealed()).isTrue();
            assertThat(authority.read().head()).isEqualTo(db.queryForObject(
                    "select erasure_head from b2_trial_control where id=1",String.class));
            assertThat(count("b2_trial_members")).isEqualTo(30);
            for (var a : accounts.subList(30,33)) {
                assertThat(trial.enrolled(a.getId())).isFalse();
                assertThatThrownBy(() -> trial.requireSession(a)).isInstanceOf(BusinessException.class);
            }
            assertThat(trial.session(admin.getId(), UserRole.ADMIN)).isEqualTo(B2TrialService.Access.CURRENT);
            api.perform(get("/api/users/me").header("Authorization", jwt)).andExpect(status().isOk())
                    .andExpect(jsonPath("$.data.trialConsentRequired").value(true));
            api.perform(get("/api/tracks").header("Authorization", jwt)).andExpect(status().isOk());
            api.perform(get("/api/tracks")).andExpect(status().isOk());
            for (String token : List.of(jwt, "Bearer " + auth.refresh(refresh).accessToken(),
                    "Bearer " + auth.login(login).accessToken())) {
                for (String path : List.of("/api/licenses/me", "/api/downloads/history",
                        "/api/tracks/" + existing.getId() + "/download", "/api/tracks/" + fresh.getId() + "/download")) {
                    api.perform(get(path).header("Authorization", token)).andExpect(status().isForbidden())
                            .andExpect(jsonPath("$.errorCode").value("TRIAL_CONSENT_REQUIRED"));
                }
                api.perform(post("/api/payments/billing-agreements/prepare").header("Authorization", token))
                        .andExpect(status().isForbidden());
            }
            rejected(() -> billing.prepareBillingAgreement(principal, null, null), BUSINESS_ERROR.TRIAL_CONSENT_REQUIRED);
            rejected(() -> downloads.download(existing.getId(), principal), BUSINESS_ERROR.TRIAL_CONSENT_REQUIRED);
            rejected(() -> downloads.download(fresh.getId(), principal), BUSINESS_ERROR.TRIAL_CONSENT_REQUIRED);
            var versions = policies.getSignupPolicies();
            String t = versions.terms().version(), p = versions.privacy().version(), m = versions.marketing().version();
            String path = "/api/users/me/trial-consent";
            String json = """
                    {"termsAgreed":true,"privacyAgreed":true,"ageConfirmed":true,"marketingAgreed":false,
                    "termsVersion":"%s","privacyVersion":"%s"}
                    """.formatted(t, p);
            for (String invalid : List.of(json.replace("\"ageConfirmed\":true,", ""),
                    json.replace("true", "1"), json.replace("true", "false"),
                    json.replace("true", "null"), json.replace("true", "\"true\""))) {
                api.perform(post(path).header("Authorization", jwt).contentType("application/json").content(invalid))
                        .andExpect(status().isBadRequest());
            }
            api.perform(post(path).header("Authorization", jwt).contentType("application/json").content(json.replace(t,"stale")))
                    .andExpect(status().isConflict()).andExpect(jsonPath("$.errorCode").value("CONSENT_VERSION_CHANGED"));
            assertThat(count("user_consents")).isZero();
            for (int i=0; i<2; i++) {
                api.perform(post(path).header("Authorization", jwt).contentType("application/json").content(json))
                        .andExpect(status().isOk()).andExpect(jsonPath("$.data.trialConsentRequired").value(false));
            }
            assertThat(count("user_consents")).isEqualTo(2);
            assertThat(marketing.get(id).allowed()).isFalse();
            assertThat(marketing.change(id, true, m).allowed()).isTrue();
            assertThat(marketing.change(id, false, null).allowed()).isFalse();
            profiles.acceptTrial(id, new TrialConsentRequest(true,true,true,true,t,p,m));
            assertThat(marketing.get(id).allowed()).isFalse();
            db.update("update b2_trial_members set terms_version='old' where user_id=?", id);
            assertThat(profiles.getMyProfile(id).trialConsentRequired()).isTrue();
            rejected(() -> downloads.download(fresh.getId(), principal), BUSINESS_ERROR.TRIAL_CONSENT_REQUIRED);
            profiles.acceptTrial(id, new TrialConsentRequest(true,true,true,false,t,p,null));
            assertThat(count("user_consents")).isEqualTo(2);
            assertThat(count("payment_orders")).isZero();
            assertThat(count("billing_agreements")).isZero();
            assertThat(count("user_subscriptions")).isEqualTo(34);
            exerciseChannelDeletion(user,accounts.get(1),admin,principal);
            assertThat(subscriptions.findByUser_Id(id).orElseThrow().getExpiresAt()).isEqualTo(LAST);
            assertThat(util.getDownloadCount(principal).remaining()).isEqualTo(4);
            rejected(() -> billing.prepareBillingAgreement(principal, null, null), BUSINESS_ERROR.TRIAL_GRANT_PROTECTED);
            doReturn(new ByteArrayResource(new byte[]{1,2})).when(storage).loadAsResource(eq(StorageRoot.PUBLIC), anyString());
            downloads.download(existing.getId(), principal);
            assertThat(util.getDownloadCount(principal).remaining()).isEqualTo(4);
            downloads.download(fresh.getId(), principal);
            assertThat(count("licenses")).isEqualTo(2);
            doReturn(lastMinute.plusMinutes(1).toLocalDate()).when(trial).today();
            rejected(() -> downloads.download(existing.getId(), principal), BUSINESS_ERROR.NO_ACTIVE_SUBSCRIPTION);
            assertThat(trial.current(id)).isTrue();
            trial.requireBilling(id);
            assertThat(count("payment_orders")).isZero();
            // A later explicit TEST subscription can reuse the single subscription row. CAS-like
            // checks below exercise the provenance guard only, with no payment client or transaction.
            new org.springframework.transaction.support.TransactionTemplate(transactions).executeWithoutResult(tx -> {
                db.update("update user_subscriptions set status='ACTIVE', started_at=?, expires_at=? where user_id=?",
                        LAST.plusDays(1),LAST.plusDays(31),id);
                rejected(() -> trial.requireDownload(id, trial.today()), BUSINESS_ERROR.NO_ACTIVE_SUBSCRIPTION);
                db.update("""
                        insert into payment_orders(id,order_id,user_id,purpose,provider,status,subscription_id,billing_cycle,
                            amount,expires_at,created_at,updated_at,currency,provider_attempt,confirmed_at)
                        values(1,'fixture',?,'SUBSCRIBE','TOSS','DONE',?,'MONTHLY',1000,now(),now(),now(),'KRW',1,?)
                        """,id,plan.getId(),LAST.plusDays(1).atStartOfDay());
                rejected(() -> trial.requireDownload(id, trial.today()), BUSINESS_ERROR.NO_ACTIVE_SUBSCRIPTION);
                db.update("""
                        insert into subscription_payments(user_id,user_subscription_id,subscription_id,payment_order_id,
                            billing_cycle,provider,amount,payment_status,created_at,updated_at)
                        values(?,?,?,1,'MONTHLY','TOSS',1000,'DONE',now(),now())
                        """,id,list.get(0).grantId(),plan.getId());
                trial.requireDownload(id,trial.today());
                tx.setRollbackOnly();
            });
            assertThat(count("payment_orders")).isZero();
            assertThat(count("subscription_payments")).isZero();
            doReturn(false).when(gate).allowed(id);
            assertThat(trial.current(id)).isFalse();
            rejected(() -> downloads.download(existing.getId(), principal), BUSINESS_ERROR.TRIAL_CLOSED);
            api.perform(get("/api/licenses/me").header("Authorization", jwt)).andExpect(status().isForbidden());
            db.update("update b2_trial_control set closed_at=now() where id=1");
            api.perform(get("/api/tracks").header("Authorization", jwt)).andExpect(status().isOk());
            rejected(() -> auth.login(login), BUSINESS_ERROR.TRIAL_CLOSED);
            verifyNoInteractions(mail);
        }
    }

    private void exerciseChannelDeletion(User owner, User other, User admin,CustomUserDetails principal) {
        var adminPrincipal = CustomUserDetails.from(admin);
        var anotherAdmin = users.saveAndFlush(User.builder().role(UserRole.ADMIN).isVerified(true)
                .email("operator2@example.invalid").nickname("operator2").build());
        var own = channels.saveAndFlush(WhitelistChannel.builder().user(owner)
                .channelName("SyntheticOnly").channelUrl("https://example.invalid/first").build());
        var retained = channels.saveAndFlush(WhitelistChannel.builder().user(other)
                .channelName("SyntheticOther").channelUrl("https://example.invalid/second").build());
        var draft = WhitelistChannelStatus.DRAFT;
        var mixed = adminChannels.exportChannels(adminPrincipal, new AdminWhitelistExportRequest(draft,"Synthetic","Sensitive"));
        adminChannels.exportChannels(adminPrincipal, new AdminWhitelistExportRequest(draft,"SyntheticOnly","Personal"));
        adminChannels.exportChannels(adminPrincipal, new AdminWhitelistExportRequest(draft,"NoResults","Zero"));
        assertThat(adminChannels.listRecentExports(adminPrincipal,draft,"SYNTHETIC"))
                .singleElement().satisfies(r -> assertThat(r.keyword()).isEqualTo("SYNTHETIC"));
        assertThat(adminChannels.listRecentExports(CustomUserDetails.from(anotherAdmin),draft,"Synthetic")).isEmpty();
        rejected(() -> adminChannels.downloadExportBatch(mixed.batchId(), CustomUserDetails.from(anotherAdmin)),
                BUSINESS_ERROR.RESOURCE_NOT_ACCESS);
        assertThat(db.queryForObject("""
                select count(*) from whitelist_export_batches where note is not null
                    or keyword_filter is null or keyword_filter not like 'b2-%'
                """,Long.class)).isZero();
        assertThat(count("whitelist_export_items")).isEqualTo(3);
        memberChannels.deleteChannel(principal,own.getId());
        assertThat(count("whitelist_export_items")).isEqualTo(1);
        assertThat(count("whitelist_export_batches")).isEqualTo(2);
        assertThat(db.queryForObject("select whitelist_channel_id from whitelist_export_items",Long.class))
                .isEqualTo(retained.getId());
        assertThat(adminChannels.listRecentExports(adminPrincipal,draft,null)).isEmpty();
        assertThat(adminChannels.listRecentExports(adminPrincipal,draft,"Synthetic")).isEmpty();
        assertThat(adminChannels.listRecentExports(adminPrincipal,draft,"NoResults"))
                .singleElement().satisfies(r -> assertThat(r.itemCount()).isZero());
        assertThat(new String(adminChannels.downloadExportBatch(mixed.batchId(),adminPrincipal).content(),
                java.nio.charset.StandardCharsets.UTF_8)).contains("SyntheticOther").doesNotContain("SyntheticOnly");
    }

    private long count(String table) { return db.queryForObject("select count(*) from " + table, Long.class); }
    private static void rejected(Runnable attempt, BUSINESS_ERROR error) {
        assertThatThrownBy(attempt::run).isInstanceOfSatisfying(BusinessException.class,
                failure -> assertThat(failure.getErrorCode()).isEqualTo(error));
    }
}
