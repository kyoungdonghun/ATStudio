package com.atstudio.atstudio.service;

import com.atstudio.atstudio.common.exception.BUSINESS_ERROR;
import com.atstudio.atstudio.common.exception.BusinessException;
import org.springframework.jdbc.core.JdbcTemplate;

import java.util.UUID;

/** Closed B2 ownership graph, using the existing foreign keys as a final integrity check. */
final class B2TrialRecords {
    private final JdbcTemplate db;
    private final B2TrialFiles files;

    B2TrialRecords(JdbcTemplate db, B2TrialFiles files) {
        this.db = db;
        this.files = files;
    }

    void verifyOwnership(long id) {
        if (!exists("""
                SELECT 1 FROM b2_trial_members m JOIN users u ON u.id=m.user_id
                WHERE m.user_id=? AND m.source IN ('PILOT','SIGNUP') AND u.role='USER'
                """, id)
                || exists("SELECT 1 FROM tracks WHERE user_id=?", id)
                || exists("SELECT 1 FROM albums WHERE created_by=?", id)
                || exists("SELECT 1 FROM notices WHERE user_id=?", id)
                || exists("SELECT 1 FROM mail_campaigns WHERE created_by=? OR published_by=?", id, id)) {
            throw new BusinessException(BUSINESS_ERROR.RESOURCE_NOT_ACCESS);
        }
    }

    void disable(long id) {
        db.update("""
                UPDATE b2_trial_members SET closing_at=COALESCE(closing_at,
                    (SELECT closed_at FROM b2_trial_control WHERE id=1),CURRENT_TIMESTAMP(6))
                WHERE user_id=?
                """, id);
        db.update("UPDATE users SET is_deleted=TRUE, refresh_token=NULL WHERE id=? AND role='USER'", id);
        db.update("UPDATE user_subscriptions SET status='CANCELLED' WHERE user_id=? AND status='ACTIVE'", id);
        db.update("""
                UPDATE billing_agreements SET status='CANCELLED',cancelled_at=CURRENT_TIMESTAMP,
                  next_billing_at=NULL,renewal_retry_at=NULL
                WHERE user_id=? AND status IN ('READY','ACTIVE','SUSPENDED')
                """, id);
        db.update("DELETE FROM email_verification_tokens WHERE user_id=?", id);
        db.update("DELETE FROM password_reset_tokens WHERE user_id=?", id);
        db.update("DELETE FROM campaign_recipients WHERE user_id=?", id);
        db.update("DELETE FROM billing_mail_notices WHERE user_id=?", id);
        db.update("""
                DELETE FROM billing_mail_notices WHERE user_id IS NULL AND kind='OPERATOR_INQUIRY'
                AND event_key IN (SELECT CONCAT('question:',id) FROM questions WHERE user_id=?)
                """, id);
        db.update("""
                DELETE FROM billing_mail_notices WHERE user_id IS NULL AND kind='OPERATOR_RECONCILIATION'
                AND EXISTS (SELECT 1 FROM payment_reconciliation_incidents i WHERE i.user_id=?
                  AND billing_mail_notices.event_key LIKE CONCAT('incident:',i.id,':%'))
                """, id);
    }

    record Removal(boolean complete, java.util.Set<B2TrialFiles.Entry> files) {}

    Removal erase(long id) {
        // Defense in depth for concurrent calls and offline replay. Never infer a cohort from role or email.
        if (!exists("SELECT 1 FROM users WHERE id=? AND role='USER' AND is_deleted=TRUE FOR UPDATE", id)
                || !exists("SELECT 1 FROM b2_trial_members WHERE user_id=? AND closing_at IS NOT NULL FOR UPDATE", id)) {
            throw new BusinessException(BUSINESS_ERROR.RESOURCE_NOT_ACCESS);
        }
        verifyOwnership(id);
        var keys = files.collect(id);
        deleteExports(id);
        db.update("DELETE FROM whitelist_channels WHERE user_id=?", id);
        db.update("DELETE FROM question_attachments WHERE question_id IN (SELECT id FROM questions WHERE user_id=?)", id);
        db.update("DELETE FROM answers WHERE question_id IN (SELECT id FROM questions WHERE user_id=?) OR user_id=?", id, id);
        db.update("DELETE FROM questions WHERE user_id=?", id);
        db.update("""
                DELETE FROM company_certification_audit_logs WHERE certification_id IN
                (SELECT id FROM company_certifications WHERE user_id=?)
                """, id);
        db.update("""
                DELETE FROM company_certification_documents WHERE certification_id IN
                (SELECT id FROM company_certifications WHERE user_id=?)
                """, id);
        db.update("DELETE FROM company_certifications WHERE user_id=?", id);
        // Company keys include the account directory. Never touch live recovery work or catalog mutations.
        String ownKeys = "company-docs/" + id + "/%";
        if (exists("""
                SELECT 1 FROM storage_mutations WHERE storage_root='PRIVATE' AND domain='COMPANY_CERTIFICATION'
                AND (new_key LIKE ? OR old_key LIKE ?) AND (state<>'DONE'
                  OR (new_key IS NOT NULL AND new_key NOT LIKE ?) OR (old_key IS NOT NULL AND old_key NOT LIKE ?))
                """, ownKeys, ownKeys, ownKeys, ownKeys)) {
            throw new IllegalStateException("Pending company document mutation requires reconciliation");
        }
        db.update("""
                DELETE FROM storage_mutations WHERE storage_root='PRIVATE' AND domain='COMPANY_CERTIFICATION'
                  AND state='DONE' AND (new_key LIKE ? OR old_key LIKE ?)
                """, ownKeys, ownKeys);
        db.update("DELETE FROM playlist_tracks WHERE playlist_id IN (SELECT id FROM playlists WHERE user_id=?)", id);
        db.update("DELETE FROM playlists WHERE user_id=?", id);
        db.update("DELETE FROM album_likes WHERE user_id=?", id);
        db.update("DELETE FROM likes WHERE user_id=?", id);
        db.update("DELETE FROM track_downloads WHERE user_id=?", id);
        db.update("DELETE FROM licenses WHERE user_id=?", id);
        db.update("DELETE FROM social_accounts WHERE user_id=?", id);
        db.update("DELETE FROM user_consents WHERE user_id=?", id);
        db.update("DELETE FROM marketing_choices WHERE user_id=?", id);
        db.update("DELETE FROM subscription_price_decisions WHERE owner_id=?", id);
        db.update("""
                DELETE FROM admin_operation_audit_logs
                WHERE (target_type='USER' AND target_id=?)
                   OR (target_type='USER_SUBSCRIPTION' AND target_id IN (SELECT id FROM user_subscriptions WHERE user_id=?))
                   OR (target_type='ADMIN_SUBSCRIPTION_CORRECTION' AND target_id IN
                         (SELECT id FROM admin_subscription_corrections WHERE user_id=?))
                """, id, id, id);
        files.enqueue(keys);
        if (unsettled(id)) {
            // Never retry a provider command. Leave the unresolved payment graph inaccessible for reconciliation.
            String alias = UUID.randomUUID().toString().replace("-", "");
            db.update("""
                    UPDATE users SET email=?, nickname=?, password=NULL, phone_company=NULL,
                    phone_personal=NULL, company_name=NULL, job=NULL, is_verified=FALSE
                    WHERE id=? AND is_deleted=TRUE
                    """, alias + "@example.invalid", alias.substring(0, 20), id);
            db.update("UPDATE b2_trial_members SET accepted_at=NULL,terms_version=NULL,privacy_version=NULL WHERE user_id=?", id);
            return new Removal(false, keys);
        }
        deleteSettled(id);
        db.update("DELETE FROM b2_trial_members WHERE user_id=? AND closing_at IS NOT NULL", id);
        if (db.update("DELETE FROM users WHERE id=? AND is_deleted=TRUE AND role='USER'", id) != 1) {
            throw new IllegalStateException("Trial erasure lost owner lock");
        }
        return new Removal(true, keys);
    }

    Long cleanupCandidate(long id) {
        if (paymentUncertain(id)) return null;
        var rows = db.queryForList("""
                SELECT a.id FROM billing_agreements a JOIN b2_trial_members m ON m.user_id=a.user_id
                 JOIN users u ON u.id=m.user_id
                WHERE m.user_id=? AND u.role='USER' AND u.is_deleted=TRUE AND m.closing_at IS NOT NULL
                AND a.status='CANCELLED' AND a.billing_key_ciphertext IS NOT NULL
                AND a.billing_key_cleanup_status IN ('NONE','REQUIRED') AND a.billing_key_cleanup_started_at IS NULL FOR UPDATE
                """, Long.class, id);
        return rows.isEmpty() ? null : rows.get(0);
    }

    private boolean unsettled(long id) {
        return paymentUncertain(id) || exists("""
                SELECT 1 FROM billing_agreements WHERE user_id=? AND
                (status IN ('ACTIVE','SUSPENDED') OR billing_key_ciphertext IS NOT NULL
                 OR billing_key_fingerprint IS NOT NULL OR billing_key_cleanup_started_at IS NOT NULL
                 OR billing_key_cleanup_status<>'NONE')
                """, id);
    }

    private boolean paymentUncertain(long id) {
        return exists("""
                SELECT 1 FROM payment_orders o WHERE o.user_id=?
                  AND (o.status IN ('PROCESSING','PROVIDER_SUCCEEDED','PENDING_PROVIDER_CONFIRMATION')
                   OR o.processing_started_at IS NOT NULL
                   OR (o.status<>'DONE' AND (o.confirmed_at IS NOT NULL OR o.pg_transaction_id IS NOT NULL))
                   OR (o.status='READY' AND (o.provider_attempt<>0 OR o.provider_idempotency_key IS NOT NULL))
                   OR (o.status='DONE' AND NOT (o.purpose='BILLING_AGREEMENT' AND o.amount=0)
                       AND NOT EXISTS(SELECT 1 FROM subscription_payments p
                            WHERE p.payment_order_id=o.id AND p.user_id=o.user_id AND p.provider=o.provider
                            AND p.subscription_id=o.subscription_id AND p.amount=o.amount AND p.billing_cycle=o.billing_cycle
                            AND (o.user_subscription_id IS NULL OR p.user_subscription_id=o.user_subscription_id)
                            AND (o.billing_agreement_id IS NULL OR p.billing_agreement_id=o.billing_agreement_id)
                            AND (o.pg_transaction_id IS NULL OR p.pg_transaction_id=o.pg_transaction_id)
                            AND p.payment_status IN ('DONE','REFUND')))
                   OR (o.status='IN_PROGRESS' AND NOT (
                     o.provider='TOSS' AND o.purpose IN ('SUBSCRIBE','BILLING_AGREEMENT')
                     AND o.provider_attempt=0 AND o.processing_started_at IS NULL
                     AND o.provider_idempotency_key IS NULL AND o.pg_transaction_id IS NULL
                     AND o.confirmed_at IS NULL AND o.failure_code IS NULL AND o.failure_message IS NULL
                     AND o.command_key IS NOT NULL AND LENGTH(o.command_key)>0
                     AND o.provider_payload IS NOT NULL
                     AND CAST(o.provider_payload AS BINARY)=CAST('tossBillingClientKeyConfigured=true' AS BINARY)
                     AND EXISTS(SELECT 1 FROM billing_agreements a WHERE a.id=o.billing_agreement_id
                         AND a.user_id=o.user_id AND a.provider=o.provider AND a.status='CANCELLED'
                         AND ((a.billing_key_ciphertext IS NULL AND a.billing_key_fingerprint IS NULL
                             AND a.billing_key_cleanup_status='NONE' AND a.billing_key_cleanup_started_at IS NULL
                             AND a.last_charged_at IS NULL AND a.failure_count=0)
                          OR EXISTS(SELECT 1 FROM payment_orders paid JOIN subscription_payments p
                             ON p.payment_order_id=paid.id AND p.billing_agreement_id=a.id
                             WHERE paid.id<>o.id AND paid.user_id=o.user_id AND p.user_id=o.user_id
                             AND paid.billing_agreement_id=a.id AND paid.provider=o.provider AND p.provider=o.provider
                             AND paid.status='DONE' AND p.payment_status IN ('DONE','REFUND'))))
                     AND NOT EXISTS(SELECT 1 FROM subscription_payments p WHERE p.payment_order_id=o.id)
                     AND NOT EXISTS(SELECT 1 FROM payment_receipts r WHERE r.payment_order_id=o.id)
                     AND NOT EXISTS(SELECT 1 FROM payment_reconciliation_incidents i WHERE i.payment_order_id=o.id)
                   )))
                """, id)
                || exists("""
                        SELECT 1 FROM subscription_payments p LEFT JOIN payment_orders o ON o.id=p.payment_order_id
                        WHERE p.user_id=? AND (p.payment_status='READY' OR o.id IS NULL OR o.user_id<>p.user_id
                            OR o.status<>'DONE')
                        """, id)
                || exists("SELECT 1 FROM payment_refunds WHERE user_id=? AND status NOT IN ('SUCCEEDED','CANCELLED','FAILED')", id)
                || exists("""
                        SELECT 1 FROM payment_reconciliation_incidents i WHERE i.status IN ('OPEN','ACKNOWLEDGED')
                        AND (i.user_id=? OR i.billing_agreement_id IN (SELECT id FROM billing_agreements WHERE user_id=?)
                            OR EXISTS(SELECT 1 FROM payment_orders o WHERE o.user_id=? AND
                                (o.id=i.payment_order_id OR o.order_id=i.order_id OR o.pg_transaction_id=i.provider_transaction_id)))
                        """, id, id, id)
                || exists("SELECT 1 FROM payment_entitlement_corrections WHERE user_id=? AND status IN ('REQUESTED','APPROVED','PROCESSING')", id)
                || exists("SELECT 1 FROM admin_subscription_corrections WHERE user_id=? AND status IN ('REQUESTED','APPROVED','PROCESSING')", id)
                // Settlement imports are not produced by the rehearsal. Never assume these are TEST rows.
                || exists("""
                        SELECT 1 FROM payment_settlements s WHERE s.user_id=?
                        OR EXISTS(SELECT 1 FROM payment_orders o WHERE o.user_id=? AND
                            (o.id=s.payment_order_id OR o.order_id=s.order_id OR o.pg_transaction_id=s.provider_payment_key))
                        OR EXISTS(SELECT 1 FROM subscription_payments p WHERE p.user_id=? AND
                            (p.id=s.subscription_payment_id OR p.pg_transaction_id=s.provider_payment_key))
                        """, id, id, id);
    }

    private void deleteSettled(long id) {
        db.update("DELETE FROM payment_operation_audit_logs WHERE target_user_id=?", id);
        db.update("DELETE FROM payment_receipts WHERE user_id=?", id);
        db.update("DELETE FROM payment_entitlement_corrections WHERE user_id=?", id);
        db.update("DELETE FROM payment_refunds WHERE user_id=?", id);
        db.update("DELETE FROM admin_subscription_corrections WHERE user_id=?", id);
        db.update("DELETE FROM payment_reconciliation_incidents WHERE user_id=?", id);
        db.update("DELETE FROM subscription_payments WHERE user_id=?", id);
        db.update("DELETE FROM payment_orders WHERE user_id=?", id);
        db.update("DELETE FROM billing_agreements WHERE user_id=?", id);
        db.update("DELETE FROM user_subscriptions WHERE user_id=?", id);
    }

    private void deleteExports(long id) {
        // Historical detached rows have no trustworthy owner. Never delete by reused email or numeric ID.
        if (exists("""
                SELECT 1 FROM whitelist_export_items WHERE whitelist_channel_id IS NULL
                  AND user_email_snapshot=(SELECT email FROM users WHERE id=?)
                """, id)) throw new IllegalStateException("Unattributed export requires review");
        B2TrialExports.remove(db, id, null);
    }

    private boolean exists(String sql, Object... args) {
        return Boolean.TRUE.equals(db.queryForObject("SELECT EXISTS(" + sql + ")", Boolean.class, args));
    }
}
