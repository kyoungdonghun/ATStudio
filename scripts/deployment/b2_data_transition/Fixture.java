package com.atstudio.atstudio.service;

import com.atstudio.atstudio.config.ConsentPolicyProperties;
import com.atstudio.atstudio.entity.enums.UserRole;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.jdbc.datasource.DriverManagerDataSource;

import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.time.LocalDate;
import java.time.ZoneId;
import java.time.ZoneOffset;

/** Disposable loopback client for the bounded pilot window. Never ship this test class. */
public final class Fixture {
    public static void main(String[] args) throws Exception {
        PilotMysql.check(args.length == 0);
        var fields = new String(System.in.readAllBytes(), StandardCharsets.US_ASCII).split(":");
        PilotMysql.check(fields.length == 3 && fields[0].matches("[0-9]{4,5}")
                && fields[1].matches("ats_trial_[a-f0-9]{12}") && fields[2].matches("[a-f0-9]{48}"));
        var source = new DriverManagerDataSource("jdbc:mysql://127.0.0.1:" + fields[0] + "/" + fields[1]
                + "?serverTimezone=UTC&allowPublicKeyRetrieval=true&sslMode=DISABLED", "pilot_fixture", fields[2]);
        var policy = new ConsentPolicyProperties() {
            @Override public SignupPolicies getSignupPolicies() {
                var text = new Document("fixture", "test");
                return new SignupPolicies(text, text, text);
            }
        };
        var zone = ZoneId.systemDefault();
        var day = LocalDate.now(PilotAccess.SEOUL);
        var dir = Files.createDirectory(Path.of(fields[1])).toRealPath();
        var ledger = Files.writeString(dir.resolve("ledger"), B2TrialExclusions.HEADER);
        var pub = dir.resolve("public");
        var priv = dir.resolve("private");
        var issued = new StringBuilder("B1-ISSUANCE-V1\n");
        var snapshot = new StringBuilder("B1-GRANTS-V1," + day + "\n");
        for (int i = 1; i <= 30; i++) {
            issued.append(i).append('\n');
            snapshot.append(i).append(',').append(100 + i)
                    .append(",1,2026-11-23,2026-12-22,5,").append(i == 1 ? 1 : 0).append('\n');
        }
        byte[] a = issued.toString().getBytes(StandardCharsets.US_ASCII);
        byte[] b = snapshot.toString().getBytes(StandardCharsets.US_ASCII);
        var rosterHash = PilotMysql.hash(a);
        var grantHash = PilotMysql.hash(b);
        PilotMysql.check(PilotBridge.enroll(source, ZoneOffset.ofHours(5), policy, ledger, pub, priv, dir,
                a, rosterHash, b, grantHash) == PilotMaintenance.Outcome.HOLD);
        PilotMysql.check(!Files.exists(dir.resolve("b2-pilot.claim")));
        PilotMysql.check(PilotBridge.enroll(source, zone, policy, ledger, pub, priv, dir,
                a, rosterHash, b, grantHash) == PilotMaintenance.Outcome.VERIFIED_30);
        PilotMysql.check(Files.exists(dir.resolve("b2-pilot.claim")));
        var before = Files.readString(ledger);
        PilotMysql.check(PilotBridge.enroll(source, zone, policy, ledger, pub, priv, dir,
                a, rosterHash, b, grantHash) == PilotMaintenance.Outcome.HOLD);
        PilotMysql.check(before.equals(Files.readString(ledger)));
        var db = new JdbcTemplate(source);
        var gate = new B2TrialWorkGate(db);
        gate.attach(new B2TrialExclusions(ledger, pub, priv));
        gate.verifyStartup();
        var trial = new B2TrialService(db, policy, null, null, gate);
        for (long i = 1; i <= 30; i++) {
            PilotMysql.check(trial.session(i, UserRole.USER) == B2TrialService.Access.PENDING);
        }
        PilotMysql.check(trial.session(31L, UserRole.ADMIN) == B2TrialService.Access.CURRENT);
        PilotMysql.check(trial.session(32L, UserRole.USER) == B2TrialService.Access.EXCLUDED);
        System.out.println("VERIFIED_bridge");
    }
}
