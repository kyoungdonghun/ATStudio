package com.atstudio.atstudio.dto.subscription;

import com.atstudio.atstudio.entity.enums.BillingCycle;
import jakarta.validation.constraints.NotNull;

public record ChangeSubscriptionRequest(
        @NotNull Long subscriptionId,
        @NotNull BillingCycle billingCycle,
        Long priceVersion,
        java.math.BigDecimal quotedAmount
) {
    public ChangeSubscriptionRequest(Long subscriptionId, BillingCycle billingCycle) {
        this(subscriptionId, billingCycle, null, null);
    }
}
