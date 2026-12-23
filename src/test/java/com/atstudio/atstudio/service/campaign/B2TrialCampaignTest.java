package com.atstudio.atstudio.service.campaign;

import com.atstudio.atstudio.config.B2TestRelease;
import com.atstudio.atstudio.config.SalesDomain;
import com.atstudio.atstudio.config.ConsentPolicyProperties;
import com.atstudio.atstudio.entity.User;
import com.atstudio.atstudio.repository.UserRepository;
import com.atstudio.atstudio.service.B2TrialService;
import com.atstudio.atstudio.service.B2TrialWorkGate;
import com.atstudio.atstudio.service.mail.OperationalMailSender;
import org.junit.jupiter.api.Test;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.jdbc.core.namedparam.NamedParameterJdbcTemplate;
import org.springframework.jdbc.datasource.DriverManagerDataSource;
import org.springframework.test.util.ReflectionTestUtils;
import org.springframework.web.server.ResponseStatusException;

import java.util.List;
import java.util.Optional;
import java.util.UUID;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;
import static org.mockito.Mockito.*;

class B2TrialCampaignTest {
    @Test
    void audienceExcludesClosingStaleUnverifiedAndOrdinaryUsers() {
        var db = new JdbcTemplate(new DriverManagerDataSource(
                "jdbc:h2:mem:" + UUID.randomUUID() + ";MODE=MySQL;DB_CLOSE_DELAY=-1"));
        try (var marker = mockStatic(B2TestRelease.class)) {
            marker.when(B2TestRelease::packaged).thenReturn(true);
            db.execute("CREATE TABLE b2_trial_control(id int, closed_at timestamp)");
            db.execute("INSERT INTO b2_trial_control VALUES (1,null)");
            db.execute("CREATE TABLE users(id bigint, is_deleted boolean, is_verified boolean, role varchar(10))");
            db.execute("CREATE TABLE b2_trial_members(user_id bigint, closing_at timestamp, accepted_at timestamp, terms_version varchar(100), privacy_version varchar(100), source varchar(20))");
            db.execute("INSERT INTO users SELECT X,false,X<>5,'USER' FROM SYSTEM_RANGE(1,5)");
            db.execute("""
                    INSERT INTO b2_trial_members VALUES
                        (1,null,current_timestamp,'current','current','SIGNUP'),
                        (2,current_timestamp,current_timestamp,'current','current','SIGNUP'),
                        (3,null,current_timestamp,'CURRENT','current','SIGNUP'),
                        (5,null,current_timestamp,'current','current','SIGNUP')
                    """);
            var policies = mock(ConsentPolicyProperties.class);
            var doc = new ConsentPolicyProperties.Document("current","local");
            when(policies.getSignupPolicies()).thenReturn(new ConsentPolicyProperties.SignupPolicies(doc,doc,doc));
            var audience = new CampaignAudience(new NamedParameterJdbcTemplate(db), policies, 0);
            var campaign = mock(MailCampaign.class);
            when(campaign.getAudience()).thenReturn(MailCampaign.Audience.MEMBERS);
            when(campaign.getKind()).thenReturn(MailCampaign.Kind.TERMS);
            assertThat(audience.count(campaign, CampaignService.now())).isOne();
            assertThat(audience.stillEligible(campaign,1L,CampaignService.now())).isTrue();
            db.execute("CREATE TABLE mail_campaigns(id bigint, state varchar(15), send_on date, kind varchar(16), audience_fixed_at timestamp)");
            db.execute("INSERT INTO mail_campaigns SELECT X,'PUBLISHED',current_date,'MARKETING',null FROM SYSTEM_RANGE(1,35)");
            db.execute("INSERT INTO mail_campaigns VALUES(36,'PUBLISHED',current_date,'TERMS',null)");
            db.execute("CREATE TABLE campaign_recipients(id bigint, campaign_id bigint, user_id bigint, status varchar(15))");
            db.execute("INSERT INTO campaign_recipients SELECT X,36,4,'PENDING' FROM SYSTEM_RANGE(1,35)");
            db.execute("INSERT INTO campaign_recipients SELECT X+35,X,1,'PENDING' FROM SYSTEM_RANGE(1,35)");
            db.execute("INSERT INTO campaign_recipients VALUES(71,36,1,'PENDING')");
            assertThat(audience.awaitingAudience(CampaignService.now())).containsExactly(36L);
            assertThat(audience.due(CampaignService.now())).containsExactly(71L);
            when(campaign.getKind()).thenReturn(MailCampaign.Kind.MARKETING);
            assertThat(audience.count(campaign, CampaignService.now())).isZero();
            assertThat(audience.stillEligible(campaign,1L,CampaignService.now())).isFalse();
            when(campaign.getKind()).thenReturn(MailCampaign.Kind.TERMS);
            db.execute("UPDATE b2_trial_control SET closed_at=current_timestamp");
            assertThat(audience.count(campaign, CampaignService.now())).isZero();
        } finally {
            db.execute("SHUTDOWN");
        }
    }

    @org.junit.jupiter.params.ParameterizedTest
    @org.junit.jupiter.params.provider.ValueSource(booleans = {true, false})
    void trialRefusesAdvertisingEvenAfterPublicationOrClaimWithoutChangingExistingRows(boolean sales) {
        try (var marker = mockStatic(B2TestRelease.class); var domain = mockStatic(SalesDomain.class)) {
            marker.when(B2TestRelease::packaged).thenReturn(!sales);
            domain.when(() -> SalesDomain.enabled(CampaignService.class.getClassLoader())).thenReturn(sales);
            for (var kind : List.of(MailCampaign.Kind.TERMS, MailCampaign.Kind.ADVERSE_TERMS, MailCampaign.Kind.PRIVACY))
                assertThat(CampaignService.blockedInTrial(kind)).isFalse();
            var campaigns = mock(MailCampaignRepository.class);
            var recipients = mock(CampaignRecipientRepository.class);
            var audience = mock(CampaignAudience.class);
            var users = mock(UserRepository.class);
            var sender = mock(OperationalMailSender.class);
            var service = new CampaignService(campaigns, recipients, audience, users, null, null);
            var delivery = new CampaignDelivery(recipients, campaigns, audience, users, "service@example.invalid");
            var today = CampaignService.now().toLocalDate();
            var draft = new CampaignService.Draft(MailCampaign.Kind.MARKETING, MailCampaign.Audience.MEMBERS,
                    null, "trial", "event", "details", null, null, null, today, today.plusDays(1));
            assertThatThrownBy(() -> service.create(draft, 1L)).isInstanceOf(ResponseStatusException.class)
                    .hasMessageContaining("403");
            verifyNoInteractions(campaigns);
            var campaign = new MailCampaign(draft, "details", 1L, CampaignService.now());
            when(campaigns.lock(9L)).thenReturn(Optional.of(campaign));
            assertThatThrownBy(() -> service.publish(9L, 1L)).isInstanceOf(ResponseStatusException.class)
                    .hasMessageContaining("403");
            assertThat(campaign.getState()).isEqualTo(MailCampaign.State.DRAFT);
            campaign.publish(1L, CampaignService.now(), null);
            service.fixDueAudience(9L);
            assertThat(campaign.getAudienceFixedAt()).isNull();
            when(campaigns.findById(9L)).thenReturn(Optional.of(campaign));
            var row = mock(CampaignRecipient.class);
            when(row.getStatus()).thenReturn(CampaignRecipient.Status.PENDING, CampaignRecipient.Status.CLAIMED);
            when(row.getCampaignId()).thenReturn(9L);
            when(recipients.lock(10L)).thenReturn(Optional.of(row));
            assertThat(delivery.claim(10L)).isEmpty();
            delivery.deliver(new CampaignDelivery.Attempt(10L, "fixture"), sender);
            verify(row, never()).claim(any(), any());
            verify(row, never()).finish(any(), any());
            verifyNoInteractions(sender, audience, users);
        }
    }

    @Test
    void suspendedQueueIsNotClaimedAndStatusIsCheckedAgainBeforeSend() {
        try (var marker = mockStatic(B2TestRelease.class)) {
            marker.when(B2TestRelease::packaged).thenReturn(true);
            var sender = mock(OperationalMailSender.class);
            var members = mock(B2TrialService.class);
            var gate = mock(B2TrialWorkGate.class);
            var recipients = mock(CampaignRecipientRepository.class);
            var campaigns = mock(MailCampaignRepository.class);
            var service = mock(CampaignService.class);
            var users = mock(UserRepository.class);
            var user = mock(User.class);
            when(user.getId()).thenReturn(1L);
            when(user.getEmail()).thenReturn("trial@example.invalid");
            when(users.findByIdForUpdate(1L)).thenReturn(Optional.of(user));
            var audience = mock(CampaignAudience.class);
            when(audience.awaitingAudience(any())).thenReturn(List.of(9L));
            when(audience.due(any())).thenReturn(List.of(10L));
            when(audience.stillEligible(any(),anyLong(),any())).thenReturn(true);
            var delivery = new CampaignDelivery(recipients,campaigns,audience,users,"fixture.contact@gmail.com");
            var worker = new CampaignDispatcher(delivery,audience,service,sender);
            for (Object instance : List.of(delivery,worker))
                ReflectionTestUtils.invokeMethod(instance,"bindTrial",gate,members,mock(JdbcTemplate.class));

            worker.dispatch();
            verifyNoInteractions(sender, recipients, service);
            doAnswer(call -> { call.<Runnable>getArgument(0).run(); return null; }).when(gate).run(any());
            var campaign = mock(MailCampaign.class);
            var today = CampaignService.now().toLocalDate();
            when(campaign.getId()).thenReturn(9L);
            when(campaign.getKind()).thenReturn(MailCampaign.Kind.TERMS);
            when(campaign.getSendOn()).thenReturn(today);
            when(campaign.lastSendDate()).thenReturn(today.plusDays(2));
            when(campaign.getDetails()).thenReturn("Local fixture");
            when(campaign.getNoticeId()).thenReturn(11L);
            when(campaigns.findById(9L)).thenReturn(Optional.of(campaign));
            var row = mock(CampaignRecipient.class);
            when(row.getId()).thenReturn(10L);
            when(row.getStatus()).thenReturn(CampaignRecipient.Status.PENDING, CampaignRecipient.Status.CLAIMED,
                    CampaignRecipient.Status.PENDING, CampaignRecipient.Status.CLAIMED);
            when(row.getCampaignId()).thenReturn(9L);
            when(row.getUserId()).thenReturn(1L);
            when(recipients.lock(10L)).thenReturn(Optional.of(row));
            when(members.current(1L)).thenReturn(true,false,true,true);
            worker.dispatch();
            verify(row).finish(eq(CampaignRecipient.Status.SUPPRESSED),any());
            verifyNoInteractions(sender);
            worker.dispatch();
            verify(sender,times(1)).send(eq("trial@example.invalid"),any(),any(),any());
        }
    }
}
