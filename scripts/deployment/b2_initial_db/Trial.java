package com.atstudio.atstudio.service;

import com.atstudio.atstudio.config.ConsentPolicyProperties;
import com.atstudio.atstudio.service.storage.LocalStorageService;
import org.springframework.core.env.StandardEnvironment;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.jdbc.datasource.DataSourceTransactionManager;
import org.springframework.jdbc.datasource.DriverManagerDataSource;

import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.util.UUID;

/** Windows loopback synthetic test, never ship this class. */
public final class Trial {
    private static void check(boolean condition) {
        if (!condition) throw new AssertionError();
    }

    public static void main(String[] args) throws Exception {
        String[] v = new String(System.in.readAllBytes(), StandardCharsets.US_ASCII).split(":");
        check(args.length == 1 && v.length == 5 && v[0].matches("[0-9]{4,5}") &&
                v[1].matches("ats_trial_[0-9a-f]{12}") && v[2].matches("[0-9a-f]{48}"));
        var ds = new DriverManagerDataSource("jdbc:mysql://127.0.0.1:"+v[0]+"/"+v[1]+
                "?serverTimezone=Asia/Seoul&characterEncoding=UTF-8&zeroDateTimeBehavior=convertToNull",
                "pilot_fixture", v[2]);
        var policy = new ConsentPolicyProperties() {
            @Override public SignupPolicies getSignupPolicies() {
                var text = new Document("fixture", "test");
                return new SignupPolicies(text, text, text);
            }
        };
        var root = Path.of("").toRealPath();
        var ledger = root.resolve("authority");
        var pub = root.resolve("public");
        var priv = root.resolve("private");
        var storage = new LocalStorageService(pub.toString(), priv.toString(), true, new StandardEnvironment());
        var admission = new Admission(ds, UUID.fromString(v[3]), v[1], policy, ledger, pub, priv, () -> true);
        switch (args[0]) {
            case "enroll" -> {
                var a = Files.readAllBytes(root.resolve("issued"));
                var b = Files.readAllBytes(root.resolve("grants"));
                check(admission.enroll(root, a, PilotMysql.hash(a), b, PilotMysql.hash(b)));
                check(Files.isRegularFile(root.resolve("b2-pilot.claim")));
            }
            case "withdraw" -> {
                var db = new JdbcTemplate(ds);
                var gate = new B2TrialWorkGate(db);
                gate.attach(new B2TrialExclusions(ledger, pub, priv));
                gate.verifyStartup();
                new B2TrialErasureService(db, new DataSourceTransactionManager(ds), gate, storage, null)
                        .withdraw(1L, "fixture");
            }
            case "current", "behind" -> {
                int erased = admission.reconcile(storage, v[4]);
                check(erased == (args[0].equals("current") ? 0 : 1));
                check(admission.reconcile(storage, v[4]) == 0);
            }
            default -> throw new AssertionError();
        }
        System.out.println("VERIFIED_"+args[0]);
    }
}
