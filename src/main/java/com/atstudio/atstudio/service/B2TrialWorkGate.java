package com.atstudio.atstudio.service;

import com.atstudio.atstudio.config.B2TestRelease;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.context.annotation.Lazy;
import org.springframework.core.env.Environment;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.stereotype.Component;

import java.nio.file.Path;
import java.util.Set;
import java.util.UUID;
import java.util.concurrent.locks.ReentrantReadWriteLock;
import java.util.function.Supplier;

/** Serializes a provider handoff with closure on the single B2 node. Take before business locks. */
@Component
@Lazy(false)
public final class B2TrialWorkGate {
    // Reviewed B2 archive inventory. An added sales table or a same-count substitution
    // must be reconciled offline before a close or replay can change the ledger.
    private static final Set<String> ARCHIVE_TABLES = Set.of("""
            users subscriptions tags social_accounts user_consents user_subscriptions
            company_certifications company_certification_documents company_certification_audit_logs
            tracks playlists whitelist_channels whitelist_export_batches whitelist_export_items
            questions notices track_tags playlist_tracks track_downloads likes licenses
            billing_agreements payment_orders subscription_payments payment_settlement_import_attempts
            payment_settlements payment_refunds payment_entitlement_corrections payment_reconciliation_incidents
            payment_receipts payment_operation_audit_logs answers question_attachments notice_attachments
            albums album_tracks album_likes email_verification_tokens password_reset_tokens site_settings
            admin_operation_audit_logs admin_subscription_corrections storage_mutations billing_mail_notices
            subscription_price_changes subscription_price_decisions mail_campaigns campaign_recipients
            marketing_choices b2_trial_control b2_trial_members b2_trial_file_cleanup
            """.strip().split("\\s+"));

    private final ReentrantReadWriteLock lock = new ReentrantReadWriteLock(true);
    private final JdbcTemplate jdbc;
    private final boolean enabled;
    private volatile boolean blocked;
    private B2TrialExclusions exclusions;

    @Autowired
    public B2TrialWorkGate(JdbcTemplate jdbc) {
        this(jdbc, B2TestRelease.packaged());
    }

    B2TrialWorkGate(JdbcTemplate jdbc, boolean enabled) {
        this.jdbc = jdbc;
        this.enabled = enabled;
    }

    @Autowired
    void configure(Environment env) {
        if (enabled) {
            String path = env.getRequiredProperty("app.b2.trial-ledger");
            attach(new B2TrialExclusions(Path.of(path),
                    Path.of(env.getProperty("app.storage.public-path", env.getProperty("app.storage.base-path", "uploads"))),
                    Path.of(env.getProperty("app.storage.private-path", "private-uploads"))));
            verifyStartup();
        }
    }

    void attach(B2TrialExclusions authority) {
        if (!enabled || exclusions != null) throw B2TrialExclusions.unavailable();
        exclusions = authority;
        blocked = true;
    }

    void verifyStartup() {
        blocked = true;
        requireTrialData(false);
        var snapshot = exclusions.read();
        if (snapshot.closed() || !snapshot.head().equals(jdbc.queryForObject(
                "SELECT erasure_head FROM b2_trial_control WHERE id=1 AND closed_at IS NULL", String.class))) {
            throw B2TrialExclusions.unavailable();
        }
        long after = 0;
        while (true) {
            var rows = jdbc.query("""
                    SELECT user_id, trial_key, closing_at FROM b2_trial_members
                    WHERE user_id > ? ORDER BY user_id LIMIT 256
                    """, (rs, i) -> {
                if (rs.getTimestamp("closing_at") != null || snapshot.excludes(UUID.fromString(rs.getString("trial_key")))) {
                    throw B2TrialExclusions.unavailable();
                }
                return rs.getLong("user_id");
            }, after);
            if (rows.size() < 256) break;
            after = rows.get(rows.size() - 1);
        }
        if (Boolean.TRUE.equals(jdbc.queryForObject("SELECT EXISTS(SELECT 1 FROM b2_trial_file_cleanup)", Boolean.class))) {
            throw B2TrialExclusions.unavailable();
        }
        blocked = false;
    }

    void requireTrialData(boolean offline) {
        var tables = jdbc.queryForList("""
                SELECT LOWER(table_name) FROM information_schema.tables
                WHERE table_schema=SCHEMA() AND (table_type='BASE TABLE' OR LOWER(LEFT(table_name,6))='sales_')
                """, String.class);
        // Nonpositive IDs would be invisible to the paginated startup, close and replay scans.
        if (tables.stream().anyMatch(name -> name.startsWith("sales_"))
                || !tables.contains("b2_trial_members")
                || (offline && (tables.size() != ARCHIVE_TABLES.size() || !tables.containsAll(ARCHIVE_TABLES)))
                || !Boolean.FALSE.equals(jdbc.queryForObject("""
                        SELECT EXISTS(SELECT 1 FROM b2_trial_members m LEFT JOIN users u ON u.id=m.user_id
                        WHERE m.user_id<=0 OR u.id IS NULL OR u.role<>'USER' OR m.source NOT IN ('PILOT','SIGNUP'))
                        """, Boolean.class))) {
            blocked = true;
            throw B2TrialExclusions.unavailable();
        }
    }

    public void requireFresh(UUID key) {
        if (!enabled) return;
        if (blocked || key == null || key.version() != 4 || key.variant() != 2) throw B2TrialExclusions.unavailable();
        var snapshot = authority().read();
        if (snapshot.excludes(key) || !snapshot.head().equals(jdbc.queryForObject(
                "SELECT erasure_head FROM b2_trial_control WHERE id=1 AND closed_at IS NULL", String.class))) {
            throw B2TrialExclusions.unavailable();
        }
    }

    public void run(Runnable job) {
        runIfOpen(() -> { job.run(); return null; }, null);
    }

    public <T> T runIfOpen(Supplier<T> job, T denied) {
        if (!enabled) return job.get();
        lock.readLock().lock();
        try {
            if (blocked || !Boolean.TRUE.equals(jdbc.queryForObject(
                    "SELECT EXISTS(SELECT 1 FROM b2_trial_control WHERE id=1 AND closed_at IS NULL)", Boolean.class))) {
                return denied;
            }
            return job.get();
        } finally {
            lock.readLock().unlock();
        }
    }

    /** Eligibility only. The caller separately checks current consent and its own business conditions. */
    public boolean allowed(Long userId) {
        if (!enabled) return true;
        return !blocked && userId != null && Boolean.TRUE.equals(jdbc.queryForObject("""
                SELECT EXISTS(SELECT 1 FROM b2_trial_members m
                  JOIN users u ON u.id=m.user_id JOIN b2_trial_control c ON c.id=1
                  WHERE m.user_id=? AND m.closing_at IS NULL AND c.closed_at IS NULL
                    AND u.is_deleted=FALSE AND u.role='USER')
                """, Boolean.class, userId));
    }

    B2TrialExclusions authority() {
        if (!enabled || exclusions == null) throw B2TrialExclusions.unavailable();
        return exclusions;
    }

    void pause() {
        blocked = true;
    }

    void requireReadyForClosure() {
        if (!enabled || blocked || !lock.isWriteLockedByCurrentThread()) throw B2TrialExclusions.unavailable();
    }

    <T> T exclusive(Supplier<T> work) {
        authority();
        if (lock.getReadHoldCount() > 0) throw new IllegalStateException("Cannot close during delivery");
        lock.writeLock().lock();
        try {
            return work.get();
        } finally {
            lock.writeLock().unlock();
        }
    }
}
