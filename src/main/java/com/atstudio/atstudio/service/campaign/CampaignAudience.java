package com.atstudio.atstudio.service.campaign;

import com.atstudio.atstudio.config.ConsentPolicyProperties;
import com.atstudio.atstudio.config.B2TestRelease;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.jdbc.core.namedparam.MapSqlParameterSource;
import org.springframework.jdbc.core.namedparam.NamedParameterJdbcTemplate;
import org.springframework.stereotype.Repository;

import java.time.LocalDateTime;
import java.util.List;

@Repository
class CampaignAudience {
    // A later recorded profile or email decision always supersedes signup evidence.
    private static final String CONSENT = """
            (exists (select 1 from marketing_choices m where m.user_id=u.id
                 and m.id=(select max(last_choice.id) from marketing_choices last_choice where last_choice.user_id=u.id)
                 and m.allowed=true and cast(m.policy_version as binary(100))=cast(:version as binary(100))
                 and (m.expires_at is null or m.expires_at>:now))
             or (not exists (select 1 from marketing_choices any_choice where any_choice.user_id=u.id)
                 and exists (select 1 from user_consents s where s.user_id=u.id and s.consent_type='MARKETING'
                 and cast(s.policy_version as binary(100))=cast(:version as binary(100))
                 and (:unlimited=true or s.agreed_at>:oldest))))
            """;
    private static final String MEMBERS = """
            from users u where u.role='USER' and u.is_deleted=false and u.is_verified=true
            """;
    private final NamedParameterJdbcTemplate jdbc;
    private final ConsentPolicyProperties policies;
    private final int validDays;

    CampaignAudience(NamedParameterJdbcTemplate jdbc, ConsentPolicyProperties policies,
                     @Value("${app.consent.policy.marketing-valid-days:0}") int validDays) {
        if (validDays < 0 || validDays > 36500) throw new IllegalArgumentException("Invalid marketing consent period");
        this.jdbc = jdbc;
        this.policies = policies;
        this.validDays = validDays;
    }

    String version() {
        var bound = policies.getSignupPolicies();
        return bound == null ? null : bound.marketing().version();
    }

    LocalDateTime expiry(LocalDateTime agreed) {
        return validDays == 0 ? null : agreed.plusDays(validDays);
    }

    private MapSqlParameterSource parameters(LocalDateTime now) {
        var args = new MapSqlParameterSource().addValue("now", now).addValue("today", now.toLocalDate())
                .addValue("version", version()).addValue("unlimited", validDays == 0)
                .addValue("oldest", now.minusDays(validDays));
        if (B2TestRelease.packaged()) {
            var current = policies.getSignupPolicies();
            args.addValue("terms", current.terms().version()).addValue("privacy", current.privacy().version());
        }
        return args;
    }

    private String eligible(MailCampaign campaign) {
        if (CampaignService.blockedInTrial(campaign.getKind())) return MEMBERS + " and 1=0";
        String sql = MEMBERS;
        if (B2TestRelease.packaged()) sql += """
                and exists (select 1 from b2_trial_members m join b2_trial_control tc on tc.id=1
                  where m.user_id=u.id and m.closing_at is null and tc.closed_at is null and m.accepted_at is not null
                  and m.source in ('PILOT','SIGNUP')
                  and cast(m.terms_version as binary(100))=cast(:terms as binary(100))
                  and cast(m.privacy_version as binary(100))=cast(:privacy as binary(100)))
                """;
        if (campaign.getAudience() != MailCampaign.Audience.MEMBERS) {
            sql += """
                    and exists (select 1 from user_subscriptions sub where sub.user_id=u.id
                    and sub.status in ('ACTIVE','CANCELLED') and sub.started_at<=:today and sub.expires_at>=:today
                    """;
            if (campaign.getAudience() == MailCampaign.Audience.PLAN) sql += " and sub.subscription_id=:plan";
            sql += ") ";
        }
        if (campaign.getKind() == MailCampaign.Kind.MARKETING) sql += " and " + CONSENT;
        return sql;
    }

    long count(MailCampaign campaign, LocalDateTime now) {
        return jdbc.queryForObject("select count(*) " + eligible(campaign),
                parameters(now).addValue("plan", campaign.getPlanId()), Long.class);
    }

    void snapshot(MailCampaign campaign, LocalDateTime now) {
        jdbc.update("""
                insert into campaign_recipients (campaign_id,user_id,status,updated_at)
                select :campaign,u.id,'PENDING',:now
                """ + eligible(campaign), parameters(now).addValue("campaign", campaign.getId())
                .addValue("plan", campaign.getPlanId()));
    }

    boolean stillEligible(MailCampaign campaign, long userId, LocalDateTime now) {
        return jdbc.queryForObject("select count(*) " + eligible(campaign) + " and u.id=:user",
                parameters(now).addValue("plan", campaign.getPlanId()).addValue("user", userId), Long.class) == 1;
    }

    boolean permitsMarketing(long userId, LocalDateTime now) {
        return jdbc.queryForObject("select count(*) " + MEMBERS + " and u.id=:user and " + CONSENT,
                parameters(now).addValue("user", userId), Long.class) == 1;
    }

    List<Long> due(LocalDateTime now) {
        String cohort = CampaignService.blockedInTrial(MailCampaign.Kind.MARKETING) ? " and c.kind<>'MARKETING'" : "";
        if (B2TestRelease.packaged()) cohort += " and exists (select 1 from b2_trial_members m where m.user_id=r.user_id)";
        return jdbc.queryForList("""
                select r.id from campaign_recipients r join mail_campaigns c on c.id=r.campaign_id
                where r.status='PENDING' and c.state='PUBLISHED' and c.send_on<=:today
                """ + cohort + " order by r.id limit 32", parameters(now), Long.class);
    }

    List<Long> awaitingAudience(LocalDateTime now) {
        String allowed = CampaignService.blockedInTrial(MailCampaign.Kind.MARKETING) ? " and kind<>'MARKETING'" : "";
        return jdbc.queryForList("""
                select id from mail_campaigns where state='PUBLISHED' and audience_fixed_at is null
                and send_on<=:today
                """ + allowed + " order by id limit 32", parameters(now), Long.class);
    }
}
