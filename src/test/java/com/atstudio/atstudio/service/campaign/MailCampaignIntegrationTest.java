package com.atstudio.atstudio.service.campaign;

import com.atstudio.atstudio.config.ConsentPolicyProperties;
import com.atstudio.atstudio.entity.*;
import com.atstudio.atstudio.entity.enums.*;
import com.atstudio.atstudio.repository.*;
import com.atstudio.atstudio.security.CustomUserDetails;
import com.atstudio.atstudio.service.mail.OperationalMailSender;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.boot.webmvc.test.autoconfigure.AutoConfigureMockMvc;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.test.context.bean.override.mockito.MockitoBean;
import org.springframework.test.web.servlet.MockMvc;

import java.math.BigDecimal;
import java.time.LocalDate;
import java.util.List;
import java.util.UUID;

import static com.atstudio.atstudio.service.campaign.MailCampaign.Audience.*;
import static com.atstudio.atstudio.service.campaign.MailCampaign.Kind.*;
import static org.assertj.core.api.Assertions.*;
import static org.mockito.ArgumentMatchers.*;
import static org.mockito.Mockito.*;
import static org.springframework.security.test.web.servlet.request.SecurityMockMvcRequestPostProcessors.user;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.*;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.*;

@SpringBootTest(properties={
        "spring.datasource.url=jdbc:h2:mem:campaignowner;MODE=MySQL;DB_CLOSE_DELAY=-1", "spring.jpa.hibernate.ddl-auto=create-drop",
        "app.background-tasks.enabled=false","app.audio.worker-enabled=false","app.mail.campaigns.dispatch-enabled=false",
        "app.mail.billing.contact-email=fixture.contact@gmail.com","app.consent.policy.marketing-valid-days=60",
        "app.consent.policy.bind-at-signup=true","app.consent.policy.terms-of-service-text=fixture terms",
        "app.consent.policy.privacy-collection-and-use-text=fixture privacy","app.consent.policy.marketing-text=fixture marketing"})
@AutoConfigureMockMvc
class MailCampaignIntegrationTest {
    @Autowired CampaignService service;
    @Autowired CampaignDelivery delivery;
    @Autowired CampaignAudience audience;
    @Autowired MarketingPreferenceService prefs;
    @Autowired MarketingChoiceRepository history;
    @Autowired CampaignRecipientRepository recipients;
    @Autowired UserRepository users;
    @Autowired UserConsentRepository consents;
    @Autowired SubscriptionRepository plans;
    @Autowired UserSubscriptionRepository subscriptions;
    @Autowired ConsentPolicyProperties policies;
    @Autowired MockMvc mvc;
    @Autowired JdbcTemplate db;
    @MockitoBean OperationalMailSender sender;
    User admin;
    LocalDate today;
    @BeforeEach void setUp() {
        db.update("delete from campaign_recipients");
        db.update("delete from mail_campaigns");
        db.update("update users set is_deleted=true where role='USER'");
        admin = account(UserRole.ADMIN,true);
        today = CampaignService.now().toLocalDate();
    }
    private User account(UserRole role, boolean verified) {
        String name = UUID.randomUUID().toString().substring(0, 12);
        return users.saveAndFlush(User.builder().email(name + "@example.invalid").nickname(name).isVerified(verified).role(role).build());
    }
    private void agree(User member) {
        consents.save(UserConsent.agree(member, UserConsentType.MARKETING, policies.getSignupPolicies().marketing().version()));
    }
    private CampaignService.Draft draft(MailCampaign.Kind kind, MailCampaign.Audience target, Long plan, LocalDate end) {
        return new CampaignService.Draft(kind,target,plan, UUID.randomUUID().toString(),"합성 변경", "합성 안내",
                "이전 요건", "새 요건", "시행 전 해지 또는 문의", today,end);
    }
    private void run() {
        for (long id : audience.due(CampaignService.now())) delivery.claim(id).ifPresent(a -> delivery.deliver(a,sender));
    }
    private long row(long campaignId, User member) {
        return db.queryForObject("select id from campaign_recipients where campaign_id=? and user_id=?", Long.class,campaignId,member.getId());
    }
    @Test void adverseAdvanceIndividualPolicyNoticeProtectedUntilEffectiveAndPublishIdempotent() throws Exception {
        var member = account(UserRole.USER,true);
        account(UserRole.USER,false);
        prefs.change(member.getId(),false,null);
        assertThatThrownBy(() -> service.create(draft(ADVERSE_TERMS,MEMBERS,null,today.plusDays(29)),admin.getId())).hasMessageContaining("400");
        var d = draft(ADVERSE_TERMS,MEMBERS,null,today.plusDays(30));
        var c = service.create(d,admin.getId());
        assertThat(c.eligibleNow()).isEqualTo(1);
        assertThatThrownBy(() -> service.create(d,admin.getId())).hasMessageContaining("409");
        var issued = service.publish(c.id(),admin.getId());
        assertThat(issued.publishedBy()).isEqualTo(admin.getId());
        assertThat(service.publish(c.id(),admin.getId()).noticeId()).isEqualTo(issued.noticeId());
        mvc.perform(get("/api/notices/"+issued.noticeId())).andExpect(status().isOk())
                .andExpect(jsonPath("$.data.content").value(org.hamcrest.Matchers.containsString("시행 전 해지")));
        mvc.perform(delete("/api/notices/"+issued.noticeId()).with(user(CustomUserDetails.from(admin)))).andExpect(status().isConflict());
        run(); run();
        verify(sender).send(eq(member.getEmail()),matches("[0-9a-f]{64}"),eq("[AT.M] 이용약관 변경 안내"),
                contains("/notices/"+issued.noticeId()));
        assertThat(service.get(c.id()).counts()).containsEntry(CampaignRecipient.Status.ACCEPTED,1L);
    }
    @Test void marketingUsesCurrentVersionRecentConsentActiveVerifiedNonAdminAndRechecksAtDispatch() {
        var valid=account(UserRole.USER,true); agree(valid);
        var withdrawn=account(UserRole.USER,true); agree(withdrawn);
        var old=account(UserRole.USER,true); agree(old);
        db.update("update user_consents set agreed_at=? where user_id=?",CampaignService.now().minusDays(61),old.getId());
        var previous=account(UserRole.USER,true);
        consents.save(UserConsent.agree(previous,UserConsentType.MARKETING,"superseded"));
        var deleted=account(UserRole.USER,true); agree(deleted);
        var unverified=account(UserRole.USER,false); agree(unverified);
        agree(admin); account(UserRole.USER,true);
        var c=service.create(draft(MARKETING,MEMBERS,null,today.plusDays(2)),admin.getId());
        assertThat(c.eligibleNow()).isEqualTo(3);
        service.publish(c.id(),admin.getId());
        var attempt=delivery.claim(row(c.id(),withdrawn)).orElseThrow();
        prefs.change(withdrawn.getId(),false,null);
        delivery.deliver(attempt,sender);
        db.update("update users set is_deleted=true where id=?",deleted.getId());
        run(); run();
        verify(sender).send(eq(valid.getEmail()),anyString(),eq("(광고) [AT.M] 이벤트 안내"),contains("무료 수신거부"));
        verifyNoMoreInteractions(sender);
        assertThat(service.get(c.id()).counts()).containsEntry(CampaignRecipient.Status.SUPPRESSED,2L);
    }
    @Test void anonymousLinkOnlyWithdrawsItsOwnerAndLaterExplicitGrantRecordsCurrentText() throws Exception {
        var a=account(UserRole.USER,true); agree(a);
        var b=account(UserRole.USER,true); agree(b);
        var c=service.create(draft(MARKETING,MEMBERS,null,today),admin.getId()); service.publish(c.id(),admin.getId());
        var attempt=delivery.claim(row(c.id(),a)).orElseThrow();
        delivery.deliver(attempt,sender);
        var token=attempt.unsubscribeToken();
        assertThat(recipients.findById(attempt.id()).orElseThrow().getTokenHash()).isNotEqualTo(token).hasSize(64);
        for (int i=0;i<2;i++) mvc.perform(post("/api/marketing/unsubscribe").contentType("application/json")
                .content("{\"token\":\""+token+"\"}")).andExpect(status().isNoContent());
        assertThat(prefs.get(a.getId()).allowed()).isFalse();
        assertThat(prefs.get(b.getId()).allowed()).isTrue();
        assertThat(db.queryForObject("select count(*) from marketing_choices where user_id=?",Long.class,a.getId())).isEqualTo(1);
        assertThat(history.findFirstByUserIdOrderByIdDesc(a.getId()).orElseThrow().getSource()).isEqualTo(MarketingChoice.Source.EMAIL_LINK);
        mvc.perform(post("/api/marketing/unsubscribe").contentType("application/json")
                .content("{\"token\":\"bad\"}")).andExpect(status().isBadRequest());
        assertThatThrownBy(() -> prefs.change(a.getId(),true,"old")).hasMessageContaining("400");
        assertThat(prefs.change(a.getId(),true,policies.getSignupPolicies().marketing().version()).allowed()).isTrue();
        db.update("update marketing_choices set expires_at=? where user_id=? and allowed=true", CampaignService.now().minusMinutes(1),a.getId());
        assertThat(prefs.get(a.getId()).allowed()).isFalse();
    }
    @Test void dirtyProviderOutcomeAndOrphanedClaimNeverReplay() throws Exception {
        var a=account(UserRole.USER,true); var b=account(UserRole.USER,true);
        var c=service.create(draft(PRIVACY,MEMBERS,null,today.plusDays(1)),admin.getId());
        service.publish(c.id(),admin.getId());
        assertThat(delivery.claim(row(c.id(),b))).isPresent();
        doThrow(new IllegalStateException("synthetic unknown")).when(sender).send(anyString(),anyString(),anyString(),anyString());
        run(); run();
        verify(sender).send(eq(a.getEmail()),anyString(),eq("[AT.M] 개인정보처리방침 변경 안내"),anyString());
        var counts=service.get(c.id()).counts();
        assertThat(counts).containsEntry(CampaignRecipient.Status.CLAIMED,1L).containsEntry(CampaignRecipient.Status.UNKNOWN,1L);
        mvc.perform(get("/api/admin/mail-campaigns/"+c.id()+"/recipients?status=UNKNOWN")
                .with(user(CustomUserDetails.from(admin)))).andExpect(status().isOk())
                .andExpect(jsonPath("$[0].memberId").value(a.getId())).andExpect(jsonPath("$[0].email").doesNotExist())
                .andExpect(jsonPath("$[0].tokenHash").doesNotExist());
    }
    @Test void planScopeAndExpiredOrFutureCampaignNeverSendsToUnrelatedMembers() {
        var plan=plans.saveAndFlush(Subscription.builder().name("합성 "+UUID.randomUUID().toString().substring(0,6))
                .userType(UserType.INDIVIDUAL).priceMonthly(BigDecimal.ONE).priceYearly(BigDecimal.TEN).build());
        var a=account(UserRole.USER,true); account(UserRole.USER,true);
        subscriptions.saveAndFlush(UserSubscription.builder().user(a).subscription(plan).billingCycle(BillingCycle.MONTHLY)
                .startedAt(today.minusDays(4)).expiresAt(today).status(SubscriptionStatus.CANCELLED).build());
        var c=service.create(draft(TERMS,PLAN,plan.getId(),today.plusDays(2)),admin.getId());
        assertThat(c.eligibleNow()).isEqualTo(1); service.publish(c.id(),admin.getId());
        db.update("update mail_campaigns set send_on=? where id=?",today.plusDays(1),c.id());
        run(); verifyNoInteractions(sender);
        db.update("update mail_campaigns set send_on=?,effective_on=? where id=?",today.minusDays(2),today,c.id());
        run(); verifyNoInteractions(sender);
        assertThat(service.get(c.id()).counts()).containsEntry(CampaignRecipient.Status.SUPPRESSED,1L);
    }
    @Test void scheduledSendFixesCohortOnceOnSendDayIncludingSubsequentVerifiedSignup() {
        var draft = new CampaignService.Draft(ADVERSE_TERMS,MEMBERS,null,"scheduled", "합성 예고","사유","종전","개정","해지",
                today.plusDays(2),today.plusDays(32));
        var c=service.create(draft,admin.getId());
        assertThat(service.publish(c.id(),admin.getId()).audienceFixedAt()).isNull();
        var newcomer=account(UserRole.USER,true);
        assertThat(audience.awaitingAudience(CampaignService.now())).isEmpty();
        db.update("update mail_campaigns set send_on=? where id=?",today,c.id());
        assertThat(audience.awaitingAudience(CampaignService.now())).containsExactly(c.id());
        service.fixDueAudience(c.id()); service.fixDueAudience(c.id());
        assertThat(service.get(c.id()).audienceFixedAt()).isNotNull();
        account(UserRole.USER,true);
        run();
        verify(sender).send(eq(newcomer.getEmail()),anyString(),anyString(),anyString());
        verifyNoMoreInteractions(sender);
    }
    @Test void scheduledPrivacyReevaluatesPlanAndVerificationAtSnapshotAndBeforeDelivery() {
        var plan = plans.saveAndFlush(Subscription.builder().name("test-" + UUID.randomUUID().toString().substring(0,6))
                .userType(UserType.INDIVIDUAL).priceMonthly(BigDecimal.ONE).priceYearly(BigDecimal.TEN).build());
        var retained = account(UserRole.USER, false);
        var withdrawn = account(UserRole.USER, true);
        var expired = account(UserRole.USER, true);
        var future = account(UserRole.USER, true);
        var removed = account(UserRole.USER, true);
        for (var member : List.of(retained, withdrawn, expired, future, removed)) {
            subscriptions.saveAndFlush(UserSubscription.builder().user(member).subscription(plan)
                    .billingCycle(BillingCycle.MONTHLY).startedAt(member == future ? today.plusDays(1) : today)
                    .expiresAt(member == future ? today.plusDays(4) : today)
                    .status(member == retained ? SubscriptionStatus.CANCELLED : SubscriptionStatus.ACTIVE).build());
        }
        var draft = new CampaignService.Draft(PRIVACY, PLAN, plan.getId(), "scheduled-privacy", "정책 변경",
                "사유", "종전", "개정", "문의", today.plusDays(1), today.plusDays(4));
        var c = service.create(draft, admin.getId());
        assertThat(c.eligibleNow()).isEqualTo(3);
        assertThat(service.publish(c.id(), admin.getId()).audienceFixedAt()).isNull();
        var worker = new CampaignDispatcher(delivery, audience, service, sender);
        worker.dispatch();
        assertThat(service.get(c.id()).counts()).isEmpty();
        db.update("update users set is_verified=true where id=?", retained.getId());
        prefs.change(retained.getId(), false, null);
        db.update("update users set is_deleted=true where id=?", removed.getId());
        db.update("update mail_campaigns set send_on=? where id=?", today, c.id());
        service.fixDueAudience(c.id());
        assertThat(service.get(c.id()).counts()).containsOnly(entry(CampaignRecipient.Status.PENDING, 3L));
        var attempt = delivery.claim(row(c.id(), withdrawn)).orElseThrow();
        db.update("update users set is_deleted=true where id=?", withdrawn.getId());
        delivery.deliver(attempt, sender);
        db.update("update user_subscriptions set status='EXPIRED' where user_id=?", expired.getId());
        db.update("update user_subscriptions set started_at=? where user_id=?", today, future.getId());
        worker.dispatch();
        worker.dispatch();
        verify(sender).send(eq(retained.getEmail()), anyString(), eq("[AT.M] 개인정보처리방침 변경 안내"),
                contains("/notices/" + service.get(c.id()).noticeId()));
        verifyNoMoreInteractions(sender);
        assertThat(service.get(c.id()).counts()).containsOnly(entry(CampaignRecipient.Status.ACCEPTED, 1L),
                entry(CampaignRecipient.Status.SUPPRESSED, 2L));
    }

    @Test void publishingRequiresAnAdminAndASecondPublicationCannotAddRecipients() throws Exception {
        var member = account(UserRole.USER, true);
        var c = service.create(draft(TERMS, MEMBERS, null, today.plusDays(1)), admin.getId());
        String url = "/api/admin/mail-campaigns/" + c.id() + "/publish";
        mvc.perform(post(url)).andExpect(status().isUnauthorized());
        mvc.perform(post(url).with(user(CustomUserDetails.from(member)))).andExpect(status().isForbidden());
        assertThat(service.get(c.id()).state()).isEqualTo(MailCampaign.State.DRAFT);
        assertThat(service.get(c.id()).noticeId()).isNull();
        mvc.perform(post(url).with(user(CustomUserDetails.from(admin)))).andExpect(status().isOk());
        var published = service.get(c.id());
        account(UserRole.USER, true);
        mvc.perform(post(url).with(user(CustomUserDetails.from(admin)))).andExpect(status().isOk());
        assertThat(service.get(c.id()).noticeId()).isEqualTo(published.noticeId());
        assertThat(service.get(c.id()).audienceFixedAt()).isEqualTo(published.audienceFixedAt());
        var attempt = delivery.claim(row(c.id(), member)).orElseThrow();
        assertThat(delivery.claim(attempt.id())).isEmpty();
        delivery.deliver(attempt, sender);
        delivery.deliver(attempt, sender);
        run();
        verify(sender).send(eq(member.getEmail()), anyString(), anyString(), anyString());
        verifyNoMoreInteractions(sender);
        assertThat(service.get(c.id()).counts()).containsOnly(entry(CampaignRecipient.Status.ACCEPTED, 1L));
    }
    @Test void signupWithoutBoundAdvertisingTextDoesNotProveEligibility() {
        var member=account(UserRole.USER,true);
        consents.save(UserConsent.agree(member,UserConsentType.MARKETING,"v1"));
        var unbound = new CampaignAudience(new org.springframework.jdbc.core.namedparam.NamedParameterJdbcTemplate(db),
                new ConsentPolicyProperties(),0);
        assertThat(unbound.permitsMarketing(member.getId(),CampaignService.now())).isFalse();
    }
    @Test void adminAndMemberApiEnforceRolesAndOnlyReadOwnSetting() throws Exception {
        var a=account(UserRole.USER,true); agree(a);
        mvc.perform(get("/api/admin/mail-campaigns")).andExpect(status().isUnauthorized());
        mvc.perform(get("/api/admin/mail-campaigns").with(user(CustomUserDetails.from(a)))).andExpect(status().isForbidden());
        mvc.perform(get("/api/users/me/marketing").with(user(CustomUserDetails.from(admin)))).andExpect(status().isForbidden());
        mvc.perform(get("/api/users/me/marketing").with(user(CustomUserDetails.from(a)))).andExpect(status().isOk())
                .andExpect(jsonPath("$.allowed").value(true));
        mvc.perform(put("/api/users/me/marketing").with(user(CustomUserDetails.from(a))).contentType("application/json")
                .content("{\"allowed\":false}")).andExpect(status().isOk()).andExpect(jsonPath("$.allowed").value(false));
        mvc.perform(get("/api/admin/mail-campaigns").with(user(CustomUserDetails.from(admin)))).andExpect(status().isOk());
    }
}
