package com.atstudio.atstudio.service;

import com.atstudio.atstudio.config.B2TestRelease;
import com.atstudio.atstudio.config.ConsentPolicyProperties;
import com.atstudio.atstudio.entity.enums.UserRole;
import com.atstudio.atstudio.service.storage.LocalStorageService;
import org.springframework.core.env.StandardEnvironment;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.jdbc.datasource.DataSourceTransactionManager;
import org.springframework.jdbc.datasource.DriverManagerDataSource;

import java.nio.charset.StandardCharsets;
import java.nio.file.Path;
import java.time.ZoneId;

/** Offline WI053 synthetic fixtures only. Never add to a release classpath. */
public final class ReplayFixture {
    private static void check(boolean value) {
        if (!value) throw new AssertionError();
    }

    private static void unavailable(Runnable action) {
        try {
            action.run();
            throw new AssertionError("Expected hold");
        } catch (IllegalStateException expected) {
            check("B2 restore exclusion authority unavailable or stale".equals(expected.getMessage()));
        }
    }

    public static void main(String[] args) throws java.io.IOException {
        check(args.length == 1 && B2TestRelease.packaged()
                && ZoneId.systemDefault().equals(PilotAccess.SEOUL));
        var data = new String(System.in.readAllBytes(), StandardCharsets.US_ASCII).split(":");
        check(data.length == 5 && data[0].matches("[0-9]{4,5}")
                && data[1].matches("ats_trial_[0-9a-f]{12}") && data[2].matches("[0-9a-f]{48}")
                && data[3].matches("[a-f0-9]{64}") && data[4].matches("[a-f0-9]{64}"));
        var source = new DriverManagerDataSource("jdbc:mysql://127.0.0.1:" + data[0] + "/" + data[1]
                + "?serverTimezone=UTC&allowPublicKeyRetrieval=true&sslMode=DISABLED", "pilot_fixture", data[2]);
        var db = new JdbcTemplate(source);
        var root = Path.of("").toAbsolutePath().normalize();
        var pub = root.resolve("public");
        var priv = root.resolve("private");
        var storage = new LocalStorageService(pub.toString(), priv.toString(), true, new StandardEnvironment());
        var policy = new ConsentPolicyProperties() {
            @Override public SignupPolicies getSignupPolicies() {
                var text = new Document("fixture", "test");
                return new SignupPolicies(text, text, text);
            }
        };
        var gate = new B2TrialWorkGate(db);
        var file = data[3].equals(data[4]) && !"withdraw".equals(args[0]) ? "earlier" : "external";
        var auth = new B2TrialExclusions(root.resolve(file), pub, priv);
        gate.attach(auth);
        var erase = new B2TrialErasureService(db, new DataSourceTransactionManager(source), gate, storage, null);
        var trial = new B2TrialService(db, policy, null, null, gate);
        String trusted = data[3], previous = data[4];
        check(auth.read().head().equals(trusted) && auth.read().pilotSealed());
        unavailable(() -> new B2TrialExclusions(root.resolve("missing"), pub, priv));
        unavailable(() -> new B2TrialExclusions(root.resolve("corrupt"), pub, priv).read());
        if ("uncommitted".equals(args[0])) {
            unavailable(gate::verifyStartup);
            unavailable(() -> erase.replay(trusted));
            check(!gate.allowed(1L));
        } else if ("withdraw".equals(args[0])) {
            gate.verifyStartup();
            check(trial.session(1L, UserRole.USER) == B2TrialService.Access.PENDING);
            erase.withdraw(1L, "fixture");
            check(auth.read().withdrawn().size() == 1 && !auth.read().head().equals(trusted));
            gate.verifyStartup();
            check(trial.session(1L, UserRole.USER) == B2TrialService.Access.EXCLUDED);
        } else {
            boolean behind = "replay".equals(args[0]);
            check(behind || "current".equals(args[0]));
            if (behind) {
                unavailable(gate::verifyStartup);
                check(!gate.allowed(1L));
                // Simulate losing both DB and ledger to the same stale point.
                // Local consistency alone cannot establish external freshness.
                var stale = new B2TrialWorkGate(db);
                stale.attach(new B2TrialExclusions(root.resolve("earlier"), pub, priv));
                stale.verifyStartup();
                check(stale.allowed(1L));
                var staleJob = new B2TrialErasureService(db, new DataSourceTransactionManager(source),
                        stale, storage, null);
                unavailable(() -> staleJob.replay(trusted));
                check(!stale.allowed(1L));
                unavailable(() -> erase.replay(previous));
                check(!gate.allowed(1L));
            } else {
                gate.verifyStartup();
            }
            var first = erase.replay(trusted);
            check(first.complete() && first.erased() == (behind ? 1 : 0));
            var repeat = erase.replay(trusted);
            check(repeat.complete() && repeat.erased() == 0);
            gate.verifyStartup();
            check(auth.read().head().equals(trusted));
            check(trial.session(1L, UserRole.USER) == (auth.read().withdrawn().isEmpty()
                    ? B2TrialService.Access.PENDING : B2TrialService.Access.EXCLUDED));
            for (long i = 2; i <= 30; i++) {
                check(trial.session(i, UserRole.USER) == B2TrialService.Access.PENDING);
            }
            check(trial.session(31L, UserRole.ADMIN) == B2TrialService.Access.CURRENT);
            check(trial.session(32L, UserRole.USER) == B2TrialService.Access.EXCLUDED);
        }
        System.out.println("VERIFIED_" + args[0]);
    }
}
