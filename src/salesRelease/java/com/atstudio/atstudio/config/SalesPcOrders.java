package com.atstudio.atstudio.config;

import com.atstudio.atstudio.service.BillingAgreementApplicationService;
import com.atstudio.atstudio.service.SalesOrderEvidence;
import com.atstudio.atstudio.service.SalesTestConfirmation;
import com.atstudio.atstudio.service.mail.SalesTestReceipt;
import com.atstudio.atstudio.service.payment.provider.recurring.TossBillingProvider;
import org.springframework.aop.framework.Advised;
import org.springframework.aop.support.DefaultPointcutAdvisor;
import org.springframework.beans.factory.SmartInitializingSingleton;
import org.springframework.beans.factory.config.BeanDefinition;
import org.springframework.context.support.GenericApplicationContext;

import java.util.Arrays;
import java.util.List;

/** Called explicitly from the PC TEST initializer. No registration in other modes. */
final class SalesPcOrders {
    private SalesPcOrders() {}

    static void register(GenericApplicationContext context, String gmail, boolean adultAttested,
                         String clientSha256, String secretSha256) {
        context.registerBean(SalesTestReceipt.class);
        var guard = new SalesTestConfirmation(context, gmail, adultAttested, clientSha256, secretSha256,
                (owner, order) -> {
                    // A committed purchase stays committed even if the receipt needs review.
                    try {
                        var status = context.getBean(SalesTestReceipt.class).dispatch(owner, order, gmail);
                        System.out.println("ATS_PC_RECEIPT_" + status.name());
                    } catch (RuntimeException unavailable) {
                        System.out.println("ATS_PC_RECEIPT_REVIEW");
                    }
                });
        var advisor = guard.advisor();
        context.registerBean("pcTestOrderGuard", DefaultPointcutAdvisor.class, () -> advisor,
                bean -> bean.setRole(BeanDefinition.ROLE_INFRASTRUCTURE));
        context.registerBean("pcTestOrderStartup", SmartInitializingSingleton.class, () -> () -> {
            guard.verifyMerchant();
            for (var type : List.of(BillingAgreementApplicationService.class, SalesOrderEvidence.class,
                    TossBillingProvider.class)) {
                if (!(context.getBean(type) instanceof Advised proxy)
                        || !Arrays.asList(proxy.getAdvisors()).contains(advisor)) {
                    throw new IllegalStateException("PC TEST order guard missing");
                }
            }
        }, bean -> bean.setLazyInit(false));
    }
}
