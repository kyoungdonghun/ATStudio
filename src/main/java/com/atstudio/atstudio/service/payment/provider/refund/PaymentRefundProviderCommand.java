package com.atstudio.atstudio.service.payment.provider.refund;

import java.math.BigDecimal;
import java.util.Map;

public record PaymentRefundProviderCommand(
        String providerPaymentKey,
        String orderId,
        BigDecimal amount,
        String reason,
        String idempotencyKey,
        Verification verification
) {
    public PaymentRefundProviderCommand(String paymentKey, String orderId, BigDecimal amount,
                                        String reason, String idempotencyKey) {
        this(paymentKey, orderId, amount, reason, idempotencyKey, null);
    }

    public record Verification(BigDecimal total, BigDecimal balanceAfter, boolean lookupOnly,
                               Map<String, BigDecimal> priorCancellations) {
        public Verification {
            priorCancellations = Map.copyOf(priorCancellations);
        }

        public Verification(BigDecimal total, BigDecimal balanceAfter, boolean lookupOnly) {
            this(total, balanceAfter, lookupOnly, Map.of());
        }
    }
}
