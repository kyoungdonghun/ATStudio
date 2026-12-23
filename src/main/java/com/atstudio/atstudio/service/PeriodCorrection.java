package com.atstudio.atstudio.service;

import com.atstudio.atstudio.entity.PaymentEntitlementCorrection;
import com.atstudio.atstudio.entity.UserSubscription;
import com.atstudio.atstudio.entity.PaymentRefund;
import com.atstudio.atstudio.dto.payment.AdminPaymentEntitlementCorrectionRequest;

public interface PeriodCorrection {
    String invalidReason(PaymentRefund refund, UserSubscription current, AdminPaymentEntitlementCorrectionRequest request);
    /** Validate and lock the approved order. Throw on unresolved evidence, return false for a historical period. */
    boolean targetsCurrentPeriod(PaymentEntitlementCorrection correction, UserSubscription current);
    /** Returns true only when the affected order still governs the current subscription. */
    boolean apply(PaymentEntitlementCorrection correction, UserSubscription current);
}
