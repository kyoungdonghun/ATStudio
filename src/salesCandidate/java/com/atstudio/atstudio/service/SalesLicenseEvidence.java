package com.atstudio.atstudio.service;

import com.atstudio.atstudio.common.exception.BUSINESS_ERROR;
import com.atstudio.atstudio.common.exception.BusinessException;
import com.atstudio.atstudio.dto.license.LicenseResponse.Period;
import com.atstudio.atstudio.entity.License;
import com.atstudio.atstudio.entity.User;
import com.atstudio.atstudio.entity.UserSubscription;
import com.atstudio.atstudio.entity.enums.AudioProcessingState;
import com.atstudio.atstudio.entity.enums.SubscriptionStatus;
import lombok.RequiredArgsConstructor;
import org.springframework.core.io.Resource;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Propagation;
import org.springframework.transaction.annotation.Transactional;

import java.io.IOException;
import java.io.OutputStream;
import java.security.DigestInputStream;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.time.LocalDate;
import java.time.LocalDateTime;
import java.util.HexFormat;
import java.util.List;
import java.util.Optional;

@Service
@org.springframework.context.annotation.Conditional(com.atstudio.atstudio.config.SalesDomain.class)
@RequiredArgsConstructor
@Transactional(propagation = Propagation.MANDATORY)
public class SalesLicenseEvidence implements LicenseEvidence {
    private final JdbcTemplate db;

    @Override
    public Grant grant(User user, UserSubscription subscription, LocalDate accessDate) {
        return eligible(user, subscription, accessDate, true)
                .orElseThrow(() -> new BusinessException(BUSINESS_ERROR.NO_ACTIVE_SUBSCRIPTION));
    }

    @Override
    public Optional<Grant> inspect(User user, UserSubscription subscription, LocalDate accessDate) {
        return eligible(user, subscription, accessDate, false);
    }

    private Optional<Grant> eligible(User user, UserSubscription subscription, LocalDate accessDate, boolean lock) {
        if (user.isDeleted() || !user.getId().equals(subscription.getUser().getId())
                || (subscription.getStatus() != SubscriptionStatus.ACTIVE
                && subscription.getStatus() != SubscriptionStatus.CANCELLED)
                || SalesRefundPolicy.onHold(db, subscription, lock)) {
            return Optional.empty();
        }
        var grants = db.query("""
                SELECT p.*, e.valid_from, e.valid_until, q.quote_id,
                    COALESCE(q.max_whitelist_channels,t.max_whitelist_channels) AS channels,
                    COALESCE(q.max_playlists,t.max_playlists) AS playlists
                FROM sales_payment_period p
                JOIN sales_entitlement e ON e.order_id=p.order_id AND e.user_subscription_id=p.user_subscription_id
                JOIN payment_orders o ON o.order_id=p.order_id AND o.user_id=p.user_id
                    AND o.subscription_id=p.subscription_id AND o.user_subscription_id=p.user_subscription_id
                    AND o.billing_cycle=p.billing_cycle AND o.purpose=p.purpose
                    AND o.amount=p.amount AND o.currency=p.currency
                LEFT JOIN sales_order_quote q ON q.order_id=p.order_id AND p.purpose='SUBSCRIBE'
                LEFT JOIN sales_order_consent c ON c.quote_id=q.quote_id
                LEFT JOIN sales_order_period b ON b.quote_id=q.quote_id
                LEFT JOIN sales_order_terms t ON t.order_id=p.order_id AND t.user_id=p.user_id
                    AND t.subscription_id=p.subscription_id AND t.user_subscription_id=p.user_subscription_id
                    AND t.purpose=p.purpose AND t.priced_on<=p.starts_on AND (t.purpose='UPGRADE' OR t.priced_on=p.starts_on)
                    AND t.amount=p.amount AND t.currency=p.currency AND t.billing_cycle=p.billing_cycle
                    AND t.plan_name=p.plan_name AND t.user_type=p.user_type AND t.rights_scope=p.rights_scope
                    AND t.rights_version=p.rights_version AND t.terms_version=p.terms_version
                    AND t.price_version=p.price_version AND t.monthly_list_price=p.monthly_list_price
                    AND t.download_per_day=p.download_per_day
                WHERE p.user_id=? AND p.user_subscription_id=? AND ? BETWEEN e.valid_from AND e.valid_until
                    AND e.revoked=FALSE AND e.replaced_by IS NULL AND o.status='DONE' AND p.currency='KRW'
                    AND p.starts_on<=e.valid_from AND e.valid_until<=p.ends_on AND e.cycle_start<=p.starts_on
                    AND e.cycle_start=? AND e.valid_until=?
                    AND p.subscription_id=? AND p.billing_cycle=? AND p.user_type=?
                    AND (p.amount>0 AND p.approved_at IS NOT NULL OR p.amount=0 AND p.purpose='UPGRADE')
                    AND ((p.purpose IN ('RENEWAL','UPGRADE') AND t.order_id IS NOT NULL) OR
                        (p.purpose='SUBSCRIBE' AND b.user_subscription_id=p.user_subscription_id
                        AND b.starts_on=p.starts_on AND b.ends_on=p.ends_on AND q.next_date=p.ends_on
                        AND q.user_id=p.user_id AND q.subscription_id=p.subscription_id AND q.amount=p.amount
                        AND q.currency=p.currency AND q.billing_cycle=p.billing_cycle AND q.plan_name=p.plan_name
                        AND q.user_type=p.user_type AND q.rights_scope=p.rights_scope
                        AND q.rights_version=p.rights_version AND q.terms_version=p.terms_version
                        AND q.price_version=p.price_version AND q.monthly_list_price=p.monthly_list_price
                        AND q.download_per_day=p.download_per_day AND c.confirmation_mask=31 AND c.renewal_accepted=TRUE
                        AND c.accepted_at>=q.quoted_at AND c.accepted_at<q.expires_at))
                """ + (lock ? " FOR UPDATE" : ""), (rs, row) -> {
            var terms = new Terms(rs.getString("plan_name"), rs.getString("user_type"),
                    rs.getString("rights_scope"), rs.getString("rights_version"), rs.getString("terms_version"),
                    rs.getObject("valid_from", LocalDate.class), rs.getObject("valid_until", LocalDate.class));
            return new Grant(user.getId(), rs.getString("quote_id"), rs.getString("order_id"),
                    rs.getInt("download_per_day"), rs.getInt("channels"), rs.getInt("playlists"), accessDate, terms);
        }, user.getId(), subscription.getId(), accessDate, subscription.getStartedAt(), subscription.getExpiresAt(),
                subscription.getSubscription().getId(), subscription.getBillingCycle().name(), user.getUserType().name());
        return grants.size() == 1 ? Optional.of(grants.get(0)) : Optional.empty();
    }

    @Override
    public void record(License license, Grant grant, Resource original, boolean repeat) {
        var track = license.getTrack();
        if (!license.getUser().getId().equals(grant.userId())
                || !track.isActive() || track.getAudioProcessingState() != AudioProcessingState.READY) throw unavailable();
        String digest = sha256(original);
        var codes = db.queryForList("""
                SELECT isrc FROM sales_recording
                WHERE track_id = ? AND audio_generation = ? AND audio_sha256 = ? FOR UPDATE
                """, String.class, track.getId(), track.getAudioGeneration(), digest);
        if (codes.size() != 1 || !codes.get(0).matches("[A-Z]{2}[A-Z0-9]{3}[0-9]{7}")) throw unavailable();
        String isrc = codes.get(0);
        LocalDateTime now = LocalDateTime.now(PilotAccess.SEOUL);
        if (!grant.accessDate().equals(now.toLocalDate())) throw unavailable();
        if (repeat) {
            // Never convert a trial/unknown UUID or a different recording into paid evidence.
            var previous = history(license);
            if (previous.isEmpty()) throw unavailable();
            boolean alreadyRecorded = false;
            for (var period : previous) {
                if (!period.audioSha256().equals(digest) || !period.isrc().equals(isrc)) throw unavailable();
                if (period.orderId().equals(grant.orderId())) {
                    if (!grant.terms().matches(period) || period.audioGeneration() != track.getAudioGeneration()) {
                        throw unavailable();
                    }
                    alreadyRecorded = true;
                } else if (!period.revoked() && !period.validUntil().isBefore(grant.terms().startsOn())
                        && (period.supersededAtKst() == null
                        || period.supersededAtKst().toLocalDate().isAfter(grant.terms().startsOn()))
                        && !period.startsOn().isAfter(grant.terms().endsOn())) {
                    // Corrections need an explicit reconciliation, never a second overlapping grant.
                    throw unavailable();
                }
            }
            if (alreadyRecorded) {
                // A correction may shorten valid_until. The original end and initial quote must
                // still match the paid order when refreshing the delivery timestamp.
                int updated = db.update("""
                        UPDATE sales_license_period SET last_delivery_at=GREATEST(last_delivery_at,?)
                        WHERE license_id=? AND order_id=? AND user_id=?
                            AND (quote_id=? OR (quote_id IS NULL AND ? IS NULL))
                            AND ends_on=(SELECT ends_on FROM sales_payment_period WHERE order_id=? AND user_id=?)
                        """, now, license.getId(), grant.orderId(), grant.userId(), grant.quoteId(),
                        grant.quoteId(), grant.orderId(), grant.userId());
                if (updated != 1) throw unavailable();
                return;
            }
        }
        int count = db.update("""
                INSERT INTO sales_license_period
                    (license_id, license_code, user_id, track_id, quote_id, order_id, plan_name, user_type,
                     rights_scope, rights_version, terms_version, starts_on, ends_on, title, isrc,
                     audio_generation, audio_sha256, recorded_at, last_delivery_at)
                SELECT ?, ?, p.user_id, ?, ?, p.order_id, p.plan_name, p.user_type,
                       p.rights_scope, p.rights_version, p.terms_version, e.valid_from, p.ends_on, ?, ?, ?, ?, ?, ?
                FROM sales_payment_period p JOIN sales_entitlement e ON e.order_id=p.order_id
                WHERE p.order_id=? AND p.user_id=? AND ? BETWEEN e.valid_from AND e.valid_until
                  AND e.revoked=FALSE AND e.replaced_by IS NULL
                """, license.getId(), license.getLicenseCode(), track.getId(), grant.quoteId(), track.getTitle(), isrc,
                track.getAudioGeneration(), digest, now, now, grant.orderId(), grant.userId(), grant.accessDate());
        if (count != 1) throw unavailable();
    }

    @Override
    public List<Period> history(License license) {
        return db.query("""
                SELECT l.*, e.valid_until, e.revoked, n.approved_at AS next_approval, n.confirmed_kst AS next_confirmation,
                    CASE WHEN n.purpose='RENEWAL' AND n.starts_on=l.ends_on AND n.user_id=l.user_id
                        AND n.user_subscription_id=e.user_subscription_id AND n.approved_at IS NOT NULL
                        AND e.revoked=FALSE AND NOT EXISTS (
                            SELECT 1 FROM sales_entitlement_decision d WHERE d.order_id=e.order_id)
                        THEN 1 ELSE 0 END AS replaced_at_renewal
                FROM sales_license_period l JOIN sales_entitlement e ON l.order_id=e.order_id
                LEFT JOIN sales_payment_period n ON n.order_id=e.replaced_by
                WHERE l.license_id = ? AND l.license_code = ? AND l.user_id = ? AND l.track_id = ?
                ORDER BY l.starts_on DESC, l.recorded_at DESC, l.order_id
                """, (rs, row) -> {
            var superseded = rs.getString("next_approval") == null
                    ? rs.getObject("next_confirmation", LocalDateTime.class)
                    : java.time.OffsetDateTime.parse(rs.getString("next_approval"))
                            .atZoneSameInstant(PilotAccess.SEOUL).toLocalDateTime();
            var end = rs.getObject("ends_on", LocalDate.class);
            var validUntil = rs.getObject("valid_until", LocalDate.class);
            // The access projection keeps whole days disjoint. The prior license was still valid
            // on the renewal day until the actual approval instant unless separately corrected.
            if (rs.getBoolean("replaced_at_renewal") && end.equals(superseded.toLocalDate())
                    && validUntil.equals(end.minusDays(1))) {
                validUntil = end;
            }
            return new Period(rs.getString("order_id"), rs.getString("plan_name"),
                rs.getString("user_type"), rs.getString("rights_scope"), rs.getString("rights_version"),
                rs.getString("terms_version"), rs.getObject("starts_on", LocalDate.class),
                end, rs.getString("title"), rs.getString("isrc"),
                rs.getLong("audio_generation"), rs.getString("audio_sha256"),
                rs.getObject("recorded_at", LocalDateTime.class), validUntil, rs.getBoolean("revoked"), superseded);
        }, license.getId(), license.getLicenseCode(), license.getUser().getId(), license.getTrack().getId());
    }

    static String sha256(Resource original) {
        try (var stream = new DigestInputStream(original.getInputStream(), MessageDigest.getInstance("SHA-256"))) {
            if (stream.transferTo(OutputStream.nullOutputStream()) == 0) throw unavailable();
            return HexFormat.of().formatHex(stream.getMessageDigest().digest());
        } catch (IOException | NoSuchAlgorithmException ex) {
            throw unavailable();
        }
    }

    private static BusinessException unavailable() {
        return new BusinessException(BUSINESS_ERROR.RESOURCE_NOT_FOUND);
    }
}
