package com.atstudio.atstudio.service;

import com.atstudio.atstudio.common.exception.BUSINESS_ERROR;
import com.atstudio.atstudio.common.exception.BusinessException;
import com.atstudio.atstudio.dto.payment.PurchaseQuote;
import com.atstudio.atstudio.entity.*;
import com.atstudio.atstudio.entity.enums.*;
import com.atstudio.atstudio.repository.PaymentOrderRepository;
import org.springframework.jdbc.core.namedparam.NamedParameterJdbcTemplate;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import javax.sql.DataSource;
import java.math.BigDecimal;
import java.time.*;
import java.time.temporal.ChronoUnit;
import java.util.*;

@Service
@Transactional
@org.springframework.context.annotation.Conditional(com.atstudio.atstudio.config.SalesDomain.class)
public class SalesOrderEvidence implements OrderEvidence {
    private static final ZoneId KST = ZoneId.of("Asia/Seoul");
    private static final List<String> TEXT = List.of(
            "나는 음원의 소유권이 아니라 선택한 범위의 비독점 이용권을 구매합니다.",
            "라이선스 기간 중 적법하게 게시한 기존 콘텐츠는 종료 후에도 유지할 수 있으나, 종료 후 신규 콘텐츠에는 사용할 수 없습니다.",
            "음원 원본 재판매·재배포, 제3자 재허락, Content ID 재등록 및 AI 학습·데이터셋 이용은 금지됩니다.",
            "음원 미리듣기와 상품조건을 확인했으며, 음원 파일 다운로드 등 디지털콘텐츠의 제공이 개시된 이후에는 관련 법령에 따라 청약철회가 제한될 수 있음을 확인합니다.",
            "정기구독 상품의 결제금액, 결제주기, 다음 결제일과 해지방법을 확인했습니다.");
    private static final String RENEWAL = "표시된 결제 주기와 금액에 따른 정기결제 및 자동갱신에 동의합니다.";
    private final PaymentOrderRepository orders;
    private final NamedParameterJdbcTemplate db;

    public SalesOrderEvidence(PaymentOrderRepository orders, DataSource ds) {
        this.orders = orders;
        db = new NamedParameterJdbcTemplate(ds);
    }

    public PurchaseQuote prepare(long owner, String id, LocalDate nextDate) {
        var v = values(lock(owner, id));
        require(nextDate.equals(v.get("next_date")));
        String quote = find(id);
        if (quote == null) {
            quote = UUID.randomUUID().toString();
            v.put("quote_id", quote);
            v.put("quoted_at", timestamp());
            // Only constant column names from values(), no request identifiers.
            db.update("INSERT INTO sales_order_quote (" + String.join(",", v.keySet())
                    + ") VALUES (:" + String.join(",:", v.keySet()) + ")", v);
        } else {
            verify(v);
        }
        return new PurchaseQuote(quote, (String)v.get("terms_version"), (String)v.get("price_version"),
                (String)v.get("rights_version"), (String)v.get("plan_name"), UserType.valueOf((String)v.get("user_type")),
                (int)v.get("download_per_day"), (int)v.get("max_whitelist_channels"), (int)v.get("max_playlists"),
                (BigDecimal)v.get("monthly_list_price"),
                (BigDecimal)v.get("next_amount"), (String)v.get("rights_scope"), CANCEL, TEXT, RENEWAL);
    }

    public void accept(long owner, String id, String quote, List<Boolean> confirmations, boolean renewal) {
        require(renewal && confirmations != null && confirmations.size() == TEXT.size()
                && confirmations.stream().allMatch(Boolean.TRUE::equals));
        verify(values(lock(owner, id)));
        require(quote != null && quote.equals(find(id)));
        if (db.queryForObject("SELECT COUNT(*) FROM sales_order_consent WHERE quote_id=:q",
                Map.of("q", quote), Integer.class) == 0) {
            db.update("INSERT INTO sales_order_consent(quote_id,accepted_at,confirmation_mask,renewal_accepted)"
                    + " VALUES (:q,:t,31,TRUE)", Map.of("q",quote,"t",timestamp()));
        }
        require(accepted(quote));
    }

    @Override
    @Transactional(propagation = org.springframework.transaction.annotation.Propagation.MANDATORY,
            noRollbackFor = BusinessException.class)
    public void checkCallback(PaymentOrder order, String quoteId) {
        if (order.getPurpose() == PaymentPurpose.SUBSCRIBE) {
            require(quoteId != null && quoteId.equals(find(order.getOrderId())) && accepted(quoteId));
        } else {
            require(quoteId == null);
        }
        if (order.getStatus() != PaymentOrderStatus.IN_PROGRESS) return;
        // The agreement is locked throughout claim. Use a current read even under InnoDB
        // REPEATABLE READ, where an earlier lookup may predate another order's claim.
        var agreement = order.getBillingAgreement();
        require(agreement.getBillingKeyCiphertext() == null && agreement.getBillingKeyFingerprint() == null);
        require(!hasSubmittedOrder(agreement.getId()));
    }

    public boolean hasSubmittedOrder(long agreementId) {
        return !db.queryForList("""
                SELECT id FROM payment_orders WHERE billing_agreement_id=:agreement
                AND status IN ('PROCESSING','PENDING_PROVIDER_CONFIRMATION','PROVIDER_SUCCEEDED')
                LIMIT 1 FOR UPDATE
                """, Map.of("agreement", agreementId)).isEmpty();
    }

    // Match claimBillingConfirm: rejection must not mask the domain error with UnexpectedRollbackException.
    @Transactional(propagation = org.springframework.transaction.annotation.Propagation.MANDATORY,
            noRollbackFor = BusinessException.class)
    public void checkAccepted(PaymentOrder order) {
        verify(values(order));
        require(accepted(find(order.getOrderId())));
    }

    private static String scope(Subscription p) {
        return switch(p.getName()) {
            case "STANDARD" -> p.getUserType()==UserType.BUSINESS
                    ? "자사 채널 일반 영상만 허용 (고객 납품 및 광고 제외)" : "개인 채널 일반 영상";
            case "DELUXE" -> "프리랜서·소기업 작업 및 고객 납품 콘텐츠";
            case "PREMIUM" -> p.getUserType()==UserType.BUSINESS
                    ? "기업·브랜드·광고 콘텐츠" : "개인 채널 콘텐츠 (고객 광고 제외)";
            default -> throw new BusinessException(BUSINESS_ERROR.PAYMENT_ORDER_INVALID_STATE);
        };
    }

    @org.springframework.beans.factory.annotation.Autowired
    private PeriodGrant grants;
    @org.springframework.beans.factory.annotation.Autowired(required = false)
    private PaymentHold hold;
    @org.springframework.beans.factory.annotation.Autowired(required = false)
    private LicenseEvidence licenses;

    /** A repair can only restore the one current paid period. It never creates or edits a grant. */
    @Override
    @Transactional(readOnly = true)
    public boolean matchesPaidCorrection(UserSubscription proposed, BillingAgreement agreement, boolean lock) {
        LocalDate today = LocalDate.now(KST);
        if (licenses == null || agreement == null || !agreement.isOwnedBy(proposed.getUser())
                || agreement.getRenewalRetryAt() != null || proposed.getStartedAt().isAfter(today)
                || !proposed.getExpiresAt().equals(agreement.getNextBillingAt())
                || !(proposed.getStatus() == SubscriptionStatus.ACTIVE && agreement.getStatus() == BillingAgreementStatus.ACTIVE
                || proposed.getStatus() == SubscriptionStatus.CANCELLED && agreement.getStatus() == BillingAgreementStatus.CANCELLED)) {
            return false;
        }
        var params = new HashMap<String, Object>();
        params.put("id", proposed.getId());
        params.put("day", today);
        String suffix = lock ? " FOR UPDATE" : "";
        // Count before filtering by target. A second live grant with different terms is ambiguous.
        var live = db.queryForList("""
                SELECT order_id FROM sales_entitlement WHERE user_subscription_id=:id
                AND revoked=FALSE AND replaced_by IS NULL AND :day BETWEEN valid_from AND valid_until
                """ + suffix, params, String.class);
        if (live.size() != 1) return false;
        params.put("order", live.get(0));
        params.put("agreement", agreement.getId());
        params.put("owner", proposed.getUser().getId());
        params.put("start", proposed.getStartedAt());
        params.put("end", proposed.getExpiresAt());
        var paid = db.queryForList("""
                SELECT o.order_id FROM sales_payment_period p
                JOIN payment_orders o ON p.order_id=o.order_id AND p.user_id=o.user_id
                JOIN subscription_payments s ON s.payment_order_id=o.id AND s.user_id=o.user_id
                  AND s.billing_agreement_id=o.billing_agreement_id AND s.user_subscription_id=o.user_subscription_id
                  AND s.subscription_id=o.subscription_id AND s.billing_cycle=o.billing_cycle
                  AND s.amount=o.amount AND s.provider=o.provider AND s.pg_transaction_id=o.pg_transaction_id
                WHERE o.order_id=:order AND o.billing_agreement_id=:agreement AND o.user_id=:owner
                  AND o.user_subscription_id=:id AND o.status='DONE' AND s.payment_status='DONE'
                  AND o.amount>0 AND LENGTH(TRIM(o.pg_transaction_id))>0 AND p.approved_at IS NOT NULL
                  AND p.ends_on=:end AND p.starts_on>=:start
                  AND NOT EXISTS (SELECT 1 FROM sales_entitlement e JOIN payment_orders prior ON prior.order_id=e.order_id
                    JOIN payment_refunds r ON r.payment_order_id=prior.id
                    WHERE e.user_subscription_id=:id AND e.cycle_start=:start
                    AND r.status NOT IN ('FAILED','CANCELLED'))
                """ + suffix, params, String.class);
        if (!paid.equals(live)) return false;
        if (lock) {
            checkChange(proposed);
            return live.get(0).equals(licenses.grant(proposed.getUser(), proposed, today).orderId());
        }
        return licenses.inspect(proposed.getUser(), proposed, today).filter(g -> live.get(0).equals(g.orderId())).isPresent();
    }

    public void checkChange(UserSubscription period) {
        if (hold != null) hold.check(period);
        grants.check(period);
    }

    static OffsetDateTime approval(String payload) {
        try {
            var raw = new com.fasterxml.jackson.databind.ObjectMapper()
                    .readTree(payload).path("approvedAt").asText();
            var approval = OffsetDateTime.parse(raw);
            require(!approval.toInstant().isAfter(Instant.now()));
            return approval;
        } catch (Exception invalid) {
            throw new BusinessException(BUSINESS_ERROR.PAYMENT_ORDER_INVALID_STATE);
        }
    }

    public LocalDate approvalDay(PaymentOrder order) {
        return approval(order.getProviderPayload()).atZoneSameInstant(KST).toLocalDate();
    }

    @Transactional(readOnly = true)
    public boolean isLocalUpgrade(PaymentOrder order) {
        if (order.getPurpose()!=PaymentPurpose.UPGRADE || order.getStatus()!=PaymentOrderStatus.DONE
                || order.getProviderAttempt()!=0 || order.getPgTransactionId()!=null
                || order.getProviderIdempotencyKey()!=null || order.getProviderPayload()!=null
                || order.getAmount().signum()!=0 || !"KRW".equals(order.getCurrency())
                || order.getUserSubscription()==null || order.getBillingAgreement()==null
                || !order.getBillingAgreement().isOwnedBy(order.getUser())) return false;
        return db.queryForObject("""
                SELECT COUNT(*) FROM sales_order_terms t
                JOIN sales_payment_period p ON p.order_id=t.order_id
                JOIN sales_entitlement e ON e.order_id=p.order_id
                WHERE p.order_id=:order AND p.purpose='UPGRADE' AND t.purpose=p.purpose
                  AND t.amount=0 AND p.amount=0 AND t.currency='KRW' AND p.currency='KRW'
                  AND p.approved_at IS NULL AND p.user_id=:user AND t.user_id=p.user_id
                  AND p.user_subscription_id=:period AND t.user_subscription_id=p.user_subscription_id
                  AND e.user_subscription_id=p.user_subscription_id AND p.subscription_id=:plan
                  AND t.subscription_id=p.subscription_id AND p.billing_cycle=:cycle
                  AND t.billing_cycle=p.billing_cycle
                """, Map.of("order",order.getOrderId(),"user",order.getUser().getId(),
                        "period",order.getUserSubscription().getId(),"plan",order.getSubscription().getId(),
                        "cycle",order.getBillingCycle().name()),Integer.class)==1;
    }

    public void captureTerms(PaymentOrder order, LocalDate pricedOn) {
        var plan = order.getSubscription();
        var purpose = order.getPurpose();
        var period = order.getUserSubscription();
        require((purpose == PaymentPurpose.UPGRADE || purpose == PaymentPurpose.RENEWAL)
                && plan.isActive() && !order.getUser().isDeleted()
                && period.getUser().getId().equals(order.getUser().getId())
                && order.getUser().getUserType() == plan.getUserType()
                && "KRW".equals(order.getCurrency()) && order.getAmount().stripTrailingZeros().scale() <= 0
                && (order.getAmount().signum() > 0
                    || (purpose == PaymentPurpose.UPGRADE && order.getAmount().signum() == 0))
                && plan.priceFor(BillingCycle.MONTHLY,pricedOn).signum() > 0);
        var v = changeTerms(order, pricedOn);
        if (order.getProviderAttempt() == 0) {
            db.update("INSERT INTO sales_order_terms (" + String.join(",", v.keySet())
                    + ") VALUES (:" + String.join(",:", v.keySet()) + ")", v);
        } else {
            // A second attempt must not silently change a prior offer.
            verifyRow(v, db.queryForList("SELECT * FROM sales_order_terms WHERE order_id=:order_id FOR UPDATE", v));
        }
    }

    private Map<String,Object> changeTerms(PaymentOrder order, LocalDate pricedOn) {
        var values = terms(order, pricedOn);
        values.put("purpose", order.getPurpose().name());
        values.put("user_subscription_id", order.getUserSubscription().getId());
        values.put("priced_on", pricedOn);
        return values;
    }

    @Override
    public boolean matchesRenewalTerms(PaymentOrder order, LocalDate pricedOn) {
        return matchesRenewalTerms(order, pricedOn, true);
    }

    @Override
    @Transactional(readOnly = true)
    public boolean matchesRenewalNoticeTerms(PaymentOrder order, LocalDate pricedOn) {
        // Dispatch already holds the notice. Never invert the settlement lock order.
        return matchesRenewalTerms(order, pricedOn, false);
    }

    private boolean matchesRenewalTerms(PaymentOrder order, LocalDate pricedOn, boolean lock) {
        if (order.getPurpose() != PaymentPurpose.RENEWAL || order.getProviderAttempt() == 0
                || !order.getSubscription().isActive()
                || order.getAmount().compareTo(order.getSubscription().priceFor(order.getBillingCycle(), pricedOn)) != 0) {
            return false;
        }
        var values = changeTerms(order, pricedOn);
        return matchesRow(values, db.queryForList(
                "SELECT * FROM sales_order_terms WHERE order_id=:order_id" + (lock ? " FOR UPDATE" : ""), values));
    }

    public void bindPeriod(PaymentOrder order, UserSubscription period) {
        boolean free = order.getPurpose()==PaymentPurpose.UPGRADE && order.getAmount().signum()==0;
        OffsetDateTime approved = free ? null : approval(order.getProviderPayload());
        LocalDate day = free ? timestamp().toLocalDate() : approved.atZoneSameInstant(KST).toLocalDate();
        LocalDate start = order.getPurpose()==PaymentPurpose.UPGRADE ? day : period.getStartedAt();
        LocalDate end = period.getExpiresAt();
        Subscription plan = order.getSubscription();
        require(!day.isBefore(start) && !day.isAfter(end) && !start.isBefore(period.getStartedAt())
                && order.getUser().getId().equals(period.getUser().getId())
                && plan.getId().equals(period.getSubscription().getId())
                && order.getBillingCycle()==period.getBillingCycle()
                && "KRW".equals(order.getCurrency()) && (free || order.getAmount().signum()>0));
        var v = new LinkedHashMap<String,Object>();
        v.put("order_id",order.getOrderId());
        v.put("purpose",order.getPurpose().name());
        v.put("user_subscription_id",period.getId());
        v.put("starts_on",start);
        v.put("ends_on",end);
        v.put("approved_at", free ? null : approved.toString());
        v.put("confirmed_kst",timestamp());
        if (order.getPurpose()==PaymentPurpose.SUBSCRIBE) {
            require(day.equals(start));
            bindInitial(order, period, approved.atZoneSameInstant(KST).toLocalDateTime());
            require(db.update("""
                    INSERT INTO sales_payment_period
                    SELECT order_id, :purpose, :user_subscription_id, :starts_on, :ends_on,
                        :approved_at, :confirmed_kst, user_id, subscription_id, plan_name, user_type,
                        rights_scope, rights_version, terms_version, price_version, monthly_list_price,
                        download_per_day, billing_cycle, amount, currency
                    FROM sales_order_quote WHERE order_id=:order_id
                    """,v)==1);
        } else {
            require(order.getPurpose()==PaymentPurpose.UPGRADE ||
                    (order.getPurpose()==PaymentPurpose.RENEWAL && start.equals(order.getBillingPeriodStart())
                    && !day.isAfter(start.plusDays(PaymentCommandTransactionService.RENEWAL_GRACE_DAYS))
                    && order.getBillingCycle().nextBillingDate(start).equals(end)));
            v.put("user_id",period.getUser().getId());
            v.put("subscription_id",plan.getId());
            v.put("billing_cycle",order.getBillingCycle().name());
            v.put("amount",order.getAmount());
            v.put("currency",order.getCurrency());
            require(db.update("""
                    INSERT INTO sales_payment_period
                    SELECT order_id, purpose, user_subscription_id, :starts_on, :ends_on,
                        :approved_at, :confirmed_kst, user_id, subscription_id, plan_name, user_type,
                        rights_scope, rights_version, terms_version, price_version, monthly_list_price,
                        download_per_day, billing_cycle, amount, currency
                    FROM sales_order_terms WHERE order_id=:order_id AND purpose=:purpose
                      AND user_subscription_id=:user_subscription_id AND user_id=:user_id
                      AND subscription_id=:subscription_id AND billing_cycle=:billing_cycle
                      AND amount=:amount AND currency=:currency AND priced_on<=:starts_on
                      AND (purpose='UPGRADE' OR priced_on=:starts_on)
                    """,v)==1);
        }
        grants.bind(order,period,start,end);
    }

    private void bindInitial(PaymentOrder order, UserSubscription period, LocalDateTime approved) {
        String q = find(order.getOrderId());
        require(accepted(q) && order.getPurpose() == PaymentPurpose.SUBSCRIBE
                && order.getUser().getId().equals(period.getUser().getId())
                && order.getSubscription().getId().equals(period.getSubscription().getId())
                && order.getBillingCycle() == period.getBillingCycle()
                && order.getBillingCycle().nextBillingDate(period.getStartedAt()).equals(period.getExpiresAt())
                && "KRW".equals(order.getCurrency()));
        var p = Map.of("q",q,"member",period.getId(),"start",period.getStartedAt(),"end",period.getExpiresAt(),
                "owner",period.getUser().getId(),"plan",period.getSubscription().getId(),
                "cycle",period.getBillingCycle().name(),"amount",order.getAmount(),"approved",approved);
        require(db.queryForObject("""
                SELECT COUNT(*) FROM sales_order_quote WHERE quote_id=:q AND user_id=:owner
                AND subscription_id=:plan AND billing_cycle=:cycle AND amount=:amount
                AND currency='KRW' AND next_date=:end AND EXISTS (SELECT 1 FROM sales_order_consent
                WHERE quote_id=:q AND accepted_at<=:approved)
                """,p,Integer.class) == 1);
        if (db.queryForObject("""
                SELECT COUNT(*) FROM sales_order_period WHERE quote_id=:q AND user_subscription_id=:member
                AND starts_on=:start AND ends_on=:end
                """,p,Integer.class) == 0) {
            db.update("INSERT INTO sales_order_period(quote_id,user_subscription_id,starts_on,ends_on)"
                    + " VALUES (:q,:member,:start,:end)",p);
        }
    }

    private PaymentOrder lock(long owner, String id) {
        var o = orders.findByOrderIdForUpdate(id)
                .orElseThrow(() -> new BusinessException(BUSINESS_ERROR.PAYMENT_ORDER_NOT_FOUND));
        require(o.getUser().getId() == owner && o.getOrderId().equals(id)
                && o.getStatus() == PaymentOrderStatus.IN_PROGRESS);
        return o;
    }

    private String find(String id) {
        return db.query("SELECT quote_id FROM sales_order_quote WHERE order_id=:id",Map.of("id",id),
                rs -> rs.next() ? rs.getString(1) : null);
    }

    private boolean accepted(String quote) {
        return quote != null && db.queryForObject("SELECT COUNT(*) FROM sales_order_consent c"
                + " JOIN sales_order_quote q ON q.quote_id=c.quote_id"
                + " WHERE c.quote_id=:q AND confirmation_mask=31 AND renewal_accepted=TRUE"
                + " AND c.accepted_at >= q.quoted_at AND c.accepted_at < q.expires_at AND c.accepted_at <= :now",
                Map.of("q",quote,"now",timestamp()),Integer.class) == 1;
    }

    // Match DATETIME(6) without rounding the recorded instant into the future.
    private static LocalDateTime timestamp() {
        return LocalDateTime.now(KST).truncatedTo(ChronoUnit.MICROS);
    }

    private void verify(Map<String,Object> values) {
        verifyRow(values, db.queryForList("SELECT * FROM sales_order_quote WHERE order_id=:order_id", values));
    }

    private void verifyRow(Map<String,Object> values, List<Map<String,Object>> rows) {
        require(matchesRow(values, rows));
    }

    private boolean matchesRow(Map<String,Object> values, List<Map<String,Object>> rows) {
        if (rows.size() != 1) return false;
        var row = rows.get(0);
        for (var entry : values.entrySet()) {
            Object expected = entry.getValue();
            Object actual = row.get(entry.getKey());
            if (actual instanceof java.sql.Date date) actual = date.toLocalDate();
            if (actual instanceof java.sql.Timestamp time) actual = time.toLocalDateTime();
            if (expected instanceof BigDecimal amount && actual instanceof BigDecimal stored) {
                if (amount.compareTo(stored) != 0) return false;
            } else if (!expected.equals(actual)) return false;
        }
        return true;
    }

    private static void require(boolean valid) {
        if (!valid) throw new BusinessException(BUSINESS_ERROR.PAYMENT_ORDER_INVALID_STATE);
    }

    private Map<String,Object> values(PaymentOrder o) {
        var p = o.getSubscription();
        var now = timestamp();
        var today = now.toLocalDate();
        var cycle = o.getBillingCycle();
        require(o.getPurpose()==PaymentPurpose.SUBSCRIBE && !o.getUser().isDeleted() && p.isActive()
                && p.getUserType()==o.getUser().getUserType()
                && "KRW".equals(o.getCurrency()) && o.getAmount().signum()>0
                && o.getAmount().compareTo(p.priceFor(cycle,today))==0
                && o.getExpiresAt()!=null && !o.isExpired(now));
        var next = cycle.nextBillingDate(today);
        var v = terms(o,today);
        v.put("price_version","candidate-"+version(p,cycle,today)+"-"+version(p,cycle,next)
                +"-"+version(p,BillingCycle.MONTHLY,today));
        v.put("next_date",next);
        v.put("next_amount",p.priceFor(cycle,next));
        v.put("cancellation_method",CANCEL);
        v.put("confirmations",String.join("\n",TEXT));
        v.put("renewal_consent",RENEWAL);
        v.put("expires_at",o.getExpiresAt());
        return v;
    }

    private Map<String,Object> terms(PaymentOrder o, LocalDate today) {
        var p = o.getSubscription();
        var cycle = o.getBillingCycle();
        var v = new LinkedHashMap<String,Object>();
        v.put("order_id",o.getOrderId());
        v.put("user_id",o.getUser().getId());
        v.put("subscription_id",p.getId());
        v.put("plan_name",p.getName());
        v.put("user_type",p.getUserType().name());
        v.put("rights_scope",scope(p));
        v.put("rights_version","candidate-rights-20261219");
        v.put("terms_version","candidate-terms-20261219");
        v.put("price_version","candidate-"+version(p,cycle,today)
                +"-"+version(p,BillingCycle.MONTHLY,today));
        v.put("monthly_list_price",p.priceFor(BillingCycle.MONTHLY,today));
        v.put("download_per_day",p.getDownloadPerDay());
        v.put("max_whitelist_channels",p.getMaxWhitelistChannels());
        v.put("max_playlists",p.getMaxPlaylists());
        v.put("billing_cycle",cycle.name());
        v.put("amount",o.getAmount());
        v.put("currency",o.getCurrency());
        return v;
    }

    private long version(Subscription p, BillingCycle cycle, LocalDate date) {
        return p.priceChangeFor(cycle,date).map(SubscriptionPriceChange::getId).orElse(0L);
    }
}
