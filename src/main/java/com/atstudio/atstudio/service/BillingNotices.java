package com.atstudio.atstudio.service;

import com.atstudio.atstudio.entity.BillingAgreement;
import com.atstudio.atstudio.entity.PaymentOrder;
import com.atstudio.atstudio.entity.PaymentRefund;
import com.atstudio.atstudio.entity.Subscription;
import com.atstudio.atstudio.entity.UserSubscription;
import com.atstudio.atstudio.entity.enums.BillingCycle;
import com.atstudio.atstudio.entity.enums.BillingAgreementStatus;
import com.atstudio.atstudio.entity.enums.PaymentPurpose;
import com.atstudio.atstudio.entity.enums.SubscriptionStatus;
import com.atstudio.atstudio.entity.enums.PaymentRefundReasonCode;
import com.atstudio.atstudio.service.mail.BillingMailEvent;

import java.math.BigDecimal;
import java.text.NumberFormat;
import java.time.LocalDate;
import java.util.Locale;
import java.util.UUID;

import static com.atstudio.atstudio.service.mail.BillingMailEvent.Kind.*;

final class BillingNotices {
    private BillingNotices() {}

    static String money(BigDecimal amount) {
        return NumberFormat.getNumberInstance(Locale.KOREA).format(amount) + "원";
    }

    static String plan(Subscription plan, BillingCycle cycle) {
        return plan.getName().replaceAll("\\p{Cc}", " ") + " " + (cycle == BillingCycle.YEARLY ? "연간" : "월간");
    }

    static String renewal(UserSubscription current, LocalDate due) {
        Subscription next = current.renewalSubscription();
        BillingCycle cycle = current.renewalBillingCycle();
        String detail = plan(next, cycle) + " " + money(next.priceFor(cycle, due));
        if (next.priceChangeFor(cycle, due).isPresent()) detail += " (유효한 결제 동의가 있을 때)";
        return detail;
    }

    static BillingMailEvent payment(PaymentOrder order, UserSubscription current, BillingAgreement agreement,
                                    boolean recovered, boolean changed) {
        String reason = switch (order.getPurpose()) {
            case UPGRADE -> "요금제 업그레이드 차액 결제";
            case RENEWAL -> recovered ? "재결제 성공 · 자동 갱신 재개" : "정기 결제";
            default -> "구독 결제";
        };
        String detail = reason + " " + money(order.getAmount()) + "\n주문번호 " + order.getOrderId()
                + "\n현재 이용권 " + plan(current.getSubscription(), current.getBillingCycle())
                + "\n이용 기간 " + current.getStartedAt() + " ~ " + current.getExpiresAt();
        if (changed) {
            detail += "\n예약한 이용권 변경이 이번 갱신부터 적용되었습니다.";
        }
        if (agreement.getNextBillingAt() != null) {
            detail += "\n다음 결제 예정 " + agreement.getNextBillingAt() + " · " + renewal(current, agreement.getNextBillingAt());
        }
        return new BillingMailEvent(order.getUser().getId(), PAYMENT_SUCCEEDED, order.getOrderId(), detail);
    }

    static BillingMailEvent renewalFailure(PaymentOrder order, LocalDate graceEndsAt, LocalDate retry,
                                           boolean stopped) {
        String guide = stopped ? "자동 갱신이 중지되었습니다. 결제 수단을 확인해 주세요."
                : "다음 결제 시도 예정일은 " + retry + "입니다. 등록한 결제 수단을 확인해 주세요.";
        return new BillingMailEvent(order.getUser().getId(), stopped ? SUBSCRIPTION_STOPPED : RENEWAL_FAILED,
                order.getOrderId(), plan(order.getSubscription(), order.getBillingCycle())
                + " 갱신 금액 " + money(order.getAmount()) + "\n주문번호 " + order.getOrderId()
                + "\n3일 유예 종료일 " + graceEndsAt + "\n" + guide);
    }

    static BillingMailEvent expiredAfterFailedRenewal(PaymentOrder order, LocalDate graceEndsAt) {
        return new BillingMailEvent(order.getUser().getId(), SUBSCRIPTION_STOPPED, order.getOrderId(),
                plan(order.getSubscription(), order.getBillingCycle()) + " 갱신 결제의 재시도 기간이 끝나 이용권이 만료되었습니다."
                        + "\n주문번호 " + order.getOrderId() + "\n3일 유예 종료일 " + graceEndsAt);
    }

    static BillingMailEvent cancellation(long owner, UserSubscription current) {
        String detail = "해지 신청을 접수하여 자동 갱신을 해제했습니다.";
        if (current != null) {
            detail += "\n" + plan(current.getSubscription(), current.getBillingCycle())
                    + " 이용 종료일 " + current.getExpiresAt()
                    + "\n이용 종료일까지 다운로드·재다운로드할 수 있습니다. 만료 후에는 다시 구독해야 받을 수 있습니다."
                    + "\n해지 신청으로 환불이 처리되지는 않습니다.";
        }
        return new BillingMailEvent(owner, CANCELLATION_REQUESTED, UUID.randomUUID().toString(), detail);
    }

    static BillingMailEvent change(UserSubscription current, BillingAgreement agreement, String key, String reason) {
        String status = switch (current.getStatus()) {
            case ACTIVE -> "이용 중";
            case CANCELLED -> "해지 신청";
            case EXPIRED -> "만료";
        };
        String detail = reason + "\n현재 이용권 " + plan(current.getSubscription(), current.getBillingCycle())
                + " · " + status + "\n이용 종료일 " + current.getExpiresAt();
        if (agreement != null && agreement.getStatus() == BillingAgreementStatus.ACTIVE
                && current.getStatus() == SubscriptionStatus.ACTIVE
                && agreement.getNextBillingAt() != null) {
            detail += "\n다음 결제 예정 " + agreement.getNextBillingAt() + " · " + renewal(current, agreement.getNextBillingAt());
        }
        return new BillingMailEvent(current.getUser().getId(), CHANGE_CONFIRMED, key, detail);
    }

    static BillingMailEvent refund(PaymentRefund refund) {
        PaymentOrder order = refund.getPaymentOrder();
        String detail = "확정 환불액 " + money(refund.getAmount()) + "\n원결제액 " + money(order.getAmount())
                + "\n주문번호 " + order.getOrderId()
                + "\n이 메일은 위 금액의 환급 결과입니다. 전액 환불된 라이선스는 약관에 따라 종료됩니다."
                + " 이용권 조정이 확정되면 변경된 상태와 종료일을 별도로 안내합니다.";
        if (refund.getReasonCode() == PaymentRefundReasonCode.CUSTOMER_REQUEST
                && order.getBillingCycle() == BillingCycle.YEARLY && order.getPurpose() != PaymentPurpose.UPGRADE) {
            detail += "\n청약철회는 원칙적으로 계약 문서를 받은 날(공급이 더 늦으면 공급 개시일)부터 7일 이내에 요청할 수 있습니다."
                    + " 콘텐츠 이용을 시작한 경우 약관상 고지 등 요건에 따라 철회가 제한될 수 있습니다."
                    + "\n연간 중도 해지는 실결제액에서 경과한 전체 개월 수만큼 정상 월 요금을 차감합니다."
                    + " 나머지 일수는 무료이며 별도로 구매해 이용한 부가서비스만 한 번 차감합니다."
                    + " 환불액의 하한은 0원입니다.";
        }
        return new BillingMailEvent(refund.getUser().getId(), REFUND_SUCCEEDED, "refund-" + refund.getId(), detail);
    }
}
