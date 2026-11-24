package com.atstudio.atstudio.service;

import com.atstudio.atstudio.common.exception.BusinessException;
import com.atstudio.atstudio.config.ConsentPolicyProperties.SignupPolicies;
import com.atstudio.atstudio.dto.user.RegisterRequest;
import com.atstudio.atstudio.entity.enums.UserJob;
import com.atstudio.atstudio.entity.enums.UserType;
import com.atstudio.atstudio.repository.UserRepository;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.test.context.bean.override.mockito.MockitoBean;

import static org.assertj.core.api.Assertions.*;
import static org.mockito.Mockito.*;

@SpringBootTest(properties = {
        "spring.datasource.url=jdbc:h2:mem:boundSignup", "spring.jpa.hibernate.ddl-auto=create-drop",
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
