package com.atstudio.atstudio.entity;

import jakarta.persistence.*;
import lombok.*;
import java.time.LocalDateTime;

@Entity
@Table(name = "subscription_price_decisions", indexes =
        @Index(name = "idx_price_decision_owner_change", columnList = "owner_id,change_id,id"))
@Getter @Builder @AllArgsConstructor @NoArgsConstructor(access = AccessLevel.PROTECTED)
public class SubscriptionPriceDecision {
    public enum Choice { ACCEPT, DECLINE, WITHDRAW, NEW_CHECKOUT, PLAN_SELECTION }
    @Id @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;
    @ManyToOne(fetch = FetchType.LAZY, optional = false)
    @JoinColumn(name = "change_id", nullable = false, updatable = false)
    private SubscriptionPriceChange change;
    @Column(name = "owner_id", nullable = false, updatable = false)
    private Long ownerId;
    @Enumerated(EnumType.STRING) @Column(nullable = false, length = 16, updatable = false)
    private Choice choice;
    @Column(nullable = false, updatable = false)
    private LocalDateTime recordedAt;
    @Column(length = 100, updatable = false)
    private String checkoutOrder;
}
