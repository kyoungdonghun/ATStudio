package com.atstudio.atstudio.controller;

import com.atstudio.atstudio.common.dto.ResponseDTO;
import com.atstudio.atstudio.entity.SubscriptionPriceDecision.Choice;
import com.atstudio.atstudio.entity.enums.BillingCycle;
import com.atstudio.atstudio.security.CustomUserDetails;
import com.atstudio.atstudio.service.PricingConsentService;
import com.atstudio.atstudio.service.PricingConsentService.Offer;
import jakarta.validation.Valid;
import jakarta.validation.constraints.*;
import lombok.RequiredArgsConstructor;
import org.springframework.security.access.prepost.PreAuthorize;
import org.springframework.security.core.annotation.AuthenticationPrincipal;
import org.springframework.web.bind.annotation.*;
import java.math.BigDecimal;
import java.time.LocalDate;

@RestController
@RequiredArgsConstructor
@org.springframework.boot.autoconfigure.condition.ConditionalOnProperty(
        name = "app.listening.enabled", havingValue = "false", matchIfMissing = true)
public class SubscriptionPricingController {
    private final PricingConsentService pricing;
    public record Schedule(@NotNull BillingCycle cycle, @NotNull @Positive BigDecimal amount,
                           @NotNull LocalDate effectiveOn) {}
    public record Decision(@NotNull Choice choice, Long decisionVersion) {}

    @PostMapping("/api/admin/subscriptions/{planId}/price-changes")
    @PreAuthorize("hasRole('ADMIN')")
    public ResponseDTO<Offer> schedule(@AuthenticationPrincipal CustomUserDetails actor,
                                       @PathVariable long planId, @Valid @RequestBody Schedule req) {
        return ResponseDTO.<Offer>withSingleData().data(pricing.schedule(actor.getId(), planId,
                req.cycle(), req.amount(), req.effectiveOn())).build();
    }

    @GetMapping("/api/user-subscriptions/me/price-changes")
    @PreAuthorize("hasRole('USER')")
    public ResponseDTO<Offer> mine(@AuthenticationPrincipal CustomUserDetails actor) {
        return ResponseDTO.<Offer>withAll().dataList(pricing.mine(actor.getId())).build();
    }

    @PostMapping("/api/user-subscriptions/me/price-changes/{changeId}/decision")
    @PreAuthorize("hasRole('USER')")
    public ResponseDTO<Offer> decide(@AuthenticationPrincipal CustomUserDetails actor,
                                    @PathVariable long changeId, @Valid @RequestBody Decision req) {
        return ResponseDTO.<Offer>withSingleData().data(pricing.decide(
                actor.getId(), changeId, req.choice(), req.decisionVersion())).build();
    }
}
