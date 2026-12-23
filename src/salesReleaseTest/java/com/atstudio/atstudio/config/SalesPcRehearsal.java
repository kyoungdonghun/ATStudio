package com.atstudio.atstudio.config;

import com.atstudio.atstudio.service.payment.provider.recurring.*;
import com.atstudio.atstudio.service.payment.provider.refund.PaymentRefundProviderCommand;
import com.atstudio.atstudio.service.payment.provider.refund.PaymentRefundProviderResult;
import org.springframework.aop.support.AopUtils;
import org.springframework.beans.factory.support.AbstractBeanDefinition;

import java.math.BigDecimal;
import java.time.OffsetDateTime;
import java.util.concurrent.atomic.AtomicBoolean;

/** Compiled outside the executable archive. All provider I/O stays in memory. */
public final class SalesPcRehearsal {
    private SalesPcRehearsal() {}

    public static void main(String[] args) throws Exception {
        var inputs = System.getenv();
        require(args.length == 0 && "test_ck_offline_stub".equals(inputs.get("ATS_PC_CLIENT_KEY"))
                && "test_sk_offline_stub".equals(inputs.get("ATS_PC_SECRET_KEY"))
                && "offline.test.141@gmail.com".equals(inputs.get("ATS_PC_GMAIL")));
        var app = SalesPcTest.application(SalesPcTest.ID, inputs);
        app.addInitializers(context -> context.addBeanFactoryPostProcessor(factory -> {
            var definition = (AbstractBeanDefinition) factory.getBeanDefinition("tossBillingProvider");
            require(TossBillingProvider.class.getName().equals(definition.getBeanClassName()));
            definition.setBeanClass(OfflineBilling.class);
            definition.setInstanceSupplier(() -> new OfflineBilling(factory.getBean(PaymentProperties.class)));
        }));
        try (var context = app.run()) {
            require(AopUtils.getTargetClass(context.getBean(TossBillingProvider.class)) == OfflineBilling.class);
            System.out.println("WI141_OFFLINE_READY");
            System.in.read();
        } catch (Throwable failure) {
            for (Throwable cause = failure; cause != null; cause = cause.getCause()) {
                System.out.println("WI141_CAUSE " + cause.getClass().getSimpleName());
                for (var frame : cause.getStackTrace()) {
                    if (frame.getClassName().startsWith("com.atstudio.atstudio.")) {
                        System.out.println("WI141_FRAME " + frame.getFileName() + " " + frame.getLineNumber());
                        break;
                    }
                }
            }
            System.exit(1);
        }
    }

    static class OfflineBilling extends TossBillingProvider {
        private final AtomicBoolean issue = new AtomicBoolean();
        private final AtomicBoolean paid = new AtomicBoolean();
        private String customer;

        OfflineBilling(PaymentProperties payment) { super(payment); }

        @Override public BillingAgreementConfirmResult confirmAgreement(BillingAgreementConfirmCommand command) {
            System.out.println("WI141_ISSUE");
            require(issue.compareAndSet(false, true) && "mock-pc-141".equals(command.authKey()));
            customer = command.providerCustomerKey();
            return BillingAgreementConfirmResult.success("pc-stub-key", "CARD", "masked", "{}");
        }

        @Override public BillingChargeResult charge(BillingChargeCommand command) {
            System.out.println("WI141_CHARGE");
            require(paid.compareAndSet(false, true) && issue.get() && customer.equals(command.providerCustomerKey())
                    && "pc-stub-key".equals(command.billingKey()) && command.customerEmail() == null
                    && command.customerName() == null && command.amount().compareTo(BigDecimal.valueOf(9900)) == 0
                    && command.orderId().matches("ATS-BILL-[0-9]{8}-[A-F0-9]{8}")
                    && command.idempotencyKey().equals("billing-initial-" + command.orderId() + "-attempt-1"));
            return BillingChargeResult.success("pc-stub-tx", "CARD", "masked", """
                    {"approvedAt":"%s","method":"CARD","paymentKey":"pc-stub-tx","orderId":"%s",
                     "status":"DONE","totalAmount":9900}
                    """.formatted(OffsetDateTime.now(), command.orderId()));
        }

        @Override public BillingAgreementCancelResult cancelAgreement(BillingAgreementCancelCommand command) {
            throw unexpected();
        }
        @Override public ProviderPaymentLookupResult findPaymentByOrderId(String orderId) { throw unexpected(); }
        @Override public PaymentRefundProviderResult cancelPayment(PaymentRefundProviderCommand command) {
            throw unexpected();
        }
    }

    private static void require(boolean ok) {
        if (!ok) throw unexpected();
    }

    private static IllegalStateException unexpected() {
        System.out.println("WI141_REFUSED");
        return new IllegalStateException("Offline PC fixture boundary");
    }
}
