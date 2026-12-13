package com.atstudio.atstudio.service;

import com.atstudio.atstudio.config.B2TestRelease;
import com.atstudio.atstudio.config.ConsentPolicyProperties;
import com.atstudio.atstudio.repository.BillingAgreementRepository;
import com.atstudio.atstudio.repository.PaymentOrderRepository;
import com.atstudio.atstudio.repository.SubscriptionPaymentRepository;
import com.atstudio.atstudio.repository.TrackDownloadRepository;
import com.atstudio.atstudio.repository.UserRepository;
import com.atstudio.atstudio.repository.UserSubscriptionRepository;
import org.springframework.data.jpa.repository.support.JpaRepositoryFactory;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.orm.jpa.JpaTransactionManager;
import org.springframework.orm.jpa.LocalContainerEntityManagerFactoryBean;
import org.springframework.orm.jpa.SharedEntityManagerCreator;
import org.springframework.orm.jpa.vendor.HibernateJpaVendorAdapter;
import org.springframework.transaction.support.TransactionSynchronizationManager;

import javax.sql.DataSource;
import java.nio.file.Path;
import java.time.ZoneId;
import java.util.Map;
import java.util.Objects;

/** Offline callable only. The owner verifies identity, private paths, policy and exclusive custody. */
public final class PilotBridge {
    private PilotBridge() {}

    public static PilotMaintenance.Outcome enroll(DataSource source, ZoneId b1Zone,
            ConsentPolicyProperties policy, Path ledger, Path publicRoot, Path privateRoot,
            Path claimDirectory, byte[] original, String rosterHash, byte[] current, String grantHash) {
        if (!B2TestRelease.packaged() || !ZoneId.systemDefault().equals(b1Zone)
                || TransactionSynchronizationManager.isActualTransactionActive()
                || policy == null || policy.getSignupPolicies() == null) {
            return PilotMaintenance.Outcome.HOLD;
        }
        var factory = new LocalContainerEntityManagerFactoryBean();
        factory.setJpaVendorAdapter(new HibernateJpaVendorAdapter());
        factory.setDataSource(source);
        factory.setPackagesToScan("com.atstudio.atstudio.entity");
        factory.setJpaPropertyMap(Map.of(
                "hibernate.hbm2ddl.auto", "validate",
                "hibernate.physical_naming_strategy",
                "org.hibernate.boot.model.naming.PhysicalNamingStrategySnakeCaseImpl"));
        try {
            factory.afterPropertiesSet();
            var db = new JdbcTemplate(source);
            var emf = Objects.requireNonNull(factory.getObject());
            var repos = new JpaRepositoryFactory(SharedEntityManagerCreator.createSharedEntityManager(emf));
            var gate = new B2TrialWorkGate(db);
            gate.attach(new B2TrialExclusions(ledger, publicRoot, privateRoot));
            gate.verifyStartup();
            if (!gate.authority().read().head().equals(B2TrialExclusions.EMPTY)
                    || db.queryForObject("SELECT COUNT(*) FROM b2_trial_file_cleanup", Long.class) != 0) {
                return PilotMaintenance.Outcome.HOLD;
            }
            // Enrollment does not call the signup or marketing paths.
            var trial = new B2TrialService(db, policy, null, null, gate);
            var job = new B2PilotEnrollment(trial, gate, db,
                    repos.getRepository(UserRepository.class),
                    repos.getRepository(UserSubscriptionRepository.class),
                    repos.getRepository(PaymentOrderRepository.class),
                    repos.getRepository(BillingAgreementRepository.class),
                    repos.getRepository(SubscriptionPaymentRepository.class),
                    repos.getRepository(TrackDownloadRepository.class));
            var tx = new JpaTransactionManager(emf);
            tx.setRollbackOnCommitFailure(true);
            return PilotMaintenance.runOnce(job, trial, gate, db, tx, claimDirectory,
                    original, rosterHash, current, grantHash);
        } catch (RuntimeException failure) {
            return PilotMaintenance.Outcome.HOLD;
        } finally {
            factory.destroy();
        }
    }
}
