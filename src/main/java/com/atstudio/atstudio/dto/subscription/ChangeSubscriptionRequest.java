package com.atstudio.atstudio.dto.subscription;

import com.atstudio.atstudio.entity.enums.BillingCycle;
import jakarta.validation.constraints.NotNull;

public record ChangeSubscriptionRequest(
        @NotNull Long subscriptionId,
        @NotNull BillingCycle billingCycle,
        Long priceVersion,
        java.math.BigDecimal quotedAmount,
        java.math.BigDecimal quotedProratedAmount
) {
    public ChangeSubscriptionRequest(Long subscriptionId, BillingCycle billingCycle,
                                     Long priceVersion, java.math.BigDecimal quotedAmount) {
        this(subscriptionId, billingCycle, priceVersion, quotedAmount, null);
    }

    public ChangeSubscriptionRequest(Long subscriptionId, BillingCycle billingCycle) {
        this(subscriptionId, billingCycle, null, null);
    }
}
