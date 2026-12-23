package com.atstudio.atstudio.service.payment.provider.recurring;

import com.fasterxml.jackson.databind.DeserializationFeature;
import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.fasterxml.jackson.databind.ObjectReader;

import java.io.IOException;
import java.time.Instant;
import java.time.OffsetDateTime;
import java.time.format.DateTimeParseException;
import java.util.Set;

/** Candidate-only boundary shared by direct charges and recovery GETs. */
final class ChargeVerification {
    private static final ObjectReader JSON = new ObjectMapper().reader()
            .with(DeserializationFeature.FAIL_ON_READING_DUP_TREE_KEY)
            .with(DeserializationFeature.FAIL_ON_TRAILING_TOKENS);
    private static final Set<String> DECLINES = Set.of(
            "REJECT_CARD_PAYMENT", "INVALID_CARD_NUMBER", "NOT_ENOUGH_BALANCE");

    private ChargeVerification() {}

    static JsonNode read(String body) throws IOException {
        if (body == null || body.isBlank()) throw new IOException("Missing payment evidence.");
        JsonNode root = JSON.readTree(body);
        if (root == null || !root.isObject()) throw new IOException("Invalid payment evidence.");
        return root;
    }

    static boolean declinedCode(String code) {
        return code != null && DECLINES.contains(code);
    }

    static boolean declined(int status, JsonNode root) {
        return (status == 400 || status == 403) && root.path("code").isTextual()
                && declinedCode(root.get("code").textValue())
                && !root.hasNonNull("billingKey") && !root.hasNonNull("paymentKey") && !root.hasNonNull("approvedAt")
                && !root.hasNonNull("status") && !root.hasNonNull("totalAmount");
    }

    static boolean card(JsonNode root) {
        String method = root.path("method").textValue();
        return "CARD".equals(method) || "카드".equals(method);
    }

    static boolean matches(int status, JsonNode root, String orderId) {
        JsonNode amount = root.path("totalAmount");
        String key = root.path("paymentKey").textValue();
        String approval = root.path("approvedAt").textValue();
        if (status != 200 || !orderId.equals(root.path("orderId").textValue())
                || !"KRW".equals(root.path("currency").textValue()) || !card(root)
                || !"DONE".equals(root.path("status").textValue()) || root.hasNonNull("code")
                || key == null || key.isBlank() || !key.equals(key.strip())
                || !amount.isIntegralNumber() || !amount.canConvertToLong() || amount.longValue() <= 0
                || approval == null) return false;
        try {
            return !OffsetDateTime.parse(approval).toInstant().isAfter(Instant.now());
        } catch (DateTimeParseException invalid) {
            return false;
        }
    }
}
