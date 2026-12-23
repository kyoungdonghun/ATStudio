package com.atstudio.atstudio.dto.payment;

import com.atstudio.atstudio.entity.enums.BillingAgreementStatus;
import com.atstudio.atstudio.entity.enums.BillingCycle;
import com.atstudio.atstudio.entity.enums.PaymentProviderType;
import com.atstudio.atstudio.entity.enums.PaymentPurpose;

import java.math.BigDecimal;
import java.time.LocalDate;
import java.time.LocalDateTime;

public record BillingAgreementPrepareResponse(
        String orderId,
        PaymentProviderType provider,
        PaymentPurpose purpose,
        BillingAgreementStatus agreementStatus,
        Long subscriptionId,
        BillingCycle billingCycle,
        BigDecimal amount,
        String currency,
        LocalDateTime expiresAt,
        LocalDate expectedNextBillingDate,
        BillingAgreementCheckoutResponse checkout,
        @com.fasterxml.jackson.annotation.JsonInclude(com.fasterxml.jackson.annotation.JsonInclude.Include.NON_NULL)
        PurchaseQuote purchaseQuote
) {
    public BillingAgreementPrepareResponse(String orderId, PaymentProviderType provider, PaymentPurpose purpose,
            BillingAgreementStatus agreementStatus, Long subscriptionId, BillingCycle billingCycle,
            BigDecimal amount, String currency, LocalDateTime expiresAt, LocalDate expectedNextBillingDate,
            BillingAgreementCheckoutResponse checkout) {
        this(orderId, provider, purpose, agreementStatus, subscriptionId, billingCycle, amount, currency,
                expiresAt, expectedNextBillingDate, checkout, null);
    }
}
