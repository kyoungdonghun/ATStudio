package com.atstudio.atstudio.dto.subscription;

import com.atstudio.atstudio.entity.Subscription;

import java.math.BigDecimal;

public record SubscriptionResponse(
        Long id,
        String name,
        String description,
        String userType,
        BigDecimal priceMonthly,
        BigDecimal priceYearly,
        int downloadPerDay,
        int maxWhitelistChannels,
        int maxPlaylists,
        boolean isActive,
        Long monthlyPriceVersion,
        Long yearlyPriceVersion
) {
    public SubscriptionResponse(Long id, String name, String description, String userType,
                                BigDecimal priceMonthly, BigDecimal priceYearly, int downloadPerDay,
                                int maxWhitelistChannels, int maxPlaylists, boolean isActive) {
        this(id, name, description, userType, priceMonthly, priceYearly, downloadPerDay,
                maxWhitelistChannels, maxPlaylists, isActive, null, null);
    }

    public static SubscriptionResponse from(Subscription subscription) {
        var date = java.time.LocalDate.now(java.time.ZoneId.of("Asia/Seoul"));
        return new SubscriptionResponse(
                subscription.getId(),
                subscription.getName(),
                subscription.getDescription(),
                subscription.getUserType().name(),
                subscription.getPriceMonthly(),
                subscription.getPriceYearly(),
                subscription.getDownloadPerDay(),
                subscription.getMaxWhitelistChannels(),
                subscription.getMaxPlaylists(),
                subscription.isActive(),
                subscription.priceChangeFor(com.atstudio.atstudio.entity.enums.BillingCycle.MONTHLY, date)
                        .map(com.atstudio.atstudio.entity.SubscriptionPriceChange::getId).orElse(null),
                subscription.priceChangeFor(com.atstudio.atstudio.entity.enums.BillingCycle.YEARLY, date)
                        .map(com.atstudio.atstudio.entity.SubscriptionPriceChange::getId).orElse(null)
        );
    }
}
