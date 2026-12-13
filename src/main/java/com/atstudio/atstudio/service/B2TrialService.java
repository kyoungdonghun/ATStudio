package com.atstudio.atstudio.service;

import com.atstudio.atstudio.common.exception.BUSINESS_ERROR;
import com.atstudio.atstudio.common.exception.BusinessException;
import com.atstudio.atstudio.config.B2TestRelease;
import com.atstudio.atstudio.config.ConsentPolicyProperties;
import com.atstudio.atstudio.dto.user.TrialConsentRequest;
import com.atstudio.atstudio.entity.User;
import com.atstudio.atstudio.entity.UserConsent;
import com.atstudio.atstudio.entity.enums.SubscriptionStatus;
import com.atstudio.atstudio.entity.enums.UserConsentType;
import com.atstudio.atstudio.entity.enums.UserRole;
import com.atstudio.atstudio.repository.UserConsentRepository;
import com.atstudio.atstudio.service.campaign.MarketingPreferenceService;
import lombok.RequiredArgsConstructor;
import org.springframework.beans.factory.ObjectProvider;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.jdbc.core.namedparam.NamedParameterJdbcTemplate;
import org.springframework.stereotype.Service;

import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.time.LocalDate;
import java.time.LocalDateTime;
import java.util.HexFormat;
import java.util.List;
import java.util.Map;
import java.util.Optional;
import java.util.Set;
import java.util.UUID;

/** Marker-only trial. No inference from email, ID ranges or ordinary subscription status. */
@Service
@RequiredArgsConstructor
public class B2TrialService {
    private final JdbcTemplate jdbc;
    private final ConsentPolicyProperties policies;
    private final UserConsentRepository consents;
    private final ObjectProvider<MarketingPreferenceService> marketing;
    private final B2TrialWorkGate gate;

    public enum Access { CURRENT, PENDING, CLOSED, EXCLUDED }

    LocalDate today() {
        return LocalDate.now(PilotAccess.SEOUL);
    }

    private record Member(boolean closing, boolean verified, String role, boolean accepted,
                          String terms, String privacy, String source, LocalDate originalEnd, String key) {}

    private static final String MEMBERSHIP = """
            select m.closing_at,c.closed_at,u.is_verified,u.role,m.accepted_at,
                   m.terms_version,m.privacy_version,m.source,m.pilot_expires_at,m.trial_key
            from b2_trial_members m join users u on u.id=m.user_id
            join b2_trial_control c on c.id=1
            where m.user_id=? and u.is_deleted=false
            """;

    private Member member(Long id) {
        Member member = jdbc.query(MEMBERSHIP, rs -> rs.next() ? new Member(
                rs.getObject(1) != null || rs.getObject(2) != null,
                rs.getBoolean(3), rs.getString(4), rs.getObject(5) != null,
                rs.getString(6), rs.getString(7), rs.getString(8),
                rs.getObject(9, LocalDate.class), rs.getString(10)) : null, id);
        if (member != null && !member.closing && !gate.allowed(id))
            return new Member(true, member.verified, member.role, false, null, null, member.source, member.originalEnd, member.key);
        return member;
    }

    private Access access(Member member) {
        if (member == null || !member.verified || !"USER".equals(member.role)
                || !("SIGNUP".equals(member.source) || "PILOT".equals(member.source))) return Access.EXCLUDED;
        if (member.closing) return Access.CLOSED;
        var documents = policies.getSignupPolicies();
        if (documents == null) return Access.CLOSED;
        return member.accepted && documents.terms().version().equals(member.terms)
                && documents.privacy().version().equals(member.privacy) ? Access.CURRENT : Access.PENDING;
    }

    public Access session(Long id, UserRole role) {
        if (!B2TestRelease.packaged()) return Access.CURRENT;
        if (role == UserRole.ADMIN) return enrolled(id) ? Access.EXCLUDED : Access.CURRENT;
        return access(member(id));
    }

    /** Numeric IDs may be reused on a restored database. Bind both tokens to one trial identity. */
    public record TokenIdentity(Access access, String binding, boolean acceptsLegacy) {
        public boolean matches(String presented) {
            return presented == null ? acceptsLegacy : presented.equals(binding);
        }
    }

    public TokenIdentity identity(Long id, UserRole role) {
        if (!B2TestRelease.packaged()) throw new IllegalStateException("B2 trial is disabled");
        if (role == UserRole.ADMIN && !enrolled(id))
            return new TokenIdentity(Access.CURRENT, "b2-admin-v1", true);
        Member member = member(id);
        Access state = access(member);
        if (role != UserRole.USER || state == Access.EXCLUDED || state == Access.CLOSED)
            return new TokenIdentity(state == Access.CLOSED ? Access.CLOSED : Access.EXCLUDED, null, false);
        try {
            var digest = MessageDigest.getInstance("SHA-256");
            String material = "atstudio/b2/trial-session/v1/" + id + "/" + member.source + "/" + member.key;
            return new TokenIdentity(state, HexFormat.of().formatHex(digest.digest(material.getBytes(StandardCharsets.UTF_8))),
                    "PILOT".equals(member.source));
        } catch (NoSuchAlgorithmException unavailable) {
            throw new IllegalStateException(unavailable);
        }
    }

    public boolean current(Long userId) {
        return B2TestRelease.packaged() && access(member(userId)) == Access.CURRENT;
    }

    public boolean enrolled(Long userId) {
        return B2TestRelease.packaged() && jdbc.queryForObject(
                "select count(*) from b2_trial_members where user_id=?", Long.class, userId) == 1;
    }

    public void requireSession(User user) {
        var access = session(user.getId(), user.getRole());
        if (access == Access.CLOSED || access == Access.EXCLUDED)
            throw new BusinessException(access == Access.CLOSED ? BUSINESS_ERROR.TRIAL_CLOSED : BUSINESS_ERROR.RESOURCE_NOT_ACCESS);
    }

    private static void requireCurrent(Access state) {
        if (state != Access.CURRENT) throw new BusinessException(switch (state) {
            case PENDING -> BUSINESS_ERROR.TRIAL_CONSENT_REQUIRED;
            case CLOSED -> BUSINESS_ERROR.TRIAL_CLOSED;
            default -> BUSINESS_ERROR.RESOURCE_NOT_ACCESS;
        });
    }

    /** Resets/verification may reach enrolled users before confirmation. No other identities. */
    public boolean accountAction(User user) {
        if (!B2TestRelease.packaged()) return true;
        if (user.getRole() == UserRole.ADMIN) return !user.isDeleted() && !enrolled(user.getId());
        Member m = member(user.getId());
        return m != null && !m.closing && "USER".equals(m.role);
    }

    // The caller holds this lock until registration, evidence and contact handoff are complete.
    void lockOpen() {
        if (!B2TestRelease.packaged() || policies.getSignupPolicies() == null
                || jdbc.queryForList("select id from b2_trial_control where id=1 and closed_at is null for update",
                Long.class).isEmpty()) throw new BusinessException(BUSINESS_ERROR.TRIAL_CLOSED);
    }

    UUID newKey() {
        UUID key = UUID.randomUUID();
        gate.requireFresh(key);
        return key;
    }

    void register(User user) {
        var bound = policies.getSignupPolicies();
        jdbc.update("""
                insert into b2_trial_members(user_id,trial_key,source,accepted_at,terms_version,privacy_version)
                values(?,?,'SIGNUP',?,?,?)
                """, user.getId(), newKey().toString(), LocalDateTime.now(PilotAccess.SEOUL),
                bound.terms().version(), bound.privacy().version());
    }

    // User row lock serializes simultaneous submissions. Replays do not re-enable marketing.
    void accept(User user, TrialConsentRequest request) {
        Access state = access(member(user.getId()));
        if (state != Access.PENDING && state != Access.CURRENT) requireCurrent(state);
        if (!request.valid()) throw new BusinessException(BUSINESS_ERROR.INVALID_ARGUMENT);
        var bound = policies.getSignupPolicies();
        boolean optedIn = Boolean.TRUE.equals(request.marketingAgreed());
        if (!bound.terms().version().equals(request.termsVersion())
                || !bound.privacy().version().equals(request.privacyVersion())
                || optedIn && !bound.marketing().version().equals(request.marketingVersion()))
            throw new BusinessException(BUSINESS_ERROR.CONSENT_VERSION_CHANGED);
        if (state == Access.CURRENT) return;
        if (jdbc.update("""
                update b2_trial_members set accepted_at=?, terms_version=?, privacy_version=?
                where user_id=? and closing_at is null
                """, LocalDateTime.now(PilotAccess.SEOUL), request.termsVersion(), request.privacyVersion(), user.getId()) != 1)
            throw new BusinessException(BUSINESS_ERROR.TRIAL_CLOSED);
        recordOnce(user, UserConsentType.TERMS_OF_SERVICE, request.termsVersion());
        recordOnce(user, UserConsentType.PRIVACY_COLLECTION_AND_USE, request.privacyVersion());
        marketing.getObject().change(user.getId(), optedIn, request.marketingVersion());
    }

    private void recordOnce(User user, UserConsentType type, String version) {
        if (jdbc.queryForObject("""
                select count(*) from user_consents where user_id=? and consent_type=? and policy_version=?
                """, Long.class, user.getId(), type.name(), version) == 0)
            consents.save(UserConsent.agree(user, type, version));
    }

    /** Preserve the nonrenewing grant until its own KST end day. Never restore or extend it. */
    public void requireBilling(Long id) {
        if (!B2TestRelease.packaged()) return;
        Member m = member(id);
        requireCurrent(access(m));
        if ("PILOT".equals(m.source) && !today().isAfter(m.originalEnd))
            throw new BusinessException(BUSINESS_ERROR.TRIAL_GRANT_PROTECTED);
    }

    private static final String PILOT_GRANTS = """
            from b2_trial_members m
            join user_subscriptions s on s.id=m.pilot_grant_id and s.user_id=m.user_id
            where m.source='PILOT'
            """;

    /** Match only the original owner's grant. Use its recorded end even if a correction changed the row. */
    Set<Long> protectedPilotGrantIds(List<Long> grantIds) {
        if (!B2TestRelease.packaged() || grantIds.isEmpty()) return Set.of();
        return Set.copyOf(new NamedParameterJdbcTemplate(jdbc).queryForList(
                "select m.pilot_grant_id " + PILOT_GRANTS + " and m.pilot_expires_at>=:today and m.pilot_grant_id in (:ids)",
                Map.of("today", today(), "ids", grantIds), Long.class));
    }

    /** An expired grant may be marked EXPIRED. Both ACTIVE and CANCELLED can confer access. */
    Optional<BUSINESS_ERROR> correctionRestriction(Long grantId, SubscriptionStatus targetStatus) {
        if (!B2TestRelease.packaged()) return Optional.empty();
        record PilotGrant(long owner, LocalDate end) {}
        PilotGrant grant = jdbc.query("select m.user_id, m.pilot_expires_at " + PILOT_GRANTS + " and m.pilot_grant_id=?",
                rs -> rs.next() ? new PilotGrant(rs.getLong(1), rs.getObject(2, LocalDate.class)) : null, grantId);
        if (grant == null) return Optional.empty();
        LocalDate today = today();
        if (!today.isAfter(grant.end())) return Optional.of(BUSINESS_ERROR.TRIAL_GRANT_PROTECTED);
        if (targetStatus != SubscriptionStatus.EXPIRED && !hasLaterSubscription(grant.owner(), grant.end(), today))
            return Optional.of(BUSINESS_ERROR.TRIAL_SUBSCRIPTION_REQUIRED);
        return Optional.empty();
    }

    /** Check provenance before counting or issuing either download, including a UUID replay. */
    void requireDownload(Long id, LocalDate today) {
        requireDownloadAndCheckPilotProtection(id, today);
    }

    /** Reject invalid provenance. A true result identifies a protected original grant. */
    boolean requireDownloadAndCheckPilotProtection(Long id, LocalDate today) {
        if (!B2TestRelease.packaged()) return false;
        Member m = member(id);
        requireCurrent(access(m));
        if (!"PILOT".equals(m.source)) return false;
        if (!today.isAfter(m.originalEnd)) {
            if (jdbc.queryForObject("""
                    select count(*) from b2_trial_members m
                    join user_subscriptions s on s.id=m.pilot_grant_id and s.user_id=m.user_id
                    join subscriptions p on p.id=s.subscription_id
                    where m.user_id=? and p.id=m.pilot_plan_id and p.download_per_day=m.pilot_quota
                    and p.is_active=true and s.status='CANCELLED' and s.started_at=m.pilot_started_at
                    and s.expires_at=m.pilot_expires_at and s.pending_subscription_id is null
                    and s.pending_billing_cycle is null and s.started_at<=? and s.billing_cycle='MONTHLY'
                    and not exists(select 1 from payment_orders o where o.user_id=m.user_id)
                    and not exists(select 1 from subscription_payments x where x.user_id=m.user_id)
                    and not exists(select 1 from billing_agreements a where a.user_id=m.user_id)
                    """, Long.class, id, today) != 1) throw new BusinessException(BUSINESS_ERROR.NO_ACTIVE_SUBSCRIPTION);
            return true;
        }
        if (!hasLaterSubscription(id, m.originalEnd, today))
            throw new BusinessException(BUSINESS_ERROR.NO_ACTIVE_SUBSCRIPTION);
        return false;
    }

    // The standard subscription engine reuses its single per-user row. A later
    // subscription must have its own completed initial order and payment.
    private boolean hasLaterSubscription(Long owner, LocalDate originalEnd, LocalDate today) {
        return jdbc.queryForObject("""
                select count(*) from user_subscriptions s
                where s.user_id=? and s.started_at>? and s.started_at<=?
                and exists(select 1 from subscription_payments p
                join payment_orders o on o.id=p.payment_order_id and o.user_id=p.user_id
                where p.user_subscription_id=s.id and p.user_id=s.user_id
                and p.payment_status='DONE' and o.status='DONE' and o.purpose='SUBSCRIBE')
                """, Long.class, owner, originalEnd, today) == 1;
    }
}
