package com.atstudio.atstudio.service;

import com.atstudio.atstudio.common.exception.BusinessException;
import com.atstudio.atstudio.config.B2TestRelease;
import com.atstudio.atstudio.config.ConsentPolicyProperties.SignupPolicies;
import com.atstudio.atstudio.dto.user.RegisterRequest;
import com.atstudio.atstudio.entity.enums.SocialProvider;
import com.atstudio.atstudio.entity.enums.UserJob;
import com.atstudio.atstudio.entity.enums.UserType;
import com.atstudio.atstudio.repository.UserRepository;
import com.atstudio.atstudio.repository.SocialAccountRepository;
import com.atstudio.atstudio.service.auth.OAuth2Service;
import com.fasterxml.jackson.databind.ObjectMapper;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.test.context.bean.override.mockito.MockitoBean;
import org.springframework.web.client.RestClient;

import static org.assertj.core.api.Assertions.*;
import static org.mockito.Mockito.*;

@SpringBootTest(properties = {
        "spring.datasource.url=jdbc:h2:mem:boundSignup;MODE=MySQL", "spring.jpa.hibernate.ddl-auto=create-drop",
        "app.auth.password-login.enabled=true", "app.background-tasks.enabled=false",
        "app.bootstrap.test-users.enabled=false", "app.audio.worker-enabled=false",
        "app.consent.policy.bind-at-signup=true",
        "app.consent.policy.terms-of-service-text=Synthetic terms",
        "app.consent.policy.privacy-collection-and-use-text=Synthetic privacy",
        "app.consent.policy.marketing-text=Synthetic marketing"
})
class SignupPolicyBindingIntegrationTest {
    @Autowired UserService signup;
    @Autowired UtilService capabilities;
    @Autowired UserRepository users;
    @Autowired JdbcTemplate jdbc;
    @MockitoBean EmailService mail;

    @Test
    void b2RequiresExplicitAgeAndCurrentConsentBeforeRegistrationAndMail() throws Exception {
        new org.springframework.jdbc.datasource.init.ResourceDatabasePopulator(
                new org.springframework.core.io.FileSystemResource("scripts/database/manual-wi20261212-011-b2-trial.sql"))
                .execute(jdbc.getDataSource());
        var json = new ObjectMapper();
        var policies = capabilities.getPublicCapabilities().signupPolicies();
        var req = new RegisterRequest();
        req.setEmail("age-test@example.invalid");
        req.setNickname("agecheck");
        req.setPassword("Sample-Password1!");
        req.setPhonePersonal("010-5555-0991");
        req.setJob(UserJob.EDITOR);
        req.setUserType(UserType.INDIVIDUAL);
        req.setTermsAgreed(true);
        req.setPrivacyAgreed(true);
        req.setTermsVersion(policies.terms().version());
        req.setPrivacyVersion(policies.privacy().version());
        try (var marker = mockStatic(B2TestRelease.class)) {
            marker.when(B2TestRelease::packaged).thenReturn(true);
            assertThatThrownBy(() -> signup.register(req)).isInstanceOf(BusinessException.class);
            for (var raw : java.util.List.of("null", "false", "1", "\"true\"")) {
                json.readerForUpdating(req).readValue("{\"ageConfirmed\":" + raw + "}");
                assertThatThrownBy(() -> signup.register(req)).isInstanceOf(BusinessException.class);
            }
            json.readerForUpdating(req).readValue("{\"ageConfirmed\":true}");
            req.setTermsAgreed(false);
            assertThatThrownBy(() -> signup.register(req)).isInstanceOf(BusinessException.class);
            req.setTermsAgreed(true);
            req.setPrivacyAgreed(false);
            assertThatThrownBy(() -> signup.register(req)).isInstanceOf(BusinessException.class);
            req.setPrivacyAgreed(true);
            req.setTermsVersion("stale");
            assertThatThrownBy(() -> signup.register(req)).isInstanceOf(BusinessException.class);
            assertThat(users.findByEmail(req.getEmail())).isEmpty();
            verifyNoInteractions(mail);
            req.setTermsVersion(policies.terms().version());
            var registered = signup.register(req);
            verify(mail).sendVerificationEmail(any());
            assertThat(jdbc.queryForList("select policy_version from user_consents where user_id = ?", String.class, registered.id()))
                    .containsExactlyInAnyOrder(policies.terms().version(), policies.privacy().version());
        }
    }

    @Test
    void b2CannotCreateAnAccountThroughOAuthWithoutTheForm() {
        var client = mock(RestClient.class);
        var accounts = mock(SocialAccountRepository.class);
        var members = mock(UserRepository.class);
        var oauth = new OAuth2Service(members, accounts, client);
        try (var marker = mockStatic(B2TestRelease.class)) {
            marker.when(B2TestRelease::packaged).thenReturn(true);
            for (var provider : SocialProvider.values()) {
                assertThatThrownBy(() -> oauth.processSocialLogin(provider, "fixture", "fixture"))
                        .isInstanceOf(BusinessException.class);
            }
            verifyNoInteractions(client, accounts, members);
        }
    }

    @Test
    void staleRequiredMissingAndOptedInVersionsRollbackBeforeMailThenCurrentSnapshotIsStored() {
        SignupPolicies published = capabilities.getPublicCapabilities().signupPolicies();
        assertThat(published.terms().text()).isEqualTo("Synthetic terms");
        assertThat(published.terms().version()).matches("v1@[0-9a-f]{64}");
        assertThat(published.privacy().version()).isNotEqualTo(published.terms().version());
        RegisterRequest req = new RegisterRequest();
        req.setEmail("terms-test@example.invalid");
        req.setNickname("policytest");
        req.setPassword("Sample-Password1!");
        req.setPhonePersonal("010-5555-0987");
        req.setJob(UserJob.EDITOR);
        req.setUserType(UserType.INDIVIDUAL);
        req.setTermsAgreed(true);
        req.setPrivacyAgreed(true);
        req.setTermsVersion(published.terms().version());

        assertThatThrownBy(() -> signup.register(req)).isInstanceOf(BusinessException.class);
        req.setPrivacyVersion("old");
        assertThatThrownBy(() -> signup.register(req)).isInstanceOf(BusinessException.class);
        req.setPrivacyVersion(published.privacy().version());
        req.setMarketingAgreed(true);
        req.setMarketingVersion("stale");
        assertThatThrownBy(() -> signup.register(req)).isInstanceOf(BusinessException.class);
        assertThat(users.findByEmail(req.getEmail())).isEmpty();
        verifyNoInteractions(mail);
        req.setMarketingAgreed(false);
        req.setMarketingVersion(null);
        var user = signup.register(req);
        var recorded = jdbc.queryForList("select policy_version from user_consents where user_id = ?", String.class, user.id());
        assertThat(recorded).containsExactlyInAnyOrder(published.terms().version(), published.privacy().version());

        req.setEmail("second-policy-test@example.invalid");
        req.setNickname("policytest2");
        req.setPhonePersonal("010-5555-0988");
        req.setMarketingAgreed(true);
        req.setMarketingVersion(published.marketing().version());
        var optedIn = signup.register(req);
        assertThat(jdbc.queryForList("select policy_version from user_consents where user_id = ?", String.class, optedIn.id()))
                .containsExactlyInAnyOrder(published.terms().version(), published.privacy().version(), published.marketing().version());
    }
}
