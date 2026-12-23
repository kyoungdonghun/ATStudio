package com.atstudio.atstudio.config;

import com.atstudio.atstudio.service.BillingAgreementApplicationService;
import com.atstudio.atstudio.service.SalesOrderEvidence;
import com.atstudio.atstudio.service.mail.BillingMailDispatcher;
import com.atstudio.atstudio.service.mail.BillingMailOutbox;
import com.atstudio.atstudio.service.mail.SalesTestReceipt;
import com.atstudio.atstudio.service.payment.provider.recurring.TossBillingProvider;
import org.junit.jupiter.api.Test;
import org.springframework.aop.framework.autoproxy.DefaultAdvisorAutoProxyCreator;
import org.springframework.context.support.GenericApplicationContext;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.mock.env.MockEnvironment;
import org.springframework.transaction.PlatformTransactionManager;

import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.util.HexFormat;

import static org.assertj.core.api.Assertions.*;
import static org.mockito.Mockito.mock;

class SalesPcOrdersTest {
    private static final String CLIENT = "test_ck_offline_fixture";
    private static final String SECRET = "test_sk_offline_fixture";

    private static String pin(String value) throws Exception {
        return HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(value.getBytes(StandardCharsets.UTF_8)));
    }

    private static GenericApplicationContext setup(boolean proxy, boolean scheduling) throws Exception {
        var context = new GenericApplicationContext();
        context.setEnvironment(new MockEnvironment().withProperty("app.background-tasks.enabled", String.valueOf(scheduling))
                .withProperty("sales.pc.usage-date", SalesPcTest.today()));
        context.getBeanFactory().registerResolvableDependency(org.springframework.context.ApplicationContext.class, context);
        if (proxy) context.registerBean(DefaultAdvisorAutoProxyCreator.class, () -> {
            var creator = new DefaultAdvisorAutoProxyCreator();
            creator.setProxyTargetClass(true);
            return creator;
        });
        var payment = new PaymentProperties();
        payment.getToss().setClientKey(CLIENT);
        payment.getToss().setSecretKey(SECRET);
        payment.getBilling().setAuthSuccessUrl(SalesPcTest.ORIGIN + "/subscriptions/checkout/success");
        payment.getBilling().setAuthFailUrl(SalesPcTest.ORIGIN + "/subscriptions/checkout/fail");
        context.registerBean(PaymentProperties.class, () -> payment);
        context.registerBean(TossBillingProvider.class, () -> new TossBillingProvider(payment));
        context.registerBean(SalesOrderEvidence.class, () -> mock(SalesOrderEvidence.class));
        context.registerBean(BillingAgreementApplicationService.class, () -> mock(BillingAgreementApplicationService.class));
        context.registerBean(JdbcTemplate.class, () -> mock(JdbcTemplate.class));
        context.registerBean(PlatformTransactionManager.class, () -> mock(PlatformTransactionManager.class));
        context.registerBean(BillingMailOutbox.class, () -> mock(BillingMailOutbox.class));
        context.registerBean(BillingMailDispatcher.class, () -> mock(BillingMailDispatcher.class));
        SalesPcOrders.register(context, "offline.test.137@gmail.com", true, pin(CLIENT), pin(SECRET));
        return context;
    }

    @Test void startupRequiresTheAdvisorOnAllThreeBoundaries() throws Exception {
        try (var context = setup(true, false)) {
            context.refresh();
            assertThat(context.getBean(TossBillingProvider.class).isLookupConfigured()).isFalse();
            assertThat(context.getBeanNamesForType(SalesTestReceipt.class)).hasSize(1);
        }
    }

    @Test void refusesMissingProxiesAndScheduling() throws Exception {
        try (var bare = setup(false, false); var scheduled = setup(true, true)) {
            assertThatThrownBy(bare::refresh).hasMessageContaining("PC TEST order guard missing");
            assertThatThrownBy(scheduled::refresh).hasMessageContaining("Restricted TEST order unavailable");
        }
    }
}
