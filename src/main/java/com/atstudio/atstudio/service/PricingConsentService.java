package com.atstudio.atstudio.service;

import com.atstudio.atstudio.common.exception.*;
import com.atstudio.atstudio.entity.*;
import com.atstudio.atstudio.entity.enums.*;
import com.atstudio.atstudio.repository.*;
import com.atstudio.atstudio.service.mail.BillingMailEvent;
import lombok.RequiredArgsConstructor;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.context.ApplicationEventPublisher;
import org.springframework.data.domain.PageRequest;
import org.springframework.scheduling.annotation.Scheduled;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.math.BigDecimal;
import java.time.*;
import java.util.*;

import static com.atstudio.atstudio.entity.SubscriptionPriceDecision.Choice;

@Service
@RequiredArgsConstructor
@Transactional(readOnly = true)
public class PricingConsentService extends B2TrialWorker.TransactionalWorker {
    private static final ZoneId SEOUL = ZoneId.of("Asia/Seoul");
    private final SubscriptionRepository plans;
    private final UserSubscriptionRepository members;
    private final BillingAgreementRepository agreements;
    private final SubscriptionPriceChangeRepository changes;
    private final SubscriptionPriceDecisionRepository decisions;
    private final ApplicationEventPublisher events;
    @Value("${app.mail.billing.enabled:false}") private boolean mailEnabled;
    @Value("${app.listening.enabled:false}") private boolean listeningMode;

    public record Offer(long id, String plan, BillingCycle cycle, BigDecimal previousAmount, BigDecimal newAmount,
                        LocalDate effectiveOn, Choice decision, boolean canAccept) {}

    @Transactional
    public Offer schedule(long operator, long planId, BillingCycle cycle, BigDecimal amount, LocalDate effectiveOn) {
        LocalDate today = LocalDate.now(SEOUL);
        Subscription plan = plans.findByIdForUpdate(planId).orElseThrow(PricingConsentService::invalid);
        if (!mailEnabled || listeningMode || !plan.isActive() || cycle == null || amount == null || amount.signum() <= 0
                || amount.stripTrailingZeros().scale() > 0 || amount.compareTo(new BigDecimal("99999999")) > 0
                || effectiveOn == null || !effectiveOn.isAfter(today) || effectiveOn.isAfter(today.plusDays(30))) {
            throw invalid();
        }
        BigDecimal previous = plan.priceFor(cycle, today);
        if (amount.compareTo(previous) <= 0 || plan.getPriceChanges().stream()
                .anyMatch(c -> c.getBillingCycle() == cycle && c.getEffectiveOn().isAfter(today))) throw invalid();
        SubscriptionPriceChange change = changes.saveAndFlush(SubscriptionPriceChange.builder()
                .subscription(plan).billingCycle(cycle).previousAmount(previous).newAmount(amount)
                .announcedBy(operator).effectiveOn(effectiveOn).build());
        plan.getPriceChanges().add(change);
        capture(change, today);
        return offer(change, null, today);
    }

    public List<Offer> mine(long owner) {
        LocalDate today = LocalDate.now(SEOUL);
        return members.findByUser_Id(owner).filter(s -> eligible(s, today))
                .filter(s -> agreements.findByUserAndProvider(s.getUser(), PaymentProviderType.TOSS).isPresent())
                .map(s -> relevant(s, today).stream().map(c -> offer(c, latest(owner, c), today)).toList())
                .orElse(List.of());
    }

    @Transactional
    public Offer decide(long owner, long changeId, Choice choice) {
        if (choice != Choice.ACCEPT && choice != Choice.DECLINE && choice != Choice.WITHDRAW) throw invalid();
        agreements.findByUserIDAndProviderForUpdate(owner, PaymentProviderType.TOSS)
                .orElseThrow(PricingConsentService::invalid);
        UserSubscription current = members.findByUserIDForUpdate(owner).orElseThrow(PricingConsentService::invalid);
        LocalDateTime now = LocalDateTime.now(SEOUL);
        LocalDate today = now.toLocalDate();
        if (!eligible(current, today)) throw invalid();
        SubscriptionPriceChange change = relevant(current, today).stream().filter(c -> c.getId() == changeId)
                .findFirst().orElseThrow(PricingConsentService::invalid);
        Choice prior = latest(owner, change);
        if (choice == prior) return offer(change, prior, today);
        if (choice == Choice.WITHDRAW ? !approved(prior) : !change.acceptsDecisionOn(today)) throw invalid();
        var row = record(owner, change, choice, now, null);
        if (mailEnabled) {
            String result = switch (choice) {
                case ACCEPT -> "변경 요금에 동의했습니다.";
                case DECLINE -> "변경 요금에 동의하지 않았습니다.";
                case WITHDRAW -> "변경 요금 동의를 철회했습니다. 이후 새 결제 요청에는 적용되지 않습니다.";
                default -> throw invalid();
            };
            events.publishEvent(new BillingMailEvent(owner, BillingMailEvent.Kind.CHANGE_CONFIRMED,
                    "price-decision-" + row.getId(), terms(change) + "\n" + result));
        }
        return offer(change, choice, today);
    }

    // Called under the agreement lock, before either initial or repeated renewal provider submissions.
    public boolean permits(UserSubscription current, LocalDate period) {
        return current.renewalSubscription().priceChangeFor(current.renewalBillingCycle(), period)
                .map(c -> approved(latest(current.getUser().getId(), c))).orElse(true);
    }

    // A newly purchased contract at the displayed price has a separate, order-backed provenance.
    void recordNewCheckout(PaymentOrder order, LocalDateTime now) {
        if (order.getPurpose() != PaymentPurpose.SUBSCRIBE) return;
        order.getSubscription().priceChangeFor(order.getBillingCycle(), now.toLocalDate())
                .filter(c -> c.getNewAmount().compareTo(order.getAmount()) == 0)
                .ifPresent(c -> record(order.getUser().getId(), c, Choice.NEW_CHECKOUT, now, order.getOrderId()));
    }

    private SubscriptionPriceDecision record(long owner, SubscriptionPriceChange c, Choice choice,
                                             LocalDateTime now, String order) {
        return decisions.save(SubscriptionPriceDecision.builder().change(c).ownerId(owner)
                .choice(choice).recordedAt(now).checkoutOrder(order).build());
    }

    private Choice latest(long owner, SubscriptionPriceChange c) {
        return decisions.findFirstByOwnerIdAndChange_IdOrderByIdDesc(owner, c.getId())
                .map(SubscriptionPriceDecision::getChoice).orElse(null);
    }

    private static boolean approved(Choice choice) {
        return choice == Choice.ACCEPT || choice == Choice.NEW_CHECKOUT || choice == Choice.PLAN_SELECTION;
    }

    // The member explicitly selects a different product or cadence at its current published terms.
    // Existing members retaining the same product must use the pre-effective decision window.
    void recordSelectedPlan(long owner, Subscription plan, BillingCycle cycle, Long revision, BigDecimal quotedAmount) {
        var now = LocalDateTime.now(SEOUL);
        var current = plan.priceChangeFor(cycle, now.toLocalDate());
        if (current.isEmpty() && revision == null) return;
        var change = current.orElseThrow(PricingConsentService::invalid);
        if (!change.getId().equals(revision) || quotedAmount == null || change.getNewAmount().compareTo(quotedAmount) != 0) {
            throw invalid();
        }
        if (!approved(latest(owner, change))) record(owner, change, Choice.PLAN_SELECTION, now, null);
    }

    // Also reaches people who subscribed or switched plans after the announcement.
    @Scheduled(cron = "0 10 * * * *", zone = "Asia/Seoul")
    @Transactional(propagation = org.springframework.transaction.annotation.Propagation.SUPPORTS)
    public void captureUpcoming() {
        if (!mailEnabled || listeningMode) return;
        writeWhileOpen(this::captureDue);
    }

    private void captureDue() {
        LocalDate today = LocalDate.now(SEOUL);
        changes.findByEffectiveOnBetween(today.plusDays(1), today.plusDays(30)).forEach(c -> capture(c, today));
    }

    private void capture(SubscriptionPriceChange c, LocalDate today) {
        long cursor = 0;
        while (true) {
            List<Long> owners = members.findPriceNoticeOwners(c.getSubscription().getId(), c.getBillingCycle(),
                    today, eventKey(c), cursor, PageRequest.of(0, 100));
            for (long owner : owners) {
                if (currentMember(owner) && latest(owner, c) == null) events.publishEvent(request(owner, c));
            }
            if (owners.size() < 100) return;
            cursor = owners.get(owners.size() - 1);
        }
    }

    public boolean isCurrentRequest(BillingMailEvent event) {
        if (event.kind() != BillingMailEvent.Kind.PRICE_CONSENT_REQUESTED) return false;
        LocalDate today = LocalDate.now(SEOUL);
        return members.findByUser_Id(event.userId()).filter(s -> eligible(s, today))
                .filter(s -> agreements.findByUserAndProvider(s.getUser(), PaymentProviderType.TOSS)
                        .filter(a -> a.getStatus() == BillingAgreementStatus.ACTIVE).isPresent())
                .map(s -> relevant(s, today).stream().anyMatch(c -> c.acceptsDecisionOn(today)
                        && event.equals(request(event.userId(), c)) && latest(event.userId(), c) == null))
                .orElse(false);
    }

    private List<SubscriptionPriceChange> relevant(UserSubscription s, LocalDate today) {
        var plan = s.renewalSubscription();
        var cycle = s.renewalBillingCycle();
        var active = plan.priceChangeFor(cycle, today);
        return plan.getPriceChanges().stream().filter(c -> c.getBillingCycle() == cycle)
                .filter(c -> c.acceptsDecisionOn(today) || active.map(a -> a.getId().equals(c.getId())).orElse(false))
                .sorted(Comparator.comparing(SubscriptionPriceChange::getEffectiveOn)).toList();
    }

    private static boolean eligible(UserSubscription current, LocalDate date) {
        return !current.getUser().isDeleted() && current.getStatus() == SubscriptionStatus.ACTIVE
                && !current.getExpiresAt().isBefore(date);
    }

    static BillingMailEvent request(long owner, SubscriptionPriceChange c) {
        return new BillingMailEvent(owner, BillingMailEvent.Kind.PRICE_CONSENT_REQUESTED, eventKey(c),
                terms(c) + "\nAT.M의 내 구독에서 시행 전날까지 선택해 주세요. 동의하지 않거나 철회하면 변경 요금을 청구하지 않습니다."
                        + "\n내 구독에서 해지하면 다음 결제가 중단되며 현재 이용 기간은 종료일까지 유지됩니다. 환불은 별도 신청입니다.");
    }

    private static String eventKey(SubscriptionPriceChange c) { return "price-change-" + c.getId(); }

    private static String terms(SubscriptionPriceChange c) {
        return BillingNotices.plan(c.getSubscription(), c.getBillingCycle()) + " · "
                + BillingNotices.money(c.getPreviousAmount()) + " → " + BillingNotices.money(c.getNewAmount())
                + "\n시행일 " + c.getEffectiveOn() + "부터 등록한 토스 자동결제 수단으로 "
                + (c.getBillingCycle() == BillingCycle.MONTHLY ? "매월" : "매년") + " 결제됩니다.";
    }

    private static Offer offer(SubscriptionPriceChange c, Choice choice, LocalDate today) {
        return new Offer(c.getId(), c.getSubscription().getName(), c.getBillingCycle(),
                c.getPreviousAmount(), c.getNewAmount(), c.getEffectiveOn(), choice, c.acceptsDecisionOn(today));
    }

    private static BusinessException invalid() { return new BusinessException(BUSINESS_ERROR.INVALID_ARGUMENT); }
}
