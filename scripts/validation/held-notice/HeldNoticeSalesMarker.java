package com.atstudio.atstudio.service.campaign;

import com.atstudio.atstudio.config.B2TestRelease;
import com.atstudio.atstudio.config.ConsentPolicyProperties;
import com.atstudio.atstudio.config.SalesDomain;
import org.junit.jupiter.api.Test;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.jdbc.core.namedparam.NamedParameterJdbcTemplate;
import org.springframework.jdbc.datasource.DriverManagerDataSource;
import org.springframework.web.server.ResponseStatusException;

import java.util.Optional;
import java.util.UUID;

import static com.atstudio.atstudio.service.campaign.MailCampaign.Kind.*;
import static org.assertj.core.api.Assertions.*;
import static org.mockito.Mockito.*;

/** Runs in its own test JVM with exactly one real sales marker on the classpath. */
class HeldNoticeSalesMarker {
    @Test
    void markerRejectsAdsBeforePublicationAndBeforeBothQueueLimits() {
        var loader = CampaignService.class.getClassLoader();
        assertThat(loader.getResource("atstudio-sales-" + System.getProperty("heldNotice.marker"))).isNotNull();
        assertThat(B2TestRelease.packaged()).isFalse();
        assertThat(SalesDomain.enabled(loader)).isTrue();
        assertThat(CampaignService.blockedInTrial(MARKETING)).isTrue();
        for (var kind : new MailCampaign.Kind[]{TERMS, ADVERSE_TERMS, PRIVACY}) {
            assertThat(CampaignService.blockedInTrial(kind)).isFalse();
        }

        var now = CampaignService.now();
        var today = now.toLocalDate();
        var draft = new CampaignService.Draft(MARKETING, MailCampaign.Audience.MEMBERS, null,
                "fixture", "Synthetic event", "Details", null, null, null, today, today);
        var campaigns = mock(MailCampaignRepository.class);
        var service = new CampaignService(campaigns, null, null, null, null, null);
        var old = new MailCampaign(draft, "Details", 1L, now);
        when(campaigns.lock(1L)).thenReturn(Optional.of(old));
        assertThatThrownBy(() -> service.create(draft, 1L))
                .isInstanceOf(ResponseStatusException.class).hasMessageContaining("403");
        assertThatThrownBy(() -> service.publish(1L, 1L))
                .isInstanceOf(ResponseStatusException.class).hasMessageContaining("403");
        assertThat(old.getState()).isEqualTo(MailCampaign.State.DRAFT);

        var db = new JdbcTemplate(new DriverManagerDataSource(
                "jdbc:h2:mem:" + UUID.randomUUID() + ";MODE=MySQL;DB_CLOSE_DELAY=-1"));
        try {
            db.execute("create table mail_campaigns(id bigint, kind varchar(16), state varchar(16), send_on date, audience_fixed_at timestamp)");
            db.execute("create table campaign_recipients(id bigint, campaign_id bigint, status varchar(16))");
            db.update("insert into mail_campaigns select x,'MARKETING','PUBLISHED',?,null from system_range(1,33)", today);
            db.update("insert into mail_campaigns values (34,'PRIVACY','PUBLISHED',?,null)", today);
            db.execute("insert into campaign_recipients select x,x,'PENDING' from system_range(1,34)");
            var audience = new CampaignAudience(new NamedParameterJdbcTemplate(db), new ConsentPolicyProperties(), 0);
            assertThat(audience.awaitingAudience(now)).containsExactly(34L);
            assertThat(audience.due(now)).containsExactly(34L);
        } finally {
            db.execute("shutdown");
        }
    }
}
