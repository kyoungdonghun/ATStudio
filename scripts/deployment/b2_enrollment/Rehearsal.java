package com.atstudio.atstudio.service;

import com.atstudio.atstudio.config.ConsentPolicyProperties;
import com.atstudio.atstudio.entity.*;
import com.atstudio.atstudio.entity.enums.*;
import com.atstudio.atstudio.repository.*;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.jdbc.datasource.*;
import org.springframework.transaction.support.DefaultTransactionStatus;
import java.lang.reflect.Proxy;
import java.nio.file.*;
import java.security.MessageDigest;
import java.time.LocalDate;
import java.util.*;
import java.util.function.Function;

/** Test only. No Spring application, HTTP, production configurations, or provider integrations. */
public final class Rehearsal {
    static final LocalDate DAY = LocalDate.of(2026, 12, 13);

    static <T> T repo(Class<T> type, String method, Function<Object[], Object> answer) {
        return type.cast(Proxy.newProxyInstance(type.getClassLoader(), new Class<?>[]{type},
                (proxy, call, args) -> {
                    if (!call.getName().equals(method)) throw new AssertionError(call.getName());
                    return answer.apply(args);
                }));
    }

    static String hash(byte[] data) throws Exception {
        return HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(data));
    }

    static void check(boolean ok, String scenario) {
        if (!ok) throw new AssertionError(scenario);
    }

    static void exercise(String scenario, String schema) throws Exception {
        Path dir = Files.createDirectory(Path.of(scenario)).toRealPath();
        var ds = new DriverManagerDataSource("jdbc:h2:mem:"+scenario+";MODE=MySQL;DB_CLOSE_DELAY=-1");
        var tx = new DataSourceTransactionManager(ds) {
            @Override protected void doCommit(DefaultTransactionStatus status) {
                if (scenario.equals("rollback")) throw new IllegalStateException("synthetic");
                super.doCommit(status);
            }
        };
        tx.setRollbackOnCommitFailure(true);
        var db = new JdbcTemplate(ds);
        db.execute("create table users(id bigint primary key)");
        db.execute("create table track_downloads(user_id bigint, downloaded_at timestamp)");
        db.execute(schema);
        var gate = new B2TrialWorkGate(db);
        Path ledger = Files.writeString(dir.resolve("ledger"), B2TrialExclusions.HEADER);
        var exclusion = new B2TrialExclusions(ledger, dir.resolve("public"), dir.resolve("private"));
        gate.attach(exclusion);
        gate.verifyStartup();
        var policies = new ConsentPolicyProperties() {
            @Override public SignupPolicies getSignupPolicies() {
                var text = new Document("fixture", "test");
                return new SignupPolicies(text, text, text);
            }
        };
        var trial = new B2TrialService(db, policies, null, null, gate) {
            @Override LocalDate today() { return DAY; }
        };
        Map<Long, User> accounts = new HashMap<>();
        Map<Long, UserSubscription> grants = new HashMap<>();
        var plan = Subscription.builder().id(2L).userType(UserType.INDIVIDUAL).downloadPerDay(5).build();
        StringBuilder roster = new StringBuilder("B1-ISSUANCE-V1\n");
        StringBuilder current = new StringBuilder("B1-GRANTS-V1," + (scenario.equals("yesterday") ? DAY.minusDays(1) : DAY) + "\n");
        for (long i=1; i<=30; i++) {
            var user = User.builder().id(i).password("fixture").isVerified(true)
                    .role(scenario.equals("admin") && i==30 ? UserRole.ADMIN : UserRole.USER).build();
            accounts.put(i, user);
            db.update("insert into users values (?)", i);
            grants.put(i, UserSubscription.builder().id(100+i).user(user).subscription(plan)
                    .startedAt(LocalDate.of(2026,11,23)).expiresAt(LocalDate.of(2026,12,22))
                    .billingCycle(BillingCycle.MONTHLY).status(SubscriptionStatus.CANCELLED).build());
            if (i==30 && scenario.equals("short")) continue;
            roster.append(i==30 && scenario.equals("mismatch") ? 31 :
                    i==30 && scenario.equals("repeated") ? 29 : i).append("\n");
            current.append(i).append(",").append(i==30 && scenario.equals("duplicate") ? 101 : 100+i)
                    .append(i==30 && scenario.equals("plan") ? ",3," : ",2,")
                    .append("2026-11-23,2026-12-22,5,").append(i==30 ? 1 : 0).append("\n");
        }
        if (!scenario.equals("postdrift"))
            db.update("insert into track_downloads values (30, ?)", DAY.atStartOfDay().minusHours(9));
        var job = new B2PilotEnrollment(trial, gate, db,
                repo(UserRepository.class,"findByIdForUpdate",a -> Optional.of(accounts.get(a[0]))),
                repo(UserSubscriptionRepository.class,"findByUserIDForUpdate",a -> Optional.of(grants.get(a[0]))),
                repo(PaymentOrderRepository.class,"existsByUser_Id",a -> scenario.equals("paid")),
                repo(BillingAgreementRepository.class,"existsByUser_Id",a -> false),
                repo(SubscriptionPaymentRepository.class,"existsByUser",a -> false),
                repo(TrackDownloadRepository.class,"countInPeriod",a ->
                        ((User)a[0]).getId()==30L && !scenario.equals("quota") ? 1L : 0L));
        byte[] orig = roster.toString().getBytes(), snap = current.toString().getBytes();
        if (scenario.equals("stale")) exclusion.sealPilot();
        if (scenario.equals("claimed")) Files.createFile(dir.resolve("b2-pilot.claim"));
        var result = PilotMaintenance.runOnce(job,trial,gate,db,tx,dir,
                scenario.equals("missing") ? null : orig, scenario.equals("badpin") ? hash(snap) : hash(orig),
                snap, scenario.equals("grantpin") ? "0".repeat(64) : hash(snap));
        boolean ok = scenario.equals("clean");
        check((result==PilotMaintenance.Outcome.VERIFIED_30)==ok, scenario);
        boolean written = ok || scenario.equals("postdrift");
        check(db.queryForObject("select count(*) from b2_trial_members",Long.class)==(written ? 30 : 0), scenario);
        var after = exclusion.read();
        check(after.pilotSealed()==(written || scenario.equals("stale") || scenario.equals("rollback")),scenario);
        if (ok || scenario.equals("rollback") || scenario.equals("postdrift")) {
            check(PilotMaintenance.runOnce(job,trial,gate,db,tx,dir,orig,hash(orig),snap,hash(snap))
                    == PilotMaintenance.Outcome.HOLD,scenario);
            check(after.equals(exclusion.read()),scenario);
        }
        System.out.println("PASS " + scenario);
    }

    public static void main(String[] args) throws Exception {
        String schema = Files.readString(Path.of(args[0]));
        for (String name : List.of("clean","short","mismatch","duplicate","yesterday","badpin",
                "grantpin","missing","plan","repeated",
                "admin","paid","quota","claimed","stale","rollback","postdrift")) exercise(name,schema);
    }
}
