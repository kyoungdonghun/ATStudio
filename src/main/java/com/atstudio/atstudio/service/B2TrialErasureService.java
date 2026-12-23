package com.atstudio.atstudio.service;

import com.atstudio.atstudio.common.exception.BUSINESS_ERROR;
import com.atstudio.atstudio.common.exception.BusinessException;
import com.atstudio.atstudio.service.storage.StorageService;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.stereotype.Service;
import org.springframework.transaction.PlatformTransactionManager;
import org.springframework.transaction.TransactionDefinition;
import org.springframework.transaction.support.TransactionTemplate;
import org.springframework.transaction.support.TransactionSynchronization;
import org.springframework.transaction.support.TransactionSynchronizationManager;

import java.security.MessageDigest;
import java.nio.charset.StandardCharsets;
import java.util.List;
import java.util.UUID;
import java.util.function.Supplier;

/**
 * B2-only. The calling account service validates the supplied password before entering here.
 * No controller, scheduler or automatic startup hook is permitted to close the trial or replay.
 */
@Service
public class B2TrialErasureService {
    private final JdbcTemplate db;
    private final TransactionTemplate tx;
    private final B2TrialWorkGate gate;
    private final StorageService storage;
    private final B2TrialRecords records;
    private final B2TrialFiles files;
    private final WithdrawalBillingCleanupService billing;
    private final TransactionTemplate noTx;

    public B2TrialErasureService(JdbcTemplate db, PlatformTransactionManager transactions,
                                  B2TrialWorkGate gate, StorageService storage, WithdrawalBillingCleanupService billing) {
        this.db = db;
        this.gate = gate;
        this.storage = storage;
        this.billing = billing;
        this.noTx = new TransactionTemplate(transactions);
        noTx.setPropagationBehavior(TransactionDefinition.PROPAGATION_NOT_SUPPORTED);
        this.tx = new TransactionTemplate(transactions);
        tx.setPropagationBehavior(TransactionDefinition.PROPAGATION_REQUIRES_NEW);
        tx.setTimeout(20);
        files = new B2TrialFiles(db, storage);
        records = new B2TrialRecords(db, files);
    }

    public void withdraw(Long userId, String verifiedPasswordHash) {
        if (userId == null || verifiedPasswordHash == null || verifiedPasswordHash.isBlank()) throw denied();
        gate.exclusive(() -> {
            boolean present = transact(() -> {
                var control = lockControl();
                gate.requireTrialData(false);
                var users = db.query("SELECT role,password FROM users WHERE id=? FOR UPDATE", (rs, i) ->
                        "USER".equals(rs.getString("role")) && matches(verifiedPasswordHash, rs.getString("password")), userId);
                if (users.isEmpty()) {
                    // Closure won the race. Queued file keys carry no identity, so a pending
                    // queue cannot certify that this caller's attachments have gone.
                    if (files.remaining() != 0) throw pending();
                    return false;
                }
                if (!users.get(0)) throw denied();
                UUID key = keyForUpdate(userId);
                records.verifyOwnership(userId);
                append(control, key);
                records.disable(userId);
                return true;
            });
            if (present) {
                try (var lease = storage.enterMutation()) {
                    cleanupKey(userId);
                    var outcome = transact(() -> records.erase(userId));
                    boolean removed = transact(() -> files.drainOwned(outcome.files()));
                    if (!outcome.complete() || !removed) throw pending();
                } catch (RuntimeException problem) {
                    // The admission decision is already committed. Never disclose SQL, paths or credentials.
                    throw pending();
                }
            }
            return null;
        });
    }

    /** Offline operator preflight and conditional close. Both are package-private, with no network surface. */
    record Plan(int members, String digest) {}
    record Outcome(int erased, int held, int pendingFiles) {
        boolean complete() { return held == 0 && pendingFiles == 0; }
    }

    Plan preview() {
        return gate.exclusive(() -> {
            gate.requireReadyForClosure();
            return transact(() -> plan(lockControl()));
        });
    }

    Outcome closeTrial(Plan expected) {
        return gate.exclusive(() -> {
            gate.requireReadyForClosure();
            transact(() -> {
                var control = lockControl();
                if (control.closed() || !plan(control).equals(expected)) throw denied();
                append(control, null);
                return null;
            });
            return reconcile(gate.authority().read(), true);
        });
    }

    /**
     * Offline only, before any inbound/outbound access. Caller supplies the independently
     * verified latest head, not a value learned from the restored backup.
     */
    Outcome replay(String trustedHead) {
        return gate.exclusive(() -> {
            gate.pause();
            var latest = gate.authority().read();
            if (!latest.head().equals(trustedHead)) throw B2TrialExclusions.unavailable();
            transact(() -> {
                var current = lockControl();
                if (!latest.chain().contains(current.head()) || (current.closed() && !latest.closed())
                        || (latest.pilotSealed() && B2TrialExclusions.EMPTY.equals(current.head()))) {
                    throw B2TrialExclusions.unavailable();
                }
                gate.requireTrialData(true);
                updateControl(latest);
                return null;
            });
            var result = reconcile(latest, false);
            if (result.complete() && !latest.closed()) gate.verifyStartup();
            return result;
        });
    }

    private void cleanupKey(long id) {
        Long agreement = transact(() -> records.cleanupCandidate(id));
        if (agreement == null) return;
        // Reuse the existing durable claim and provider result classification, never charge or retry here.
        // The account controller may hold an outer transaction, which this provider requires us to suspend.
        try {
            noTx.execute(status -> billing.cleanup(agreement));
        } catch (RuntimeException ignored) {
            // Only the subsequently locked database state can establish success. Never repeat an unknown action.
        }
    }

    private Outcome reconcile(B2TrialExclusions.Snapshot snapshot, boolean initialClose) {
        int erased = 0;
        int held = 0;
        long cursor = 0;
        try (var lease = storage.enterMutation()) {
            while (true) {
                var page = members(cursor);
                if (page.isEmpty()) break;
                for (var member : page) {
                    cursor = member.id();
                    if (!snapshot.excludes(member.key())) continue;
                    try {
                        transact(() -> {
                            lockControl();
                            lockUser(member.id());
                            if (!member.key().equals(keyForUpdate(member.id()))) throw denied();
                            records.verifyOwnership(member.id());
                            records.disable(member.id());
                            return null;
                        });
                        if (initialClose && !snapshot.withdrawn().contains(B2TrialExclusions.fingerprint(member.key())))
                            cleanupKey(member.id());
                        if (transact(() -> records.erase(member.id())).complete()) erased++;
                        else held++;
                    } catch (RuntimeException ex) {
                        held++; // keep processing independent owners, never return a false success
                    }
                }
            }
            return new Outcome(erased, held, drainFiles());
        }
    }

    private int drainFiles() {
        B2TrialFiles.Entry after = null;
        while (true) {
            var cursor = after;
            after = transact(() -> files.drainPage(cursor));
            if (after == null) return files.remaining();
        }
    }

    private Plan plan(Control control) {
        gate.requireTrialData(true);
        int count = 0;
        long cursor = 0;
        String digest = B2TrialExclusions.hash("B2:close:" + control.head());
        while (true) {
            List<Member> page = members(cursor);
            if (page.isEmpty()) break;
            for (var m : page) {
                records.verifyOwnership(m.id());
                cursor = m.id();
                digest = B2TrialExclusions.hash(digest + ":" + m.id() + ":" + m.key());
                count++;
            }
        }
        return new Plan(count, digest);
    }

    private List<Member> members(long cursor) {
        return db.query("SELECT user_id,trial_key FROM b2_trial_members WHERE user_id>? ORDER BY user_id LIMIT 128",
                (rs, i) -> new Member(rs.getLong(1), key(rs.getString(2))), cursor);
    }

    private void append(Control current, UUID key) {
        // Fsync first. A crash or failed DB commit leaves an ahead-of-DB ledger, never an unlogged purge.
        TransactionSynchronizationManager.registerSynchronization(new TransactionSynchronization() {
            @Override public void afterCompletion(int status) {
                if (status != STATUS_COMMITTED) gate.pause();
            }
        });
        try {
            var snapshot = gate.authority().exclude(current.head(), key);
            updateControl(snapshot);
        } catch (RuntimeException ex) {
            gate.pause();
            throw B2TrialExclusions.unavailable();
        }
    }

    private void updateControl(B2TrialExclusions.Snapshot latest) {
        if (latest.closed()) {
            db.update("UPDATE b2_trial_control SET erasure_head=?,closed_at=COALESCE(closed_at,CURRENT_TIMESTAMP(6)) WHERE id=1",
                    latest.head());
        } else {
            db.update("UPDATE b2_trial_control SET erasure_head=? WHERE id=1", latest.head());
        }
    }

    private Control lockControl() {
        return db.queryForObject("SELECT erasure_head,closed_at FROM b2_trial_control WHERE id=1 FOR UPDATE",
                (rs, i) -> new Control(rs.getString(1), rs.getTimestamp(2) != null));
    }

    private void lockUser(long id) {
        if (!"USER".equals(db.queryForObject("SELECT role FROM users WHERE id=? FOR UPDATE", String.class, id))) {
            throw denied();
        }
    }

    private UUID keyForUpdate(long id) {
        var keys = db.queryForList("SELECT trial_key FROM b2_trial_members WHERE user_id=? FOR UPDATE", String.class, id);
        if (keys.size() != 1) throw denied();
        return key(keys.get(0));
    }

    private static UUID key(String value) {
        UUID key = UUID.fromString(value);
        if (key.version() != 4 || key.variant() != 2 || !key.toString().equals(value)) throw denied();
        return key;
    }

    private static boolean matches(String expected, String current) {
        return current != null && MessageDigest.isEqual(expected.getBytes(StandardCharsets.UTF_8),
                current.getBytes(StandardCharsets.UTF_8));
    }

    private <T> T transact(Supplier<T> work) {
        return tx.execute(status -> work.get());
    }

    private record Member(long id, UUID key) {}
    private record Control(String head, boolean closed) {}
    private static BusinessException denied() { return new BusinessException(BUSINESS_ERROR.RESOURCE_NOT_ACCESS); }
    private static BusinessException pending() { return new BusinessException(BUSINESS_ERROR.TRIAL_ERASURE_PENDING); }
}
