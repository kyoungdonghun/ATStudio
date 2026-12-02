package com.atstudio.atstudio.service.campaign;

import java.util.Objects;

/** Shared by the application dispatcher and the designated-mailbox verifier. */
public final class CampaignMailContent {
    private CampaignMailContent() {}

    private static String heading(MailCampaign.Kind kind) {
        return switch (kind) {
            case TERMS, ADVERSE_TERMS -> "이용약관 변경 안내";
            case PRIVACY -> "개인정보처리방침 변경 안내";
            case MARKETING -> "이벤트 안내";
        };
    }

    public static String subject(String kind) {
        var type = MailCampaign.Kind.valueOf(kind);
        return (type == MailCampaign.Kind.MARKETING ? "(광고) [AT.M] " : "[AT.M] ") + heading(type);
    }

    public static String html(String kind, String details, Long publicNoticeId, String unsubscribeToken, String contact) {
        var type = MailCampaign.Kind.valueOf(kind);
        if (contact == null || !contact.matches("[A-Za-z0-9._%+-]{1,64}@gmail\\.com")) {
            throw new IllegalArgumentException("Missing campaign contact");
        }
        String escaped = Objects.requireNonNull(details).replace("&", "&amp;").replace("<", "&lt;")
                .replace(">", "&gt;").replace("\"", "&quot;").replace("'", "&#39;").replace("\n", "<br>");
        String content = "<div><h2>" + heading(type) + "</h2><p>" + escaped + "</p>";
        if (type == MailCampaign.Kind.MARKETING) {
            if (unsubscribeToken == null || !unsubscribeToken.matches("[A-Za-z0-9_-]{43}") || publicNoticeId != null) {
                throw new IllegalArgumentException("Missing unsubscribe reference");
            }
            return content + "<p><a href=\"https://atmusic.co.kr/marketing/unsubscribe#token="
                    + unsubscribeToken + "\">무료 수신거부</a></p><p>발신자: AT.M · 문의: " + contact + "</p></div>";
        }
        if (publicNoticeId == null || publicNoticeId < 1 || unsubscribeToken != null) {
            throw new IllegalArgumentException("Missing policy notice reference");
        }
        return content + "<p><a href=\"https://atmusic.co.kr/notices/" + publicNoticeId
                + "\">변경 공지 보기</a></p><p>문의: " + contact + "</p></div>";
    }
}
