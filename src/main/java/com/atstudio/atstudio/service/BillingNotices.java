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

    private static final String LAPSE = "\n미갱신 시 유료 이용 종료일 다음 날부터 신규 사용과 다운로드·재다운로드가 중단됩니다."
            + " 유효 기간에 제작하고 처음 게시한 콘텐츠는 당시 허용 범위에서 유지할 수 있으나 화이트리스트는 유지되지 않습니다."
            + " 전액 환불된 라이선스는 별도로 종료됩니다.";

    static String retryGuide(LocalDate retryEnd, boolean stopped) {
        LocalDate paidThrough = retryEnd.minusDays(PaymentCommandTransactionService.RENEWAL_GRACE_DAYS);
        return "유료 이용 종료일 " + paidThrough + " (한국시간). 재시도로 이용 기간이 연장되지 않습니다."
                + (stopped ? " 자동 갱신이 중지되어 더 이상 재시도하지 않습니다."
                : " 결제 거절이 확정된 경우에만 " + retryEnd + "까지 최초 시도 포함 최대 "
                        + PaymentCommandTransactionService.RENEWAL_MAX_RETRY_COUNT + "회 결제를 시도합니다. 결제 수단을 확인해 주세요.")
                + LAPSE;
    }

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
                                    boolean recovered, boolean changed, OrderEvidence evidence) {
        String reason = switch (order.getPurpose()) {
            case UPGRADE -> "요금제 업그레이드 차액 결제";
            case RENEWAL -> recovered ? "재결제 성공 · 자동 갱신 재개" : "정기 결제";
            default -> "구독 결제";
        };
        LocalDate accessStart = evidence == null ? current.getStartedAt() : evidence.approvalDay(order);
        String detail = reason + " " + money(order.getAmount()) + "\n주문번호 " + order.getOrderId()
                + "\n현재 이용권 " + plan(current.getSubscription(), current.getBillingCycle())
                + "\n이용 기간 " + accessStart + " ~ " + current.getExpiresAt();
        if (evidence != null) {
            detail += " (한국시간, 종료일 포함)";
            if (order.getPurpose() == PaymentPurpose.UPGRADE) {
                detail += "\n업그레이드는 즉시 적용되며 기존 이용 종료일은 유지됩니다.";
            } else if (order.getPurpose() == PaymentPurpose.RENEWAL && (recovered
                    || accessStart.isAfter(order.getBillingPeriodStart()))) {
                detail += "\n기간은 원래 갱신일을 기준으로 계산합니다. 결제 전 중단 기간에 신규 이용 권한이 소급되지 않습니다.";
            }
        }
        if (changed) {
            detail += "\n예약한 이용권 변경이 이번 갱신부터 적용되었습니다.";
        }
        if (agreement.getNextBillingAt() != null) {
            detail += "\n다음 결제 예정 " + agreement.getNextBillingAt() + " · " + renewal(current, agreement.getNextBillingAt());
        }
        return new BillingMailEvent(order.getUser().getId(), PAYMENT_SUCCEEDED, order.getOrderId(), detail);
    }

    static BillingMailEvent renewalFailure(PaymentOrder order, LocalDate graceEndsAt, LocalDate retry,
                                           boolean stopped, boolean sales) {
        String guide = stopped ? "자동 갱신이 중지되었습니다. 결제 수단을 확인해 주세요."
                : "다음 결제 시도 예정일은 " + retry + "입니다. 등록한 결제 수단을 확인해 주세요.";
        return new BillingMailEvent(order.getUser().getId(), stopped ? SUBSCRIPTION_STOPPED : RENEWAL_FAILED,
                order.getOrderId(), plan(order.getSubscription(), order.getBillingCycle())
                + " 갱신 금액 " + money(order.getAmount()) + "\n주문번호 " + order.getOrderId()
                + "\n" + (sales ? retryGuide(graceEndsAt, stopped)
                        + (stopped ? "" : "\n다음 결제 시도 예정일 " + retry)
                        : "3일 유예 종료일 " + graceEndsAt + "\n" + guide));
    }

    static BillingMailEvent expiredAfterFailedRenewal(PaymentOrder order, LocalDate graceEndsAt) {
        return new BillingMailEvent(order.getUser().getId(), SUBSCRIPTION_STOPPED, order.getOrderId(),
                plan(order.getSubscription(), order.getBillingCycle()) + " 갱신 결제의 재시도 기간이 끝나 이용권이 만료되었습니다."
                        + "\n주문번호 " + order.getOrderId() + "\n3일 유예 종료일 " + graceEndsAt);
    }

    static BillingMailEvent renewalTermsStopped(PaymentOrder order) {
        return new BillingMailEvent(order.getUser().getId(), SUBSCRIPTION_STOPPED, order.getOrderId(),
                "기존 갱신 조건을 확인할 수 없어 자동 갱신과 결제 재시도를 중단했습니다."
                        + "\n주문번호 " + order.getOrderId()
                        + "\n유료 이용 종료일 " + order.getBillingPeriodStart() + " (한국시간)" + LAPSE);
    }

    static BillingMailEvent priceStopped(UserSubscription current, long agreementId) {
        return new BillingMailEvent(current.getUser().getId(), SUBSCRIPTION_STOPPED,
                "price-stop:" + agreementId + ":" + current.getExpiresAt(),
                "변경 요금에 대한 유효한 동의가 없어 이번 갱신 결제를 중단했습니다."
                        + "\n유료 이용 종료일 " + current.getExpiresAt() + " (한국시간)" + LAPSE);
    }

    static BillingMailEvent cancellation(long owner, UserSubscription current, boolean sales) {
        String detail = "해지 신청을 접수하여 자동 갱신을 해제했습니다.";
        if (current != null) {
            detail += "\n" + plan(current.getSubscription(), current.getBillingCycle())
                    + " 이용 종료일 " + current.getExpiresAt()
                    + (sales ? " (한국시간, 종료일 포함)" + LAPSE
                    : "\n다운로드·재다운로드 가능 여부는 이용권 상태와 서비스 제공 범위에 따라 달라집니다.")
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

    static BillingMailEvent refund(PaymentRefund refund, BigDecimal salesReturned) {
        PaymentOrder order = refund.getPaymentOrder();
        boolean sales = salesReturned != null;
        String detail = "확정 환불액 " + money(refund.getAmount()) + "\n원결제액 " + money(order.getAmount())
                + "\n주문번호 " + order.getOrderId();
        if (!sales) {
            detail += "\n이 메일은 위 금액의 환급 결과입니다. 전액 환불된 라이선스는 약관에 따라 종료됩니다."
                    + " 이용권 조정이 확정되면 변경된 상태와 종료일을 별도로 안내합니다.";
        } else if (refund.getReasonCode() == PaymentRefundReasonCode.DUPLICATE_PAYMENT) {
            detail = "중복 청구 반환액 " + money(refund.getAmount()) + "\n주문번호 " + order.getOrderId()
                    + "\n별도 중복 청구에 대한 반환으로 정상 구매의 이용 권한에는 영향이 없습니다.";
        } else {
            detail += "\n이 주문의 누적 환불액 " + money(salesReturned);
            detail += salesReturned.compareTo(order.getAmount()) == 0
                    ? "\n전액 환불로 해당 주문의 라이선스가 종료됩니다. 약관 제21조 제9항에 따라 해당 파일을 삭제하고"
                    + " 기존 게시물은 게시 중단, 음원 교체 또는 별도 합의가 필요합니다."
                    : "\n부분 환불입니다. 이 금액만으로 해당 주문의 이용 권한이 종료되지는 않습니다.";
            detail += "\n환급과 별도로 이용 권한 정정이 진행 중입니다. 현재 이용권 조정이 확정되면"
                    + " 변경된 상태와 종료일을 별도로 안내합니다.";
        }
        if (refund.getReasonCode() == PaymentRefundReasonCode.CUSTOMER_REQUEST
                && order.getBillingCycle() == BillingCycle.YEARLY && order.getPurpose() != PaymentPurpose.UPGRADE) {
            detail += sales
                    ? "\n연간 중도 해지 환불은 신청 접수일(한국시간) 기준으로 실결제액에서 구매 당시 정상 월 요금에"
                    + " 경과한 전체 개월 수를 곱한 금액, 별도 구매해 사용한 부가서비스 금액과 기환급액을 각각 한 번씩 차감합니다."
                    + " 한 달 미만의 나머지 일수는 차감하지 않으며 최소 환불액은 0원입니다."
                    + (order.getPurpose() == PaymentPurpose.RENEWAL
                    ? " 늦게 갱신된 경우에도 개월 수는 원래 갱신일부터 계산하며 이용은 실제 승인일부터 가능합니다." : "")
                    + " 접수 후 이용 내역은 별도 검토합니다."
                    : "\n청약철회는 원칙적으로 계약 문서를 받은 날(공급이 더 늦으면 공급 개시일)부터 7일 이내에 요청할 수 있습니다."
                    + " 콘텐츠 이용을 시작한 경우 약관상 고지 등 요건에 따라 철회가 제한될 수 있습니다."
                    + "\n연간 중도 해지는 실결제액에서 경과한 전체 개월 수만큼 정상 월 요금을 차감합니다."
                    + " 나머지 일수는 무료이며 별도로 구매해 이용한 부가서비스만 한 번 차감합니다."
                    + " 환불액의 하한은 0원입니다.";
        }
        return new BillingMailEvent(refund.getUser().getId(), REFUND_SUCCEEDED, "refund-" + refund.getId(), detail);
    }
}
