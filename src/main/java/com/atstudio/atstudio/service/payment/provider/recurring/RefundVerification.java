package com.atstudio.atstudio.service.payment.provider.recurring;

import com.atstudio.atstudio.service.payment.provider.refund.PaymentRefundProviderCommand;
import com.fasterxml.jackson.databind.JsonNode;

import java.math.BigDecimal;
import java.util.HashSet;

final class RefundVerification {
    private RefundVerification() {}

    static boolean matches(PaymentRefundProviderCommand command, JsonNode payment) {
        var expected = command.verification();
        var last = payment.path("lastTransactionKey");
        String status = expected.balanceAfter().signum() == 0 ? "CANCELED" : "PARTIAL_CANCELED";
        if (!last.isTextual() || last.asText().isBlank() || last.asText().length() > 200
                || !"KRW".equals(payment.path("currency").textValue())
                || expected.balanceAfter().signum() < 0
                || expected.priorCancellations().containsKey(last.textValue())
                || !status.equals(payment.path("status").textValue())
                || !command.providerPaymentKey().equals(payment.path("paymentKey").textValue())
                || !command.orderId().equals(payment.path("orderId").textValue())
                || !equal(payment.path("totalAmount"), expected.total())
                || !equal(payment.path("balanceAmount"), expected.balanceAfter())
                || !payment.path("cancels").isArray()
                || payment.path("cancels").size() != expected.priorCancellations().size() + 1) {
            return false;
        }
        var seen = new HashSet<String>();
        boolean found = false;
        BigDecimal remaining = expected.total();
        for (var cancel : payment.path("cancels")) {
            String key = cancel.path("transactionKey").textValue();
            var amount = cancel.path("cancelAmount");
            if (key == null || key.isBlank() || !seen.add(key)
                    || !"DONE".equals(cancel.path("cancelStatus").textValue())
                    || !amount.isIntegralNumber() || amount.decimalValue().signum() <= 0) {
                return false;
            }
            remaining = remaining.subtract(amount.decimalValue());
            boolean tagged = command.reason().equals(cancel.path("cancelReason").textValue());
            BigDecimal localAmount = tagged ? command.amount() : expected.priorCancellations().get(key);
            if (key.equals(last.asText()) != tagged || localAmount == null || !equal(amount, localAmount)) {
                return false;
            }
            found |= tagged;
        }
        return found && remaining.compareTo(expected.balanceAfter()) == 0;
    }

    private static boolean equal(JsonNode amount, BigDecimal expected) {
        return amount.isIntegralNumber() && amount.decimalValue().compareTo(expected) == 0;
    }
}
