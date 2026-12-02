package com.atstudio.atstudio.entity;

import com.atstudio.atstudio.common.entity.BaseEntity;
import com.atstudio.atstudio.entity.enums.UserType;
import com.atstudio.atstudio.entity.enums.BillingCycle;
import jakarta.persistence.*;
import lombok.*;

import java.math.BigDecimal;
import java.time.LocalDate;
import java.time.ZoneId;
import java.util.ArrayList;
import java.util.Comparator;
import java.util.List;
import java.util.Optional;

@Entity
@Table(name = "subscriptions")
@Getter
@Builder
@NoArgsConstructor(access = AccessLevel.PROTECTED)
@AllArgsConstructor(access = AccessLevel.PRIVATE)
public class Subscription extends BaseEntity {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    @Column(nullable = false, length = 30)
    private String name;

    @Column(columnDefinition = "TEXT")
    private String description;

    @Enumerated(EnumType.STRING)
    @Column(name = "user_type", nullable = false, length = 20)
    private UserType userType;

    @Column(name = "price_monthly", nullable = false, precision = 10, scale = 2)
    private BigDecimal priceMonthly;

    @Column(name = "price_yearly", nullable = false, precision = 10, scale = 2)
    private BigDecimal priceYearly;

    @Column(name = "download_per_day", nullable = false)
    private int downloadPerDay;

    @Column(name = "max_whitelist_channels", nullable = false)
    private int maxWhitelistChannels;

    @Column(name = "max_playlists", nullable = false)
    @Builder.Default
    private int maxPlaylists = 3;

    @Column(name = "is_active", nullable = false)
    @Builder.Default
    private boolean isActive = true;

    @OneToMany(mappedBy = "subscription")
    @Builder.Default
    private List<SubscriptionPriceChange> priceChanges = new ArrayList<>();

    public Optional<SubscriptionPriceChange> priceChangeFor(BillingCycle cycle, LocalDate date) {
        return priceChanges.stream().filter(c -> c.getBillingCycle() == cycle && !c.getEffectiveOn().isAfter(date))
                .max(Comparator.comparing(SubscriptionPriceChange::getEffectiveOn));
    }

    public BigDecimal priceFor(BillingCycle cycle, LocalDate date) {
        return priceChangeFor(cycle, date).map(SubscriptionPriceChange::getNewAmount)
                .orElse(cycle == BillingCycle.MONTHLY ? priceMonthly : priceYearly);
    }

    public BigDecimal priceFor(BillingCycle cycle) {
        return priceFor(cycle, LocalDate.now(ZoneId.of("Asia/Seoul")));
    }

    public BigDecimal getPriceMonthly() { return priceFor(BillingCycle.MONTHLY); }
    public BigDecimal getPriceYearly() { return priceFor(BillingCycle.YEARLY); }
}
