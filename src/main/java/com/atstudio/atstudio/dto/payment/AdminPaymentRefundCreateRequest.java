package com.atstudio.atstudio.dto.payment;

import com.atstudio.atstudio.entity.enums.PaymentRefundReasonCode;
import jakarta.validation.constraints.DecimalMin;
import jakarta.validation.constraints.NotNull;
import jakarta.validation.constraints.Size;

import java.math.BigDecimal;

public record AdminPaymentRefundCreateRequest(
        @NotNull Long subscriptionPaymentId,
        @NotNull @DecimalMin(value = "1.00") BigDecimal amount,
        @NotNull PaymentRefundReasonCode reasonCode,
        @Size(max = 500) String reasonNote,
        Review review
) {
    public AdminPaymentRefundCreateRequest(Long paymentId, BigDecimal amount,
                                            PaymentRefundReasonCode reason, String note) {
        this(paymentId, amount, reason, note, null);
    }

    public record Review(String caseRef, String evidenceRef, java.time.LocalDateTime receivedKst,
                         BigDecimal usedExtras, boolean noSubsequentUseConfirmed) {
        public Review {
            // Match DATETIME(6) without rounding the receipt into the next calendar day.
            if (receivedKst != null) receivedKst = receivedKst.truncatedTo(java.time.temporal.ChronoUnit.MICROS);
        }
    }
}
