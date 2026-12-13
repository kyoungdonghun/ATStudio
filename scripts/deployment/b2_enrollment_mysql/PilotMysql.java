package com.atstudio.atstudio.service;

import com.atstudio.atstudio.config.ConsentPolicyProperties;
import com.atstudio.atstudio.entity.enums.UserRole;
import com.atstudio.atstudio.repository.*;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.jdbc.datasource.DriverManagerDataSource;
import org.springframework.data.jpa.repository.support.JpaRepositoryFactory;
import org.springframework.orm.jpa.*;
import org.springframework.orm.jpa.vendor.HibernateJpaVendorAdapter;
import org.springframework.transaction.support.DefaultTransactionStatus;
import java.nio.file.*;
import java.security.MessageDigest;
import java.time.LocalDate;
import java.util.*;

/** Disposable enrollment test. No Spring Boot application, live profile or HTTP endpoint. */
public final class PilotMysql {
    static final LocalDate DAY = LocalDate.of(2026,12,13);
    static String hash(byte[] data) throws Exception {
        return HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(data));
    }
    static void check(boolean ok) { if (!ok) throw new AssertionError(); }
    static void exercise(DriverManagerDataSource ds, LocalContainerEntityManagerFactoryBean factory,
                         String name) throws Exception {
        var db = new JdbcTemplate(ds);
        var emf = Objects.requireNonNull(factory.getObject());
        var repos = new JpaRepositoryFactory(SharedEntityManagerCreator.createSharedEntityManager(emf));
        var gate = new B2TrialWorkGate(db);
        Path dir = Files.createDirectory(Path.of(name)).toRealPath();
        Path ledger = Files.writeString(dir.resolve("ledger"), B2TrialExclusions.HEADER);
        var exclusion = new B2TrialExclusions(ledger,dir.resolve("public"),dir.resolve("private"));
        gate.attach(exclusion);
        gate.verifyStartup();
        var policies = new ConsentPolicyProperties() {
            @Override public SignupPolicies getSignupPolicies() {
                var text = new Document("fixture","test");
                return new SignupPolicies(text,text,text);
            }
        };
        var trial = new B2TrialService(db,policies,null,null,gate) {
            @Override LocalDate today() { return DAY; }
        };
        var job = new B2PilotEnrollment(trial,gate,db,repos.getRepository(UserRepository.class),
                repos.getRepository(UserSubscriptionRepository.class),repos.getRepository(PaymentOrderRepository.class),
                repos.getRepository(BillingAgreementRepository.class),repos.getRepository(SubscriptionPaymentRepository.class),
                repos.getRepository(TrackDownloadRepository.class));
        var tx = new JpaTransactionManager(emf) {
            @Override protected void doCommit(DefaultTransactionStatus status) {
                if (name.equals("abort")) throw new IllegalStateException("synthetic commit failure");
                super.doCommit(status);
            }
        };
        tx.setRollbackOnCommitFailure(true);
        var roster = new StringBuilder("B1-ISSUANCE-V1\n");
        var grants = new StringBuilder("B1-GRANTS-V1,"+DAY+"\n");
        for (int i=1;i<=30;i++) {
            roster.append(i+"\n");
            grants.append(i+","+(i+100)+",1,2026-11-23,2026-12-22,5,"+(i==1 || name.equals("usage") && i==30?1:0)+"\n");
        }
        byte[] a=roster.toString().getBytes(), b=grants.toString().getBytes();
        var outcome = PilotMaintenance.runOnce(job,trial,gate,db,tx,dir,a,hash(a),b,hash(b));
        boolean success = name.equals("normal");
        check((outcome == PilotMaintenance.Outcome.VERIFIED_30) == success);
        check(Files.exists(dir.resolve("b2-pilot.claim")));
        var record = exclusion.read();
        check(record.pilotSealed() == !name.equals("usage"));
        check(db.queryForObject("select count(*) from b2_trial_members",Long.class)==(success?30:0));
        check(db.queryForObject("select erasure_head from b2_trial_control where id=1",String.class)
                .equals(success?record.head():B2TrialExclusions.EMPTY));
        if (success) {
            for (long i=1;i<=30;i++) check(trial.session(i, UserRole.USER)==B2TrialService.Access.PENDING);
            check(trial.session(31L, UserRole.ADMIN)==B2TrialService.Access.CURRENT);
            check(trial.session(32L, UserRole.USER)==B2TrialService.Access.EXCLUDED);
        }
        check(PilotMaintenance.runOnce(job,trial,gate,db,tx,dir,a,hash(a),b,hash(b))==PilotMaintenance.Outcome.HOLD);
        check(exclusion.read().equals(record));
        if (name.equals("abort")) {
            try { gate.verifyStartup(); throw new AssertionError(); } catch (RuntimeException expected) {}
        }
        System.out.println("VERIFIED_"+name);
    }
    public static void main(String[] args) throws Exception {
        check(args.length==1 && Set.of("normal","abort","usage").contains(args[0]));
        var fields = new String(System.in.readAllBytes()).split(":");
        check(fields.length==3 && fields[0].matches("[0-9]{4,5}") && fields[1].matches("ats_trial_[a-f0-9]{12}")
                && fields[2].matches("[a-f0-9]{48}"));
        var ds = new DriverManagerDataSource("jdbc:mysql://127.0.0.1:"+fields[0]+"/"+fields[1]
                +"?serverTimezone=UTC&allowPublicKeyRetrieval=true&sslMode=DISABLED", "pilot_fixture",fields[2]);
        var factory = new LocalContainerEntityManagerFactoryBean();
        factory.setJpaVendorAdapter(new HibernateJpaVendorAdapter());
        factory.setDataSource(ds);
        factory.setPackagesToScan("com.atstudio.atstudio.entity");
        factory.setJpaPropertyMap(Map.of("hibernate.hbm2ddl.auto","validate",
                "hibernate.physical_naming_strategy","org.hibernate.boot.model.naming.PhysicalNamingStrategySnakeCaseImpl"));
        factory.afterPropertiesSet();
        try { exercise(ds,factory,args[0]); } finally { factory.destroy(); }
    }
}
