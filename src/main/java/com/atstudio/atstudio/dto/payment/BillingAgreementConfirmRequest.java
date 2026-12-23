package com.atstudio.atstudio.dto.payment;

import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.NotNull;
import jakarta.validation.constraints.Size;

import java.math.BigDecimal;

public record BillingAgreementConfirmRequest(
        @NotBlank String orderId,
        @NotBlank String authKey,
        @NotBlank String customerKey,
        @NotNull BigDecimal amount,
        @Size(max = 36) String quoteId
) {
    public BillingAgreementConfirmRequest(String orderId, String authKey, String customerKey, BigDecimal amount) {
        this(orderId, authKey, customerKey, amount, null);
    }
}
