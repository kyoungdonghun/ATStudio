package com.atstudio.atstudio.service;

import com.atstudio.atstudio.config.B2TestRelease;
import com.atstudio.atstudio.config.ConsentPolicyProperties;
import com.atstudio.atstudio.entity.enums.UserRole;
import com.atstudio.atstudio.service.storage.StorageService;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.jdbc.datasource.DataSourceTransactionManager;
import org.springframework.jdbc.datasource.DelegatingDataSource;
import org.springframework.transaction.support.TransactionSynchronizationManager;

import javax.sql.DataSource;
import java.nio.file.Path;
import java.sql.Connection;
import java.sql.SQLException;
import java.time.ZoneId;
import java.util.UUID;
import java.util.function.BooleanSupplier;

/** Trusted offline owner only. Never route or include in the application distribution. */
public final class Admission {
    private final DataSource source;
    private final ConsentPolicyProperties policy;
    private final Path ledger, pub, priv;
    private final BooleanSupplier fenced;

    private static void check(boolean ok) {
        if (!ok) throw new IllegalStateException("HOLD");
    }

    public Admission(DataSource raw, UUID instance, String schema, ConsentPolicyProperties policy,
                     Path ledger, Path pub, Path priv, BooleanSupplier fenced) {
        this.policy = policy;
        this.ledger = ledger;
        this.pub = pub;
        this.priv = priv;
        this.fenced = fenced;
        requireOwner();
        source = new DelegatingDataSource(raw) {
            @Override public Connection getConnection() throws SQLException {
                requireOwner();
                var link = super.getConnection();
                boolean valid = false;
                try {
                    try (var statement = link.createStatement();
                         var rows = statement.executeQuery("SELECT @@server_uuid, DATABASE()")) {
                        check(rows.next() && instance.toString().equals(rows.getString(1))
                                && schema.equals(rows.getString(2)) && !rows.next());
                    }
                    valid = true;
                    return link;
                } finally {
                    if (!valid) link.close();
                }
            }
            @Override public Connection getConnection(String user, String password) throws SQLException {
                throw new SQLException("HOLD");
            }
        };
    }

    private void requireOwner() {
        check(B2TestRelease.packaged() && ZoneId.systemDefault().equals(PilotAccess.SEOUL)
                && policy.getSignupPolicies() != null && fenced.getAsBoolean());
    }

    public boolean enroll(Path claims, byte[] original, String rosterHash, byte[] current, String grantHash) {
        requireOwner();
        var result = PilotBridge.enroll(source, PilotAccess.SEOUL, policy, ledger, pub, priv,
                claims, original, rosterHash, current, grantHash);
        requireOwner();
        return result == PilotMaintenance.Outcome.VERIFIED_30;
    }

    /** A successful return is a DB readiness check only. Independent freshness is a caller obligation. */
    public int reconcile(StorageService isolatedStorage, String trustedHead) {
        requireOwner();
        check(!TransactionSynchronizationManager.isActualTransactionActive());
        var db = new JdbcTemplate(source);
        var auth = new B2TrialExclusions(ledger, pub, priv);
        var latest = auth.read();
        check(latest.pilotSealed() && !latest.closed() && latest.head().equals(trustedHead));
        var gate = new B2TrialWorkGate(db);
        gate.attach(auth);
        var erasure = new B2TrialErasureService(db, new DataSourceTransactionManager(source), gate,
                isolatedStorage, null);
        var result = erasure.replay(trustedHead);
        check(result.complete());
        gate.verifyStartup();
        var trial = new B2TrialService(db, policy, null, null, gate);
        for (Long id : db.queryForList("SELECT user_id FROM b2_trial_members", Long.class))
            check(trial.session(id, UserRole.USER) == B2TrialService.Access.PENDING);
        check(auth.read().head().equals(trustedHead));
        requireOwner();
        return result.erased();
    }
}
