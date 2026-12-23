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
    @org.springframework.beans.factory.annotation.Autowired(required = false)
    private OrderEvidence evidence;
    @Value("${app.mail.billing.enabled:false}") private boolean mailEnabled;
    @Value("${app.listening.enabled:false}") private boolean listeningMode;
    @Value("${sales.local.decision:false}") private boolean versionedDecisions;

    public record Offer(long id, String plan, BillingCycle cycle, BigDecimal previousAmount, BigDecimal newAmount,
                        LocalDate effectiveOn, Choice decision, boolean canAccept,
                        @com.fasterxml.jackson.annotation.JsonInclude(com.fasterxml.jackson.annotation.JsonInclude.Include.NON_NULL)
                        Long decisionVersion) {}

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
        return members.findByUser_Id(owner)
                .flatMap(s -> agreements.findByUserAndProvider(s.getUser(), PaymentProviderType.TOSS)
                        .map(a -> choices(s, a, today).stream()
                                .map(c -> offer(c, latestRow(owner, c), today)).toList()))
                .orElse(List.of());
    }

    // After access ends a member can still withdraw the revision used by the original renewal.
    // Never solicit a new acceptance or substitute a later catalog revision in the retry window.
    private List<SubscriptionPriceChange> choices(UserSubscription s, BillingAgreement a, LocalDate today) {
        if (evidence != null && (a.getStatus() != BillingAgreementStatus.ACTIVE
                || !s.getExpiresAt().equals(a.getNextBillingAt()) || s.getStartedAt().isAfter(today)
                || !s.renewalSubscription().isActive())) return List.of();
        if (eligible(s,today)) return relevant(s,today);
        LocalDate due = s.getExpiresAt();
        if (evidence == null || s.getUser().isDeleted() || s.getStatus() != SubscriptionStatus.ACTIVE
                || a.getStatus() != BillingAgreementStatus.ACTIVE || !due.equals(a.getNextBillingAt())
                || today.isAfter(due.plusDays(PaymentCommandTransactionService.RENEWAL_GRACE_DAYS))) {
            return List.of();
        }
        return s.renewalSubscription().priceChangeFor(s.renewalBillingCycle(),due).stream().toList();
    }

    @Transactional
    public Offer decide(long owner, long changeId, Choice choice) {
        return decide(owner, changeId, choice, null);
    }

    @Transactional
    public Offer decide(long owner, long changeId, Choice choice, Long expectedVersion) {
        if (choice != Choice.ACCEPT && choice != Choice.DECLINE && choice != Choice.WITHDRAW) throw invalid();
        BillingAgreement agreement = agreements.findByUserIDAndProviderForUpdate(owner, PaymentProviderType.TOSS)
                .orElseThrow(PricingConsentService::invalid);
        UserSubscription current = members.findByUserIDForUpdate(owner).orElseThrow(PricingConsentService::invalid);
        LocalDateTime now = LocalDateTime.now(SEOUL);
        LocalDate today = now.toLocalDate();
        if (!eligible(current, today) && choice != Choice.WITHDRAW) throw invalid();
        SubscriptionPriceChange change = choices(current,agreement,today).stream().filter(c -> c.getId() == changeId)
                .findFirst().orElseThrow(PricingConsentService::invalid);
        // Serialize on the same agreement used to authorize renewal. A second tab must
        // observe the most recent decision before it can replace or withdraw it.
        var previous = latestRow(owner, change);
        if (versionedDecisions && !Objects.equals(expectedVersion, version(previous))) throw invalid();
        Choice prior = previous == null ? null : previous.getChoice();
        if (choice == prior) return offer(change, previous, today);
        if (choice == Choice.WITHDRAW ? !approved(prior) : !change.acceptsDecisionOn(today)) throw invalid();
        var row = record(owner, change, choice, now, null);
        if (mailEnabled) {
            String result = switch (choice) {
                case ACCEPT -> "변경 요금에 동의했습니다.";
                case DECLINE -> "변경 요금에 동의하지 않았습니다.";
                case WITHDRAW -> "변경 요금 동의를 철회했습니다. 이후 새 결제 요청에는 적용되지 않습니다.";
                default -> throw invalid();
            };
            if (evidence != null) {
                result += "\n기존 이용 종료일 " + current.getExpiresAt() + " (한국시간)."
                        + (choice == Choice.ACCEPT ? "" : " 동의가 없으면 변경 요금으로 갱신되지 않습니다.");
            }
            events.publishEvent(new BillingMailEvent(owner, BillingMailEvent.Kind.CHANGE_CONFIRMED,
                    "price-decision-" + row.getId(), terms(change) + "\n" + result));
        }
        return offer(change, row, today);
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
        var latest = latestRow(owner,c);
        return latest == null ? null : latest.getChoice();
    }

    private SubscriptionPriceDecision latestRow(long owner, SubscriptionPriceChange c) {
        return decisions.findFirstByOwnerIdAndChange_IdOrderByIdDesc(owner, c.getId()).orElse(null);
    }

    private static boolean approved(Choice choice) {
        return choice == Choice.ACCEPT || choice == Choice.NEW_CHECKOUT || choice == Choice.PLAN_SELECTION;
    }

    // The member explicitly selects a different product or cadence at its current published terms.
    // Existing members retaining the same product must use the pre-effective decision window.
    void recordSelectedPlan(long owner, Subscription plan, BillingCycle cycle, Long revision, BigDecimal quotedAmount) {
        var now = LocalDateTime.now(SEOUL);
        var current = plan.priceChangeFor(cycle, now.toLocalDate());
        if (current.isEmpty() && revision == null) {
            if (evidence != null && quotedAmount != null
                    && quotedAmount.compareTo(plan.priceFor(cycle,now.toLocalDate()))!=0) throw invalid();
            return;
        }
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
                .flatMap(s -> agreements.findByUserAndProvider(s.getUser(), PaymentProviderType.TOSS)
                        .filter(a -> a.getStatus() == BillingAgreementStatus.ACTIVE)
                        .map(a -> choices(s, a, today)))
                .map(offers -> offers.stream().anyMatch(c -> c.acceptsDecisionOn(today)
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

    BillingMailEvent request(long owner, SubscriptionPriceChange c) {
        return new BillingMailEvent(owner, BillingMailEvent.Kind.PRICE_CONSENT_REQUESTED, eventKey(c),
                terms(c) + "\nAT.M의 내 구독에서 시행 전날까지 선택해 주세요. 동의하지 않거나 철회하면 변경 요금을 청구하지 않습니다."
                        + "\n내 구독에서 해지하면 다음 결제가 중단되며 현재 이용 기간은 종료일까지 유지됩니다. 환불은 별도 신청입니다.");
    }

    private static String eventKey(SubscriptionPriceChange c) { return "price-change-" + c.getId(); }

    private String terms(SubscriptionPriceChange c) {
        if (evidence != null) {
            return BillingNotices.plan(c.getSubscription(), c.getBillingCycle()) + " · "
                    + BillingNotices.money(c.getPreviousAmount()) + " → " + BillingNotices.money(c.getNewAmount())
                    + "\n시행일 " + c.getEffectiveOn() + " (한국시간). 시행일 이후 해당 요금제의 갱신일에 유효한 동의가 있는 경우에만"
                    + " 등록한 토스 자동결제 수단으로 변경 요금을 결제합니다.";
        }
        return BillingNotices.plan(c.getSubscription(), c.getBillingCycle()) + " · "
                + BillingNotices.money(c.getPreviousAmount()) + " → " + BillingNotices.money(c.getNewAmount())
                + "\n시행일 " + c.getEffectiveOn() + "부터 등록한 토스 자동결제 수단으로 "
                + (c.getBillingCycle() == BillingCycle.MONTHLY ? "매월" : "매년") + " 결제됩니다.";
    }

    private static long version(SubscriptionPriceDecision decision) {
        return decision == null ? 0L : decision.getId();
    }

    private Offer offer(SubscriptionPriceChange c, SubscriptionPriceDecision decision, LocalDate today) {
        return new Offer(c.getId(), c.getSubscription().getName(), c.getBillingCycle(),
                c.getPreviousAmount(), c.getNewAmount(), c.getEffectiveOn(),
                decision == null ? null : decision.getChoice(), c.acceptsDecisionOn(today),
                versionedDecisions ? version(decision) : null);
    }

    private static BusinessException invalid() { return new BusinessException(BUSINESS_ERROR.INVALID_ARGUMENT); }
}
