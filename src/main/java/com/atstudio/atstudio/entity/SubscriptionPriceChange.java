package com.atstudio.atstudio.entity;

import com.atstudio.atstudio.entity.enums.BillingCycle;
import jakarta.persistence.*;
import lombok.*;
import java.math.BigDecimal;
import java.time.LocalDate;

@Entity
@Table(name = "subscription_price_changes", uniqueConstraints =
        @UniqueConstraint(columnNames = {"subscription_id", "billing_cycle", "effective_on"}))
@Getter @Builder @AllArgsConstructor @NoArgsConstructor(access = AccessLevel.PROTECTED)
public class SubscriptionPriceChange {
    @Id @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;
    @ManyToOne(fetch = FetchType.LAZY, optional = false)
    @JoinColumn(name = "subscription_id", nullable = false, updatable = false)
    private Subscription subscription;
    @Enumerated(EnumType.STRING) @Column(name = "billing_cycle", nullable = false, length = 10, updatable = false)
    private BillingCycle billingCycle;
    @Column(nullable = false, precision = 10, scale = 2, updatable = false)
    private BigDecimal previousAmount;
    @Column(nullable = false, precision = 10, scale = 2, updatable = false)
    private BigDecimal newAmount;
    @Column(name = "effective_on", nullable = false, updatable = false)
    private LocalDate effectiveOn;
    @Column(nullable = false, updatable = false)
    private Long announcedBy;

    public boolean acceptsDecisionOn(LocalDate date) {
        return !date.isBefore(effectiveOn.minusDays(30)) && date.isBefore(effectiveOn);
    }
}
