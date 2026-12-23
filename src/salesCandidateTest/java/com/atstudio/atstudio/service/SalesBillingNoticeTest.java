package com.atstudio.atstudio.service;

import com.atstudio.atstudio.entity.*;
import com.atstudio.atstudio.entity.enums.*;
import com.atstudio.atstudio.config.PaymentProperties;
import com.atstudio.atstudio.repository.BillingAgreementRepository;
import com.atstudio.atstudio.repository.PaymentOrderRepository;
import com.atstudio.atstudio.service.mail.BillingMailEvent;
import com.atstudio.atstudio.service.mail.BillingMailEvent.Kind;
import java.math.BigDecimal;
import java.time.LocalDate;
import java.util.ArrayList;
import java.util.Optional;
import org.junit.jupiter.api.Test;
import org.springframework.test.util.ReflectionTestUtils;

import static org.assertj.core.api.Assertions.assertThat;
import static org.mockito.Mockito.*;

class SalesBillingNoticeTest {
    private final LocalDate due = LocalDate.of(2026, 1, 31);
    private final User owner = User.builder().id(7L).build();
    private final Subscription plan = Subscription.builder().id(1L).name("STANDARD").priceYearly(BigDecimal.valueOf(99000)).build();
    private final UserSubscription period = UserSubscription.builder().user(owner).subscription(plan)
            .billingCycle(BillingCycle.YEARLY).startedAt(due).expiresAt(due.plusYears(1)).build();

    private PaymentOrder order(PaymentPurpose purpose) {
        return PaymentOrder.builder().orderId("synthetic").user(owner).subscription(plan).purpose(purpose)
                .billingCycle(BillingCycle.YEARLY).billingPeriodStart(due).amount(BigDecimal.valueOf(99000))
                .providerPayload("{\"approvedAt\":\"2026-01-31T15:04:00Z\"}").build();
    }

    @Test void retryDoesNotExtendPaidAccessOrChangeTrialCopy() {
        var order = order(PaymentPurpose.RENEWAL);
        var retry = BillingNotices.renewalFailure(order, due.plusDays(3), due.plusDays(1), false, true);
        assertThat(retry.kind()).isEqualTo(Kind.RENEWAL_FAILED);
        assertThat(retry.details()).contains("2026-01-31", "2026-02-03", "최초 시도 포함 최대 3회",
                "2026-02-01", "거절이 확정", "화이트리스트", "신규 사용", "재다운로드").doesNotContain("유예");
        var stopped = BillingNotices.renewalFailure(order, due.plusDays(3), null, true, true);
        assertThat(stopped.kind()).isEqualTo(Kind.SUBSCRIPTION_STOPPED);
        assertThat(stopped.details()).contains("더 이상 재시도하지").doesNotContain("예정일", "null");
        var cancel = BillingNotices.cancellation(7, period, true);
        assertThat(cancel.kind()).isEqualTo(Kind.CANCELLATION_REQUESTED);
        assertThat(cancel.details()).contains("2027-01-31", "자동 갱신을 해제", "환불이 처리되지는", "전액 환불")
                .doesNotContain("재시도");
        assertThat(BillingNotices.renewalFailure(order, due.plusDays(3), null, true, false).details())
                .contains("3일 유예 종료일").doesNotContain("화이트리스트");
    }

    @Test void approvedKoreanDayInsteadOfBillingAnchor() {
        var evidence = mock(SalesOrderEvidence.class, CALLS_REAL_METHODS);
        for (var purpose : new PaymentPurpose[]{PaymentPurpose.UPGRADE, PaymentPurpose.RENEWAL}) {
            var mail = BillingNotices.payment(order(purpose), period, mock(BillingAgreement.class),
                    purpose == PaymentPurpose.RENEWAL, false, evidence);
            assertThat(mail.details()).contains("2026-02-01 ~ 2027-01-31", "한국시간",
                    purpose == PaymentPurpose.UPGRADE ? "기존 이용 종료일" : "재결제 성공").doesNotContain("2026-01-31");
        }
    }

    @Test void ordinaryAndRehearsalCancellationNeverPromiseDownloadsDuringAHold() {
        var details = BillingNotices.cancellation(7, period, false).details();
        assertThat(details).contains("2027-01-31", "서비스 제공 범위", "환불이 처리되지는")
                .doesNotContain("재다운로드할 수 있습니다", "다시 구독해야 받을 수 있습니다");
    }

    @Test void delayedFirstApprovalIsNotReportedAsARetry() {
        var mail = BillingNotices.payment(order(PaymentPurpose.RENEWAL), period, mock(BillingAgreement.class),
                false, false, mock(SalesOrderEvidence.class, CALLS_REAL_METHODS));
        assertThat(mail.details()).contains("2026-02-01", "원래 갱신일", "소급되지 않습니다").doesNotContain("재결제 성공");
    }

    @Test void salesUsesOneReminderPerAgreementAndDueDayWithCurrentTermsAndCancellationRoute() {
        var agreements = mock(BillingAgreementRepository.class);
        var notices = new ArrayList<BillingMailEvent>();
        var service = new RenewalNoticeService(agreements, new PaymentProperties(), e -> notices.add((BillingMailEvent)e));
        var day = service.reminderDueDate();
        var product = Subscription.builder().id(1L).name("STANDARD").priceMonthly(BigDecimal.valueOf(9900))
                .priceYearly(BigDecimal.valueOf(99000)).build();
        var pass = UserSubscription.builder().id(4L).subscription(product).user(owner)
                .billingCycle(BillingCycle.MONTHLY).expiresAt(day).build();
        when(agreements.findReminderSubscription(day, 5)).thenReturn(Optional.of(pass));
        service.capture(5, day);
        assertThat(notices.get(0).details()).doesNotContain(OrderEvidence.CANCEL);
        service.bindSales(mock(OrderEvidence.class), mock(PaymentOrderRepository.class));
        service.capture(5, day);
        var monthly = notices.get(1);
        assertThat(monthly.details()).contains("3일 뒤", day.toString(), "월간 9,900원", OrderEvidence.CANCEL, "환불은 별도");
        pass.schedulePendingChange(product, BillingCycle.YEARLY);
        service.capture(5, day);
        var annual = notices.get(2);
        assertThat(annual.details()).contains("연간 99,000원", OrderEvidence.CANCEL);
        assertThat(annual.fingerprint()).isEqualTo(monthly.fingerprint());
        assertThat(service.reminderAtDispatch(monthly)).contains(annual);
        assertThat(service.matchesCurrent(monthly)).isFalse();
        assertThat(service.reminderAtDispatch(new BillingMailEvent(8, monthly.kind(), monthly.eventKey(), monthly.details())))
                .isEmpty();
        when(agreements.findReminderSubscription(day, 5)).thenReturn(Optional.empty());
        assertThat(service.reminderAtDispatch(annual)).isEmpty();
    }

    @Test void queuedRetryRequiresUnchangedFailureOwnerPeriodAndConsent() {
        var pricing = mock(PricingConsentService.class);
        var service = new RenewalNoticeService(null, new PaymentProperties(), null, pricing);
        var today = service.reminderDueDate().minusDays(3);
        var agreement = BillingAgreement.builder().user(owner).billingKeyCiphertext("synthetic").status(BillingAgreementStatus.ACTIVE)
                .nextBillingAt(today).renewalRetryAt(today.plusDays(1)).build();
        var pass = UserSubscription.builder().user(owner).subscription(plan).billingCycle(BillingCycle.YEARLY)
                .expiresAt(today).build();
        var order = PaymentOrder.builder().orderId("failed").user(owner).subscription(plan).purpose(PaymentPurpose.RENEWAL)
                .billingCycle(BillingCycle.YEARLY).billingPeriodStart(today).amount(BigDecimal.valueOf(99000))
                .providerAttempt(1).status(PaymentOrderStatus.FAILED).userSubscription(pass).billingAgreement(agreement).build();
        var first = BillingNotices.renewalFailure(order, today.plusDays(3), today.plusDays(1), false, true);
        assertThat(service.retryStillScheduled(first)).isTrue(); // legacy mode
        var orders = mock(PaymentOrderRepository.class);
        var evidence = mock(OrderEvidence.class);
        service.bindSales(evidence, orders);
        when(orders.findByOrderId(first.eventKey())).thenReturn(Optional.of(order));
        assertThat(service.retryStillScheduled(first)).isFalse();
        when(pricing.permits(pass, today)).thenReturn(true);
        assertThat(service.retryStillScheduled(first)).isFalse();
        when(evidence.matchesRenewalNoticeTerms(order, today)).thenReturn(true);
        assertThat(service.retryStillScheduled(first)).isTrue();
        pass.schedulePendingChange(plan, BillingCycle.MONTHLY);
        assertThat(service.retryStillScheduled(first)).isFalse();
        pass.clearPendingChange();
        ReflectionTestUtils.setField(plan, "priceYearly", BigDecimal.valueOf(110000));
        assertThat(service.retryStillScheduled(first)).isFalse();
        ReflectionTestUtils.setField(plan, "priceYearly", BigDecimal.valueOf(99000));
        assertThat(service.retryStillScheduled(first)).isTrue();
        assertThat(service.retryStillScheduled(new BillingMailEvent(8, first.kind(), first.eventKey(), first.details()))).isFalse();
        agreement.recordFailedCharge(today.plusDays(2));
        assertThat(service.retryStillScheduled(first)).isFalse();
        agreement.recordFailedCharge(today.plusDays(1));
        ReflectionTestUtils.setField(order, "status", PaymentOrderStatus.DONE);
        assertThat(service.retryStillScheduled(first)).isFalse();
        ReflectionTestUtils.setField(order, "status", PaymentOrderStatus.FAILED);
        agreement.cancel();
        assertThat(service.retryStillScheduled(first)).isFalse();
    }

    @Test void refundAndCorrectionAreDistinctAndUpgradeDoesNotPromiseAnnualFormula() {
        for (var purpose : new PaymentPurpose[]{PaymentPurpose.UPGRADE, PaymentPurpose.RENEWAL}) {
            var refund = PaymentRefund.builder().user(owner).id(9L).paymentOrder(order(purpose))
                    .reasonCode(PaymentRefundReasonCode.CUSTOMER_REQUEST).amount(BigDecimal.valueOf(10000)).build();
            var mail = BillingNotices.refund(refund, refund.getAmount());
            assertThat(mail.details()).contains("10,000원", "99,000원", "이용권 조정이 확정되면");
            if (purpose == PaymentPurpose.RENEWAL) {
                assertThat(mail.details()).contains("접수일(한국시간)", "구매 당시 정상 월 요금", "전체 개월", "별도 검토", "부가서비스", "기환급액",
                        "원래 갱신일부터", "실제 승인일부터");
            } else assertThat(mail.details()).doesNotContain("전체 개월");
        }
    }

    @Test void duplicateReturnDoesNotTerminateOriginalPurchase() {
        var refund = PaymentRefund.builder().user(owner).id(10L).paymentOrder(order(PaymentPurpose.SUBSCRIBE))
                .reasonCode(PaymentRefundReasonCode.DUPLICATE_PAYMENT).amount(BigDecimal.valueOf(99000)).build();
        assertThat(BillingNotices.refund(refund, refund.getAmount()).details()).contains("정상 구매", "영향이 없습니다")
                .doesNotContain("종료", "전체 개월");
        var stop = BillingNotices.priceStopped(period, 5);
        assertThat(stop.kind()).isEqualTo(Kind.SUBSCRIPTION_STOPPED);
        assertThat(stop.details()).contains("동의가 없어", "2027-01-31", "처음 게시").doesNotContain("재시도");
    }

    @Test void priceRequestDoesNotPromiseChargeOnEffectiveDate() {
        var pricing = new PricingConsentService(null, null, null, null, null, null);
        ReflectionTestUtils.setField(pricing, "evidence", mock(OrderEvidence.class));
        var revision = SubscriptionPriceChange.builder().id(9L).subscription(plan).billingCycle(BillingCycle.YEARLY)
                .effectiveOn(due).previousAmount(BigDecimal.TEN).newAmount(BigDecimal.valueOf(20)).build();
        assertThat(pricing.request(7, revision).details()).contains("갱신일", "유효한 동의", "10원 → 20원",
                "청구하지 않습니다").doesNotContain("매년 결제됩니다");
    }
}
