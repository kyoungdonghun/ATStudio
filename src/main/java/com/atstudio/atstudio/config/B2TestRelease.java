package com.atstudio.atstudio.config;

import com.atstudio.atstudio.service.payment.billing.BillingKeyCrypto;
import org.springframework.boot.autoconfigure.condition.ConditionalOnResource;
import org.springframework.context.annotation.Lazy;
import org.springframework.core.env.Environment;
import org.springframework.stereotype.Component;

/** Enforce the rehearsal contract before the web server or scheduled jobs start. */
@Component
@Lazy(false)
@ConditionalOnResource(resources = "classpath:" + B2TestRelease.MARKER)
public final class B2TestRelease {
    static final String MARKER = "atstudio-b2-test";
    private static final AcceptancePublicUrls SITE = AcceptancePublicUrls.from("https://atmusic.co.kr");

    public static boolean packaged() {
        return B2TestRelease.class.getClassLoader().getResource(MARKER) != null;
    }

    B2TestRelease(PaymentProperties payment, ListeningProperties listening, ConsentPolicyProperties consent,
                  PasswordLoginProperties login, Environment environment) {
        validateProvider(payment);
        BillingKeyCrypto.validateConfiguration(payment);
        if (listening.isEnabled() || listening.isPilotEnabled() || !login.isEnabled()
                || !consent.isBindAtSignup() || consent.getSignupPolicies() == null) {
            throw new IllegalStateException("B2 requires sales signup, bound policies and password login");
        }
        if (!SITE.mailBaseUrl().equals(environment.getProperty("app.mail.base-url"))
                || !"smtp".equals(environment.getProperty("app.mail.transport"))
                || !"true".equalsIgnoreCase(environment.getProperty("app.mail.smtp-external-delivery"))
                || !"true".equalsIgnoreCase(environment.getProperty("spring.mail.properties.mail.smtp.auth"))
                || !"true".equalsIgnoreCase(environment.getProperty("app.mail.billing.enabled"))
                || !"true".equalsIgnoreCase(environment.getProperty("app.mail.billing.dispatch-enabled"))
                || !BackgroundTasksEnabledCondition.isScheduledEnabled(environment)) {
            throw new IllegalStateException("B2 requires the site mail URLs, authenticated relay and dispatch");
        }
    }

    static void validateProvider(PaymentProperties payment) {
        var toss = payment.getToss();
        var billing = payment.getBilling();
        if (toss.getClientKey() == null || !toss.getClientKey().matches("test_ck_[A-Za-z0-9_-]+")
                || toss.getSecretKey() == null || !toss.getSecretKey().matches("test_sk_[A-Za-z0-9_-]+")) {
            throw new IllegalStateException("B2 requires a Toss TEST billing key pair");
        }
        if (!SITE.tossBillingAuthSuccessUrl().equals(billing.getAuthSuccessUrl())
                || !SITE.tossBillingAuthFailUrl().equals(billing.getAuthFailUrl())) {
            throw new IllegalStateException("B2 requires selling-site billing callbacks");
        }
        var defaults = new PaymentProperties.Billing();
        if (!new PaymentProperties.Toss().getCancelUrl().equals(toss.getCancelUrl())
                || !defaults.getIssueUrl().equals(billing.getIssueUrl())
                || !defaults.getChargeUrl().equals(billing.getChargeUrl())
                || !defaults.getDeleteUrl().equals(billing.getDeleteUrl())
                || !defaults.getPaymentLookupByOrderIdUrl().equals(billing.getPaymentLookupByOrderIdUrl())) {
            throw new IllegalStateException("B2 requires the official Toss endpoints");
        }
    }
}
