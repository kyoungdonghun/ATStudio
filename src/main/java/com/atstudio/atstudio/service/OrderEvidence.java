package com.atstudio.atstudio.service;

import com.atstudio.atstudio.dto.payment.PurchaseQuote;
import com.atstudio.atstudio.entity.PaymentOrder;
import com.atstudio.atstudio.entity.BillingAgreement;
import com.atstudio.atstudio.entity.UserSubscription;

import java.time.LocalDate;

/** Only the isolated sales build supplies the purchase evidence implementation. */
public interface OrderEvidence {
    String CANCEL = "내 구독 → 구독 취소 → 취소 확정";

    PurchaseQuote prepare(long owner, String orderId, LocalDate nextBillingDate);
    void checkCallback(PaymentOrder order, String quoteId);
    void checkAccepted(PaymentOrder order);
    LocalDate approvalDay(PaymentOrder order);
    void checkChange(UserSubscription period);
    boolean matchesPaidCorrection(UserSubscription proposed, BillingAgreement agreement, boolean lock);
    boolean hasSubmittedOrder(long agreementId);
    boolean isLocalUpgrade(PaymentOrder order);
    void captureTerms(PaymentOrder order, LocalDate pricedOn);
    boolean matchesRenewalTerms(PaymentOrder order, LocalDate pricedOn);
    boolean matchesRenewalNoticeTerms(PaymentOrder order, LocalDate pricedOn);
    void bindPeriod(PaymentOrder order, UserSubscription period);
}
