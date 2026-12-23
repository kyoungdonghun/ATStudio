package com.atstudio.atstudio.service;

import com.atstudio.atstudio.common.exception.BUSINESS_ERROR;
import com.atstudio.atstudio.common.exception.BusinessException;
import com.atstudio.atstudio.dto.payment.AdminPaymentRefundCreateRequest;
import com.atstudio.atstudio.entity.*;
import com.atstudio.atstudio.entity.enums.*;
import com.atstudio.atstudio.repository.SubscriptionPaymentRepository;
import com.atstudio.atstudio.service.payment.provider.refund.PaymentRefundProviderCommand;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.math.BigDecimal;
import java.time.LocalDate;
import java.time.LocalDateTime;
import java.time.OffsetDateTime;
import java.util.HashMap;

@Service
@org.springframework.context.annotation.Conditional(com.atstudio.atstudio.config.SalesDomain.class)
public class SalesRefundPolicy implements RefundPolicy, PaymentHold {
    private final JdbcTemplate db;
    private final SubscriptionPaymentRepository payments;
    private static final String UNCORRECTED = """
            NOT EXISTS (SELECT 1 FROM payment_entitlement_corrections c
              JOIN sales_entitlement_decision d ON d.correction_id=c.id AND d.refund_id=c.payment_refund_id
              WHERE c.payment_refund_id=r.id AND c.status='SUCCEEDED' AND d.order_id=p.order_id)
            """;

    public SalesRefundPolicy(JdbcTemplate db, SubscriptionPaymentRepository payments) {
        this.db = db;
        this.payments = payments;
    }

    public record Quote(LocalDate start, LocalDate received, BigDecimal paid, BigDecimal monthly,
                        int months, BigDecimal usedExtras, BigDecimal alreadyReturned, BigDecimal amount) {}

    static Quote calculate(LocalDate start, LocalDate received, BigDecimal paid, BigDecimal monthly,
                           BigDecimal usedExtras, BigDecimal returned) {
        require(!received.isBefore(start) && !received.isAfter(start.plusYears(1))
                && won(paid) && paid.signum() > 0 && won(monthly) && monthly.signum() > 0
                && won(usedExtras) && won(returned) && returned.compareTo(paid) <= 0);
        int months = 0;
        while (months < 12 && !start.plusMonths(months + 1).isAfter(received)) {
            months++;
        }
        var amount = paid.subtract(monthly.multiply(BigDecimal.valueOf(months)))
                .subtract(usedExtras).subtract(returned).max(BigDecimal.ZERO);
        return new Quote(start, received, paid, monthly, months, usedExtras, returned, amount);
    }

    @Transactional(readOnly = true)
    public Quote preview(long paymentId, AdminPaymentRefundCreateRequest.Review review) {
        var payment = payments.findWithGraphById(paymentId)
                .orElseThrow(() -> new BusinessException(BUSINESS_ERROR.RESOURCE_NOT_FOUND));
        validate(payment, review, -1L);
        return annual(payment, review, returned(payment));
    }

    private void validate(SubscriptionPayment payment, AdminPaymentRefundCreateRequest.Review review, long id) {
        var order = payment.getPaymentOrder();
        require(review != null && reference(review.caseRef()) && reference(review.evidenceRef())
                && review.receivedKst() != null && !review.receivedKst().isAfter(LocalDateTime.now(PilotAccess.SEOUL))
                && order != null && order.getStatus() == PaymentOrderStatus.DONE
                && payment.getPaymentStatus() == PaymentStatus.DONE
                && order.getUserSubscription() != null
                && order.getUserSubscription().getId().equals(payment.getUserSubscription().getId())
                && payment.getUserSubscription().getUser().getId().equals(payment.getUser().getId())
                && order.getSubscription().getId().equals(payment.getSubscription().getId())
                && order.getBillingCycle() == payment.getBillingCycle()
                && order.getProvider() == PaymentProviderType.TOSS && payment.getProvider() == order.getProvider()
                && "KRW".equals(order.getCurrency()) && order.getPgTransactionId() != null
                && !order.getPgTransactionId().isBlank() && order.getPgTransactionId().equals(payment.getPgTransactionId())
                && order.getUser().getId().equals(payment.getUser().getId())
                && won(payment.getAmount()) && order.getAmount().compareTo(payment.getAmount()) == 0);
        require(db.queryForObject("""
                SELECT COUNT(*) FROM payment_refunds
                WHERE subscription_payment_id=? AND id<>?
                    AND status IN ('REQUESTED','APPROVED','PROCESSING','PENDING_PROVIDER_CONFIRMATION')
                """, Integer.class, payment.getId(), id) == 0);
        require(db.queryForObject("""
                SELECT COUNT(*) FROM sales_refund_case WHERE payment_id=? AND case_ref=? AND refund_id<>?
                """, Integer.class, payment.getId(), review.caseRef(), id) == 0);
        require(db.queryForObject("""
                SELECT COUNT(*) FROM payment_refunds r JOIN payment_orders o ON o.id=r.payment_order_id
                JOIN sales_payment_period p ON p.order_id=o.order_id
                WHERE r.subscription_payment_id=? AND r.status='SUCCEEDED' AND
                """ + UNCORRECTED, Integer.class, payment.getId()) == 0);
    }

    private BigDecimal returned(SubscriptionPayment payment) {
        return db.queryForObject("""
                SELECT COALESCE(SUM(amount),0) FROM payment_refunds
                WHERE subscription_payment_id=? AND status='SUCCEEDED'
                """, BigDecimal.class, payment.getId());
    }

    private record Period(LocalDate start, BigDecimal monthly) {}

    private Period period(SubscriptionPayment payment, LocalDateTime received) {
        var order = payment.getPaymentOrder();
        require(order.getPurpose() == PaymentPurpose.SUBSCRIBE || order.getPurpose() == PaymentPurpose.RENEWAL);
        // Verify the historical price and dates against the order's original source.
        // Neither the current catalog nor a standalone payment-period copy proves the price.
        var periods = db.query("""
                SELECT p.starts_on,p.ends_on,p.monthly_list_price,p.approved_at,c.accepted_at,g.valid_from
                FROM sales_payment_period p
                JOIN sales_entitlement g ON g.order_id=p.order_id AND g.user_subscription_id=p.user_subscription_id
                  AND g.cycle_start=p.starts_on AND g.revoked=FALSE
                  AND g.valid_until BETWEEN g.valid_from AND p.ends_on
                  AND (g.valid_until=p.ends_on OR g.replaced_by IS NOT NULL OR EXISTS (
                    SELECT 1 FROM sales_entitlement_decision d WHERE d.order_id=g.order_id
                      AND d.valid_until=g.valid_until AND d.revoked=FALSE))
                LEFT JOIN sales_order_quote q ON p.purpose='SUBSCRIBE' AND q.order_id=p.order_id
                LEFT JOIN sales_order_consent c ON c.quote_id=q.quote_id
                LEFT JOIN sales_order_period b ON b.quote_id=q.quote_id
                LEFT JOIN sales_order_terms t ON p.purpose='RENEWAL' AND t.order_id=p.order_id
                WHERE p.order_id=? AND p.user_subscription_id=? AND p.user_id=? AND p.subscription_id=?
                  AND p.purpose=? AND p.billing_cycle=? AND p.currency='KRW' AND p.amount=?
                  AND ((p.purpose='SUBSCRIBE' AND q.user_id=p.user_id AND q.subscription_id=p.subscription_id
                    AND q.billing_cycle=p.billing_cycle AND q.amount=p.amount AND q.currency=p.currency
                    AND q.monthly_list_price=p.monthly_list_price AND q.price_version=p.price_version
                    AND q.next_date=p.ends_on AND b.user_subscription_id=p.user_subscription_id
                    AND b.starts_on=p.starts_on AND b.ends_on=p.ends_on
                    AND c.confirmation_mask=31 AND c.renewal_accepted=TRUE
                    AND c.accepted_at>=q.quoted_at AND c.accepted_at<q.expires_at)
                   OR (p.purpose='RENEWAL' AND t.purpose=p.purpose AND t.priced_on=p.starts_on
                    AND t.user_id=p.user_id AND t.user_subscription_id=p.user_subscription_id
                    AND t.subscription_id=p.subscription_id AND t.billing_cycle=p.billing_cycle
                    AND t.amount=p.amount AND t.currency=p.currency
                    AND t.monthly_list_price=p.monthly_list_price AND t.price_version=p.price_version))
                  AND p.approved_at IS NOT NULL AND NOT EXISTS (
                    SELECT 1 FROM sales_payment_period u LEFT JOIN sales_entitlement e ON e.order_id=u.order_id
                    WHERE u.user_subscription_id=p.user_subscription_id AND u.purpose='UPGRADE'
                      AND (e.cycle_start=p.starts_on OR
                        (e.order_id IS NULL AND u.starts_on BETWEEN p.starts_on AND p.ends_on)))
                """, (rs, n) -> {
            var start = rs.getObject(1, LocalDate.class);
            var end = rs.getObject(2, LocalDate.class);
            try {
                var approval = OffsetDateTime.parse(rs.getString(4)).atZoneSameInstant(PilotAccess.SEOUL);
                require(approval.toLocalDate().equals(rs.getObject("valid_from", LocalDate.class))
                        && !received.isBefore(approval.toLocalDateTime()) && !approval.toLocalDate().isBefore(start)
                        && !approval.toLocalDate().isAfter(end) && end.equals(order.getBillingCycle().nextBillingDate(start)));
                if (order.getPurpose() == PaymentPurpose.SUBSCRIBE) {
                    require(start.equals(approval.toLocalDate())
                            && !rs.getObject(5, LocalDateTime.class).isAfter(approval.toLocalDateTime()));
                } else {
                    require(start.equals(order.getBillingPeriodStart()) && !approval.toLocalDate()
                            .isAfter(start.plusDays(PaymentCommandTransactionService.RENEWAL_GRACE_DAYS)));
                }
            } catch (java.time.format.DateTimeParseException invalid) {
                throw new BusinessException(BUSINESS_ERROR.INVALID_STATE_TRANSITION);
            }
            return new Period(start, rs.getBigDecimal(3));
        }, order.getOrderId(), payment.getUserSubscription().getId(), payment.getUser().getId(),
                payment.getSubscription().getId(), order.getPurpose().name(), order.getBillingCycle().name(),
                payment.getAmount());
        require(periods.size() == 1);
        return periods.get(0);
    }

    private Quote annual(SubscriptionPayment payment, AdminPaymentRefundCreateRequest.Review review, BigDecimal prior) {
        require(review.noSubsequentUseConfirmed() && payment.getBillingCycle() == BillingCycle.YEARLY);
        require(!laterUse(payment.getPaymentOrder().getOrderId(), review.receivedKst()));
        var period = period(payment, review.receivedKst());
        return calculate(period.start(), review.receivedKst().toLocalDate(), payment.getAmount(), period.monthly(),
                review.usedExtras(), prior);
    }

    private boolean laterUse(String order, LocalDateTime receipt) {
        return db.queryForObject("""
                SELECT COUNT(*) FROM sales_license_period WHERE order_id=? AND (last_delivery_at>=? OR recorded_at>=?)
                """, Integer.class, order, receipt, receipt) > 0;
    }

    private void requireSeparateDuplicate(SubscriptionPayment payment) {
        var order = payment.getPaymentOrder();
        require(db.queryForObject("""
                SELECT COUNT(*) FROM sales_payment_period p
                JOIN payment_orders o ON o.order_id=p.order_id AND o.user_id=p.user_id AND o.status='DONE'
                JOIN subscription_payments s ON s.payment_order_id=o.id AND s.payment_status='DONE'
                WHERE p.user_id=? AND p.user_subscription_id=? AND p.subscription_id=? AND p.billing_cycle=?
                AND p.amount=? AND p.currency='KRW' AND p.purpose=? AND s.pg_transaction_id<>?
                AND NOT EXISTS (SELECT 1 FROM sales_payment_period own WHERE own.order_id=?)
                """, Integer.class, payment.getUser().getId(), payment.getUserSubscription().getId(),
                payment.getSubscription().getId(), payment.getBillingCycle().name(), payment.getAmount(),
                order.getPurpose().name(), payment.getPgTransactionId(), order.getOrderId()) > 0);
    }

    @Override
    @Transactional(propagation = org.springframework.transaction.annotation.Propagation.MANDATORY)
    public void reserve(PaymentRefund refund, AdminPaymentRefundCreateRequest request) {
        var payment = refund.getSubscriptionPayment();
        var review = request.review();
        validate(payment, review, refund.getId());
        var prior = returned(payment);
        var amount = request.amount();
        require(won(amount) && amount.signum() > 0 && amount.add(prior).compareTo(payment.getAmount()) <= 0);
        Quote quote = null;
        if (request.reasonCode() == PaymentRefundReasonCode.CUSTOMER_REQUEST
                && payment.getPaymentOrder().getBillingCycle() == BillingCycle.YEARLY) {
            quote = annual(payment, review, prior);
            require(quote.amount().compareTo(amount) == 0);
        } else {
            // Separate manual decisions, including exceptions and monthly partial refunds.
            require(request.reasonNote() != null && !request.reasonNote().isBlank() && review.usedExtras() == null);
            if (request.reasonCode() == PaymentRefundReasonCode.DUPLICATE_PAYMENT) {
                requireSeparateDuplicate(payment);
            } else {
                period(payment, review.receivedKst());
            }
        }
        db.update("""
                INSERT INTO sales_refund_case (refund_id,case_ref,payment_id,amount,previous_amount,
                  balance_after,received_kst,whole_months,used_extras,evidence_ref) VALUES (?,?,?,?,?,?,?,?,?,?)
                """, refund.getId(), review.caseRef(), payment.getId(), amount, prior,
                payment.getAmount().subtract(prior).subtract(amount), review.receivedKst(),
                quote == null ? null : quote.months(), review.usedExtras(), review.evidenceRef());
    }

    @Override
    @Transactional(propagation = org.springframework.transaction.annotation.Propagation.MANDATORY)
    public void lockExecution(Long refundId) {
        // Take the same lock as downloads and plan changes before the refund row. The committed
        // PROCESSING hold then covers the gap between this transaction and provider submission.
        var ids = db.queryForList("""
                SELECT id FROM user_subscriptions WHERE id=(
                    SELECT p.user_subscription_id FROM subscription_payments p
                    JOIN payment_refunds r ON r.subscription_payment_id=p.id WHERE r.id=?)
                FOR UPDATE
                """, Long.class, refundId);
        if (ids.isEmpty()) throw new BusinessException(BUSINESS_ERROR.RESOURCE_NOT_FOUND);
        require(db.queryForList("""
                SELECT o.id FROM payment_orders o
                WHERE o.user_subscription_id=? AND o.purpose IN ('UPGRADE','RENEWAL')
                  AND o.status IN ('PROCESSING','PROVIDER_SUCCEEDED','PENDING_PROVIDER_CONFIRMATION')
                  AND EXISTS (SELECT 1 FROM payment_refunds r WHERE r.id=? AND r.status='APPROVED')
                FOR UPDATE
                """, Long.class, ids.get(0), refundId).isEmpty());
    }

    private record Reserved(long paymentId, BigDecimal balance, BigDecimal prior, Integer months,
                            AdminPaymentRefundCreateRequest.Review review) {}

    @Override
    @Transactional(readOnly = true)
    public PaymentRefundProviderCommand command(PaymentRefundTransactionService.RefundExecutionClaim claim) {
        require(won(claim.amount()) && claim.amount().signum() > 0 && "KRW".equals(claim.currency()));
        boolean lookup = claim.executionMode() == PaymentRefundTransactionService.RefundExecutionMode.LOOKUP_ONLY;
        var cases = db.query("""
                SELECT c.* FROM sales_refund_case c JOIN payment_refunds r ON r.id=c.refund_id
                JOIN subscription_payments s ON s.id=r.subscription_payment_id AND s.payment_order_id=r.payment_order_id
                WHERE c.refund_id=? AND c.amount=? AND c.payment_id=s.id AND r.amount=c.amount AND s.user_id=r.user_id
                  AND r.status='PROCESSING' AND r.processing_started_at=? AND r.reason_code=?
                  AND r.approved_by IS NOT NULL AND r.executed_by IS NOT NULL AND r.requested_by IS NOT NULL
                """, (rs, n) -> new Reserved(rs.getLong("payment_id"), rs.getBigDecimal("balance_after"),
                rs.getBigDecimal("previous_amount"), rs.getObject("whole_months", Integer.class),
                new AdminPaymentRefundCreateRequest.Review(rs.getString("case_ref"), rs.getString("evidence_ref"),
                        rs.getObject("received_kst", LocalDateTime.class), rs.getBigDecimal("used_extras"),
                        rs.getObject("whole_months") != null)),
                claim.refundId(), claim.amount(), claim.leaseStartedAt(), claim.reason());
        require(cases.size() == 1);
        var reserved = cases.get(0);
        var payment = payments.findWithGraphById(reserved.paymentId())
                .orElseThrow(() -> new BusinessException(BUSINESS_ERROR.RESOURCE_NOT_FOUND));
        validate(payment, reserved.review(), claim.refundId());
        require(payment.getPaymentOrder().getOrderId().equals(claim.orderId())
                && payment.getPgTransactionId().equals(claim.providerPaymentKey())
                && won(reserved.balance()) && won(reserved.prior())
                && payment.getAmount().compareTo(reserved.balance().add(reserved.prior()).add(claim.amount())) == 0);
        if (!lookup) {
            if (PaymentRefundReasonCode.DUPLICATE_PAYMENT.name().equals(claim.reason())) {
                requireSeparateDuplicate(payment);
            } else if (payment.getBillingCycle() == BillingCycle.YEARLY
                    && PaymentRefundReasonCode.CUSTOMER_REQUEST.name().equals(claim.reason())) {
                if (laterUse(claim.orderId(), reserved.review().receivedKst())) throw new ManualReview();
                var quote = annual(payment, reserved.review(), reserved.prior());
                require(Integer.valueOf(quote.months()).equals(reserved.months())
                        && quote.amount().compareTo(claim.amount()) == 0);
            } else {
                require(reserved.months() == null && reserved.review().usedExtras() == null);
                period(payment, reserved.review().receivedKst());
            }
        }
        var history = new HashMap<String, BigDecimal>();
        db.query("""
                SELECT provider_refund_transaction_id, amount FROM payment_refunds
                WHERE subscription_payment_id=? AND status='SUCCEEDED'
                """, rs -> {
            String key = rs.getString(1);
            BigDecimal amount = rs.getBigDecimal(2);
            require(key != null && !key.isBlank() && won(amount) && amount.signum() > 0
                    && history.putIfAbsent(key, amount) == null);
        }, payment.getId());
        require(reserved.prior().compareTo(history.values().stream().reduce(BigDecimal.ZERO, BigDecimal::add)) == 0);
        return new PaymentRefundProviderCommand(claim.providerPaymentKey(), claim.orderId(), claim.amount(),
                claim.reason() + "-" + claim.refundId(), claim.idempotencyKey(),
                new PaymentRefundProviderCommand.Verification(payment.getAmount(), reserved.balance(), lookup, history));
    }

    @Override
    public void check(UserSubscription period) {
        checkHold(db, period);
    }

    public static void checkHold(JdbcTemplate db, UserSubscription period) {
        require(!onHold(db, period, true));
    }

    public static boolean onHold(JdbcTemplate db, UserSubscription period, boolean lock) {
        // A duplicate charge has no paid period of its own. A reason code cannot exempt a real grant.
        return !db.queryForList("""
                SELECT r.id FROM sales_payment_period p JOIN payment_orders o ON o.order_id=p.order_id
                JOIN payment_refunds r ON r.payment_order_id=o.id
                LEFT JOIN sales_entitlement e ON e.order_id=p.order_id
                WHERE p.user_subscription_id=? AND (e.cycle_start=? OR
                    (e.order_id IS NULL AND p.starts_on BETWEEN ? AND ?))
                AND r.status IN ('PROCESSING','PENDING_PROVIDER_CONFIRMATION','SUCCEEDED')
                AND (r.status<>'SUCCEEDED' OR
                """ + UNCORRECTED + ")" + (lock ? " FOR UPDATE" : ""), Long.class,
                period.getId(), period.getStartedAt(), period.getStartedAt(), period.getExpiresAt()).isEmpty();
    }

    private static boolean reference(String value) {
        return value != null && value.matches("[A-Za-z0-9_-]{1,64}");
    }

    private static boolean won(BigDecimal value) {
        return value != null && value.signum() >= 0 && value.stripTrailingZeros().scale() <= 0;
    }

    private static void require(boolean condition) {
        if (!condition) throw new BusinessException(BUSINESS_ERROR.INVALID_STATE_TRANSITION);
    }
}
