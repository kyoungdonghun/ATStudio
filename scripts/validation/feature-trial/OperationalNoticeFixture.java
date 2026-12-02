package com.atstudio.atstudio.service;

import com.atstudio.atstudio.entity.Subscription;
import com.atstudio.atstudio.entity.SubscriptionPriceChange;
import com.atstudio.atstudio.entity.UserSubscription;
import com.atstudio.atstudio.entity.enums.BillingCycle;
import com.atstudio.atstudio.service.campaign.CampaignMailContent;
import com.atstudio.atstudio.service.mail.BillingMailEvent;
import java.io.BufferedReader;
import java.io.InputStreamReader;
import java.math.BigDecimal;
import java.nio.charset.StandardCharsets;
import java.time.LocalDate;
import java.time.ZoneId;
import java.util.Arrays;
import java.util.Base64;
import java.util.UUID;
import java.util.stream.Collectors;

/** Candidate template inputs for WI003. The test member has opted into this synthetic advertisement only. */
public final class OperationalNoticeFixture {
    static void row(int stage, String subject, String html) {
        String fields = Arrays.stream(new String[]{subject, html}).map(s ->
                Base64.getEncoder().encodeToString(s.getBytes(StandardCharsets.UTF_8))).collect(Collectors.joining(" "));
        System.out.println(stage + " " + fields);
    }
    static void event(int stage, BillingMailEvent e, String contact) { row(stage, e.kind().subject(), e.kind().html(e.details(), contact)); }
    public static void main(String[] args) throws Exception {
        var input = new BufferedReader(new InputStreamReader(System.in, StandardCharsets.UTF_8));
        String contact = input.readLine(), consent = input.readLine();
        if (contact == null || !contact.matches("[A-Za-z0-9._%+-]{1,64}@gmail\\.com") || input.readLine() != null)
            throw new IllegalArgumentException();
        long owner = 92003L, ticket = 920031L;
        var plan = Subscription.builder().id(owner).name("시험용 이용권 (실제 청구 없음)").build();
        LocalDate date = LocalDate.now(ZoneId.of("Asia/Seoul"));
        var current = UserSubscription.builder().subscription(plan).billingCycle(BillingCycle.MONTHLY).expiresAt(date.plusDays(4)).build();
        event(15, BillingNotices.cancellation(owner, current), contact);
        event(17, BillingMailEvent.operatorIncident(ticket, 1), contact);
        var change = SubscriptionPriceChange.builder().id(ticket).subscription(plan).billingCycle(BillingCycle.MONTHLY)
                .previousAmount(BigDecimal.valueOf(1000)).newAmount(BigDecimal.valueOf(1200)).effectiveOn(date.plusDays(30)).build();
        event(18, PricingConsentService.request(owner, change), contact);
        event(19, BillingMailEvent.inquiryReceived(owner, ticket, true), contact);
        event(20, BillingMailEvent.inquiryUpdated(owner, ticket, "test:" + ticket, "처리 결과가 해결로 변경되었습니다."), contact);
        event(21, BillingMailEvent.operatorInquiry(ticket), contact);
        for (String kind : new String[]{"ADVERSE_TERMS", "PRIVACY"}) {
            String details = "시험용 공지입니다. 실제 정책은 변경되지 않습니다.\n" +
                    (kind.equals("PRIVACY") ? "개인정보처리방침 변경 전 안내" : "이용약관 변경 전 개별 안내") +
                    "\n시행 예정일 " + date.plusDays(32) + "\n시험 조항의 변경 사유와 전문을 공지에서 확인할 수 있습니다.";
            row(kind.equals("PRIVACY") ? 24 : 23, CampaignMailContent.subject(kind),
                    CampaignMailContent.html(kind, details, ticket, null, contact));
        }
        if ("SYNTHETIC_OPT_IN".equals(consent)) {
            String token = Base64.getUrlEncoder().withoutPadding().encodeToString(
                    java.security.MessageDigest.getInstance("SHA-256").digest(UUID.randomUUID().toString().getBytes(StandardCharsets.UTF_8)));
            row(25, CampaignMailContent.subject("MARKETING"), CampaignMailContent.html("MARKETING",
                    "시험 안내입니다. 광고 수신에 동의한 합성 회원의 지정 수신함을 확인합니다. 실제 행사와 구매 혜택은 없습니다.",
                    null, token, contact));
        }
    }
}
