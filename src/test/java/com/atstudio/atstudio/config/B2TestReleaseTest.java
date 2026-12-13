package com.atstudio.atstudio.config;

import java.net.URL;
import java.net.URLClassLoader;
import java.nio.file.Path;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.ValueSource;
import org.springframework.boot.context.properties.EnableConfigurationProperties;
import org.springframework.boot.test.context.TestConfiguration;
import org.springframework.boot.test.context.runner.ApplicationContextRunner;

import static org.assertj.core.api.Assertions.assertThat;

class B2TestReleaseTest {
    @TestConfiguration(proxyBeanMethods = false)
    @EnableConfigurationProperties({PaymentProperties.class, ConsentPolicyProperties.class,
            ListeningProperties.class, PasswordLoginProperties.class})
    static class Binding {}

    private final ApplicationContextRunner runner = new ApplicationContextRunner()
            .withUserConfiguration(Binding.class, B2TestRelease.class)
            .withPropertyValues(
                    "app.payment.toss.client-key=test_ck_fixture",
                    "app.payment.toss.secret-key=test_sk_fixture",
                    "app.payment.billing.active-key-id=fixture",
                    "app.payment.billing.encryption-keys[0].id=fixture",
                    "app.payment.billing.encryption-keys[0].secret=local_fixture_only",
                    "app.payment.billing.auth-success-url=https://atmusic.co.kr/subscriptions/checkout/success",
                    "app.payment.billing.auth-fail-url=https://atmusic.co.kr/subscriptions/checkout/fail",
                    "app.mail.base-url=https://atmusic.co.kr",
                    "app.mail.transport=smtp",
                    "app.mail.smtp-external-delivery=true",
                    "spring.mail.properties.mail.smtp.auth=true",
                    "app.mail.billing.enabled=true",
                    "app.mail.billing.dispatch-enabled=true",
                    "app.consent.policy.bind-at-signup=true",
                    "app.consent.policy.terms-of-service-text=fixture",
                    "app.consent.policy.privacy-collection-and-use-text=fixture",
                    "app.consent.policy.marketing-text=fixture");

    private URLClassLoader rehearsal() throws Exception {
        URL resources = Path.of("src/b2Test/resources").toUri().toURL();
        return new URLClassLoader(new URL[]{resources}, getClass().getClassLoader());
    }

    @Test
    void ordinaryArchiveRetainsItsExistingConfiguration() {
        assertThat(B2TestRelease.packaged()).isFalse();
        runner.withPropertyValues("app.payment.toss.secret-key=")
                .run(context -> assertThat(context).hasNotFailed().doesNotHaveBean(B2TestRelease.class));
    }

    @Test
    void guardedArchiveAcceptsTheExpectedBoundProperties() throws Exception {
        try (var loader = rehearsal()) {
            runner.withClassLoader(loader).run(context ->
                    assertThat(context).hasNotFailed().hasSingleBean(B2TestRelease.class));
        }
    }

    @ParameterizedTest
    @ValueSource(strings = {
            "app.payment.toss.client-key=live_ck_fixture", "app.payment.toss.secret-key=live_sk_fixture",
            "app.payment.toss.client-key=test_sk_fixture", "app.payment.toss.secret-key=",
            "app.payment.billing.auth-success-url=https://example.invalid",
            "app.payment.billing.auth-fail-url=https://example.invalid",
            "app.payment.billing.issue-url=https://example.invalid",
            "app.payment.billing.charge-url=https://example.invalid",
            "app.payment.billing.delete-url=https://example.invalid",
            "app.payment.billing.payment-lookup-by-order-id-url=https://example.invalid",
            "app.payment.toss.cancel-url=https://example.invalid",
            "app.mail.base-url=http://localhost", "app.mail.billing.enabled=false",
            "app.mail.smtp-external-delivery=false", "spring.mail.properties.mail.smtp.auth=false",
            "app.mail.billing.enabled=on", "app.mail.billing.dispatch-enabled=yes",
            "app.mail.billing.dispatch-enabled=false", "app.mail.transport=ncp",
            "app.background-tasks.audio-only=true", "app.background-tasks.enabled=false",
            "app.listening.enabled=true", "app.listening.pilot-enabled=true",
            "app.auth.password-login.enabled=false", "app.consent.policy.bind-at-signup=false"
    })
    void packagedGuardRejectsIncorrectEffectiveOverride(String override) throws Exception {
        try (var loader = rehearsal()) {
            runner.withClassLoader(loader).withPropertyValues(override).run(context -> {
                assertThat(context).hasFailed();
                assertThat(context.getStartupFailure()).hasRootCauseInstanceOf(IllegalStateException.class)
                        .hasStackTraceContaining("B2 requires");
                assertThat(context.getStartupFailure().getMessage()).doesNotContain("live_sk_fixture");
            });
        }
    }
}
