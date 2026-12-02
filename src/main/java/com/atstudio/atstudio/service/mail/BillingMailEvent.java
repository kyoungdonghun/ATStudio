package com.atstudio.atstudio.service.mail;

import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.util.HexFormat;
import java.util.Objects;

/** Published by a confirmed billing transition inside its database transaction. */
public record BillingMailEvent(long userId, Kind kind, String eventKey, String details) {
    public enum Kind {
        PAYMENT_SUCCEEDED("결제가 완료되었습니다"),
        CHANGE_CONFIRMED("구독 변경이 확정되었습니다"),
        RENEWAL_REMINDER("구독 결제 3일 전 안내"),
        RENEWAL_FAILED("구독 갱신 결제 실패 안내"),
        SUBSCRIPTION_STOPPED("구독 자동 갱신이 중단되었습니다"),
        CANCELLATION_REQUESTED("구독 해지 신청이 접수되었습니다"),
        REFUND_SUCCEEDED("환불이 완료되었습니다"),
        OPERATOR_RECONCILIATION("관리자 결제 점검 요청"),
        PRICE_CONSENT_REQUESTED("구독 요금 변경 동의 요청"),
        INQUIRY_RECEIVED("문의 접수 안내"),
        INQUIRY_ANSWERED("문의 처리 안내"),
        OPERATOR_INQUIRY("관리자 문의 접수 안내");

        private final String title;

        Kind(String title) {
            this.title = title;
        }

        public String subject() {
            return "[AT.M] " + title;
        }

        public boolean operatorOnly() {
            return this == OPERATOR_RECONCILIATION || this == OPERATOR_INQUIRY;
        }

        public String html(String details, String contactEmail) {
            String escaped = details.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
                    .replace("\"", "&quot;").replace("'", "&#39;").replace("\n", "<br>");
            if (operatorOnly()) {
                return "<div><h2>" + title + "</h2><p>" + escaped + "</p></div>";
            }
            return "<div><h2>" + title + "</h2><p>" + escaped + "</p><p>결제 문의 및 권리행사 접수처: "
                    + contactEmail + "</p></div>";
        }
    }

    public BillingMailEvent {
        Objects.requireNonNull(kind);
        if ((kind.operatorOnly() ? userId != 0 : userId <= 0)
                || eventKey == null || eventKey.isBlank() || eventKey.length() > 240
                || details == null || details.isBlank() || details.length() > 1500
                || details.chars().anyMatch(c -> Character.isISOControl(c) && c != '\n')) {
            throw new IllegalArgumentException("Invalid billing notice");
        }
    }

    public static BillingMailEvent operatorIncident(long incidentId, int occurrence) {
        if (incidentId <= 0 || occurrence <= 0) throw new IllegalArgumentException("Invalid incident");
        return new BillingMailEvent(0, Kind.OPERATOR_RECONCILIATION, "incident:" + incidentId + ":" + occurrence,
                "관리자 결제 점검 화면에서 이슈 " + incidentId + "번을 확인해 주세요.");
    }

    public static BillingMailEvent inquiryReceived(long owner, long ticket, boolean rights) {
        return new BillingMailEvent(owner, Kind.INQUIRY_RECEIVED, "question:" + ticket,
                (rights ? "개인정보 권리행사" : "문의") + " 접수번호 " + ticket
                        + "번입니다. 내 문의에서 처리 상태와 본인확인 안내를 확인해 주세요.");
    }

    public static BillingMailEvent operatorInquiry(long ticket) {
        return new BillingMailEvent(0, Kind.OPERATOR_INQUIRY, "question:" + ticket,
                "관리자 문의 관리에서 접수번호 " + ticket + "번을 확인해 주세요.");
    }

    public static BillingMailEvent inquiryUpdated(long owner, long ticket, String eventKey, String update) {
        return new BillingMailEvent(owner, Kind.INQUIRY_ANSWERED, eventKey,
                "접수번호 " + ticket + "번 " + update + " 로그인 후 내 문의에서 확인해 주세요.");
    }

    public String fingerprint() {
        try {
            byte[] bytes = (userId + "|" + kind.name() + "|" + eventKey).getBytes(StandardCharsets.UTF_8);
            return HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(bytes));
        } catch (NoSuchAlgorithmException e) {
            throw new IllegalStateException(e);
        }
    }
}
