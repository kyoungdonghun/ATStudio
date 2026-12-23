package com.atstudio.atstudio.service;

import com.atstudio.atstudio.common.exception.BUSINESS_ERROR;
import com.atstudio.atstudio.common.exception.BusinessException;
import com.atstudio.atstudio.dto.payment.AdminPaymentEntitlementCorrectionRequest;
import com.atstudio.atstudio.entity.*;
import com.atstudio.atstudio.entity.enums.*;
import lombok.RequiredArgsConstructor;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Propagation;
import org.springframework.transaction.annotation.Transactional;

import java.math.BigDecimal;
import java.time.LocalDate;
import java.util.Objects;

@Service
@org.springframework.context.annotation.Conditional(com.atstudio.atstudio.config.SalesDomain.class)
@RequiredArgsConstructor
@Transactional(propagation = Propagation.MANDATORY)
public class SalesPeriodGrant implements PeriodGrant, PeriodCorrection {
    private final JdbcTemplate db;

    @Override
    public void check(UserSubscription period) {
        var current = db.queryForList("""
                SELECT e.order_id FROM sales_entitlement e JOIN sales_payment_period p ON p.order_id=e.order_id
                WHERE e.user_subscription_id=? AND p.user_subscription_id=e.user_subscription_id
                  AND e.cycle_start=? AND e.valid_until=? AND p.ends_on=e.valid_until
                  AND e.replaced_by IS NULL AND e.revoked=FALSE
                  AND p.user_id=? AND p.subscription_id=? AND p.billing_cycle=? FOR UPDATE
                """, String.class, period.getId(), period.getStartedAt(), period.getExpiresAt(),
                period.getUser().getId(), period.getSubscription().getId(), period.getBillingCycle().name());
        require(current.size() == 1);
    }

    @Override
    public void bind(PaymentOrder order, UserSubscription period, LocalDate effectiveOn, LocalDate endsOn) {
        require(!effectiveOn.isAfter(endsOn) && !effectiveOn.isBefore(period.getStartedAt())
                && endsOn.equals(period.getExpiresAt())
                && order.getUser().getId().equals(period.getUser().getId())
                && order.getSubscription().getId().equals(period.getSubscription().getId())
                && order.getBillingCycle() == period.getBillingCycle());
        var validFrom = effectiveOn;
        if (order.getPurpose() == PaymentPurpose.RENEWAL) {
            String approved = db.queryForObject("SELECT approved_at FROM sales_payment_period WHERE order_id=?",
                    String.class, order.getOrderId());
            validFrom = java.time.OffsetDateTime.parse(approved).atZoneSameInstant(PilotAccess.SEOUL).toLocalDate();
            require(!validFrom.isBefore(effectiveOn) && !validFrom.isAfter(endsOn));
        }
        var previous = db.queryForList("""
                SELECT order_id FROM sales_entitlement
                WHERE user_subscription_id=? AND revoked=FALSE AND replaced_by IS NULL
                  AND valid_until>=? FOR UPDATE
                """, String.class, period.getId(), effectiveOn);
        if (order.getPurpose() == PaymentPurpose.UPGRADE) {
            require(previous.size() == 1);
            require(db.update("""
                    UPDATE sales_entitlement SET valid_until=GREATEST(valid_from,?), replaced_by=?
                    WHERE order_id=? AND cycle_start=? AND valid_until=?
                    AND EXISTS (SELECT 1 FROM sales_payment_period p WHERE p.order_id=? AND p.starts_on<=?)
                    """, effectiveOn.minusDays(1), order.getOrderId(), previous.get(0), period.getStartedAt(),
                    endsOn, previous.get(0), effectiveOn) == 1);
        } else {
            require(effectiveOn.equals(period.getStartedAt()));
            if (order.getPurpose() == PaymentPurpose.RENEWAL) {
                require(previous.size() == 1);
                require(db.update("""
                        UPDATE sales_entitlement SET valid_until=?, replaced_by=?
                        WHERE order_id=? AND valid_until=? AND cycle_start<?
                        """, validFrom.isAfter(effectiveOn) ? effectiveOn : effectiveOn.minusDays(1),
                        order.getOrderId(), previous.get(0), effectiveOn, effectiveOn) == 1);
            } else {
                require(order.getPurpose() == PaymentPurpose.SUBSCRIBE && previous.isEmpty());
            }
        }
        require(db.update("""
                INSERT INTO sales_entitlement (order_id,user_subscription_id,cycle_start,valid_from,valid_until)
                SELECT order_id,user_subscription_id,?,?,ends_on FROM sales_payment_period
                WHERE order_id=? AND user_subscription_id=? AND user_id=? AND subscription_id=?
                  AND billing_cycle=? AND starts_on=? AND ends_on=? AND purpose=? AND amount=? AND currency='KRW'
                """, period.getStartedAt(), validFrom, order.getOrderId(), period.getId(), order.getUser().getId(),
                order.getSubscription().getId(), order.getBillingCycle().name(), effectiveOn, endsOn,
                order.getPurpose().name(), order.getAmount()) == 1);
    }

    private record Decision(boolean current, boolean revoke, LocalDate end) {}

    @Override
    public String invalidReason(PaymentRefund refund, UserSubscription current,
                                AdminPaymentEntitlementCorrectionRequest request) {
        return decision(refund, current, request, false, LocalDate.now(PilotAccess.SEOUL)) == null
                ? "Refund and requested disposition do not match an eligible paid period." : null;
    }

    private Decision decision(PaymentRefund refund, UserSubscription pass,
                              AdminPaymentEntitlementCorrectionRequest request, boolean lock, LocalDate today) {
        var order = refund.getPaymentOrder();
        if (refund.getStatus() != PaymentRefundStatus.SUCCEEDED
                || !Objects.equals(request.paymentRefundId(), refund.getId())
                || refund.getAmount().signum() <= 0
                || refund.getReasonCode() == PaymentRefundReasonCode.DUPLICATE_PAYMENT
                || !Objects.equals(order.getUser().getId(), pass.getUser().getId())
                || !Objects.equals(refund.getUser().getId(), pass.getUser().getId())
                || !Objects.equals(order.getSubscription().getId(), request.targetSubscriptionId())
                || request.targetBillingCycle() != order.getBillingCycle()
                || !"KRW".equals(order.getCurrency()) || !"KRW".equals(refund.getCurrency())
                || (order.getPurpose() != PaymentPurpose.SUBSCRIBE && order.getPurpose() != PaymentPurpose.RENEWAL)
                || order.getStatus() != PaymentOrderStatus.DONE) return null;
        var rows = db.query("""
                SELECT e.cycle_start, e.valid_from, e.valid_until, p.starts_on, e.replaced_by
                FROM sales_entitlement e JOIN sales_payment_period p ON p.order_id=e.order_id
                JOIN payment_orders o ON o.order_id=p.order_id AND o.user_id=p.user_id
                    AND o.user_subscription_id=p.user_subscription_id AND o.subscription_id=p.subscription_id
                    AND o.billing_cycle=p.billing_cycle AND o.purpose=p.purpose AND o.status='DONE'
                    AND o.amount=p.amount AND o.currency=p.currency
                WHERE e.order_id=? AND e.user_subscription_id=? AND p.user_subscription_id=e.user_subscription_id
                  AND p.user_id=? AND p.subscription_id=? AND p.amount=? AND p.currency='KRW'
                  AND p.billing_cycle=? AND p.purpose=? AND e.revoked=FALSE
                  AND p.starts_on<=e.valid_from AND e.valid_until<=p.ends_on AND p.approved_at IS NOT NULL
                  AND EXISTS (SELECT 1 FROM payment_refunds r WHERE r.id=? AND r.payment_order_id=o.id AND o.id=?
                    AND r.status='SUCCEEDED' AND r.reason_code<>'DUPLICATE_PAYMENT' AND r.amount=?)
                  AND NOT EXISTS
                  (SELECT 1 FROM sales_entitlement_decision d WHERE d.refund_id=?)
                """ + (lock ? " FOR UPDATE" : ""), (rs, i) -> {
            var start = rs.getObject("cycle_start", LocalDate.class);
            var end = rs.getObject("valid_until", LocalDate.class);
            if (!start.equals(rs.getObject("starts_on", LocalDate.class))
                    || request.targetExpiresAt().isBefore(rs.getObject("valid_from", LocalDate.class))) return null;
            boolean current = start.equals(pass.getStartedAt());
            if (current && (rs.getString("replaced_by") != null || !pass.getExpiresAt().equals(end)
                    || !pass.getSubscription().getId().equals(request.targetSubscriptionId())
                    || pass.getBillingCycle() != request.targetBillingCycle())) return null;
            if (!current && (end.isAfter(pass.getStartedAt()) || request.cancelBillingAgreement()
                    || request.clearPendingChange())) return null;
            return new Decision(current, false, end);
        }, order.getOrderId(), pass.getId(), pass.getUser().getId(), request.targetSubscriptionId(),
                order.getAmount(), order.getBillingCycle().name(), order.getPurpose().name(),
                refund.getId(), order.getId(), refund.getAmount(), refund.getId());
        if (rows.size() != 1 || rows.get(0) == null) return null;
        var row = rows.get(0);
        BigDecimal refunded = db.queryForObject("""
                SELECT COALESCE(SUM(amount),0) FROM payment_refunds WHERE payment_order_id=?
                  AND status='SUCCEEDED' AND reason_code<>'DUPLICATE_PAYMENT'
                """, BigDecimal.class, order.getId());
        if (refunded == null || refunded.signum() <= 0 || refunded.compareTo(order.getAmount()) > 0) return null;
        boolean full = refunded.compareTo(order.getAmount()) == 0;
        var end = request.targetExpiresAt();
        if (end.isAfter(row.end())) return null;
        if (full) {
            if (request.targetStatus() != SubscriptionStatus.EXPIRED || end.isAfter(today)) return null;
        } else if (row.current() && end.equals(row.end())) {
            if (request.targetStatus() != pass.getStatus() || request.cancelBillingAgreement()
                    || request.clearPendingChange()) return null;
            return row;
        } else if (request.targetStatus() != (end.isBefore(today)
                ? SubscriptionStatus.EXPIRED : SubscriptionStatus.CANCELLED)) return null;
        if (!full && row.current() && pass.getStatus() == SubscriptionStatus.EXPIRED
                && request.targetStatus() != SubscriptionStatus.EXPIRED) return null;
        if (row.current() && (!request.cancelBillingAgreement() || !request.clearPendingChange())) return null;
        return new Decision(row.current(), full, end);
    }

    private static boolean activeAdmin(User actor) {
        return actor != null && actor.getRole() == UserRole.ADMIN && !actor.isDeleted();
    }

    private Decision lockedDecision(PaymentEntitlementCorrection correction, UserSubscription current, LocalDate asOf) {
        var refund = correction.getPaymentRefund();
        require(activeAdmin(correction.getApprovedBy())
                && correction.getPaymentOrder().getId().equals(refund.getPaymentOrder().getId())
                && correction.getPaymentOrder().getOrderId().equals(refund.getPaymentOrder().getOrderId())
                && correction.getUser().getId().equals(refund.getUser().getId())
                && correction.getUserSubscription().getId().equals(current.getId())
                && correction.getSubscriptionPayment().getId().equals(refund.getSubscriptionPayment().getId()));
        var request = new AdminPaymentEntitlementCorrectionRequest(refund.getId(),
                correction.getTargetSubscription().getId(), correction.getTargetBillingCycle(),
                correction.getTargetStatus(), correction.getTargetExpiresAt(), correction.isClearPendingChange(),
                correction.isCancelBillingAgreement(), correction.getReasonNote());
        var result = decision(refund, current, request, true, asOf);
        require(result != null);
        return result;
    }

    @Override
    public boolean targetsCurrentPeriod(PaymentEntitlementCorrection correction, UserSubscription current) {
        require(correction.getStatus() == PaymentEntitlementCorrectionStatus.APPROVED);
        var today = LocalDate.now(PilotAccess.SEOUL);
        // Only for failure classification. Never write a disposition using an earlier effective date.
        if (correction.getTargetStatus() == SubscriptionStatus.CANCELLED
                && correction.getTargetExpiresAt().isBefore(today)) {
            require(correction.getApprovedAt() != null);
            var approvalDate = correction.getApprovedAt().atZone(java.time.ZoneId.systemDefault())
                    .withZoneSameInstant(PilotAccess.SEOUL).toLocalDate();
            require(!approvalDate.isAfter(correction.getTargetExpiresAt()));
            return lockedDecision(correction, current, approvalDate).current();
        }
        return lockedDecision(correction, current, today).current();
    }

    @Override
    public boolean apply(PaymentEntitlementCorrection correction, UserSubscription current) {
        require(correction.getStatus() == PaymentEntitlementCorrectionStatus.PROCESSING
                && activeAdmin(correction.getExecutedBy()));
        var result = lockedDecision(correction, current, LocalDate.now(PilotAccess.SEOUL));
        var refund = correction.getPaymentRefund();
        var orderId = refund.getPaymentOrder().getOrderId();
        db.update("INSERT INTO sales_entitlement_decision(refund_id,correction_id,order_id,valid_until,revoked)"
                + " VALUES (?,?,?,?,?)", refund.getId(), correction.getId(), orderId, result.end(), result.revoke());
        db.update("UPDATE sales_entitlement SET valid_until=?, revoked=? WHERE order_id=?",
                result.end(), result.revoke(), orderId);
        return result.current();
    }

    private static void require(boolean valid) {
        if (!valid) throw new BusinessException(BUSINESS_ERROR.INVALID_STATE_TRANSITION);
    }
}
