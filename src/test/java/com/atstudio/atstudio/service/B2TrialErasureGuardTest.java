package com.atstudio.atstudio.service;

import com.atstudio.atstudio.service.storage.StorageRoot;
import com.atstudio.atstudio.service.storage.StorageService;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.io.TempDir;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.ValueSource;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.jdbc.datasource.DataSourceTransactionManager;
import org.springframework.jdbc.datasource.DriverManagerDataSource;

import java.nio.file.Files;
import java.nio.file.Path;
import java.util.UUID;
import java.util.regex.Pattern;

import static org.junit.jupiter.api.Assertions.*;
import static org.mockito.Mockito.*;

class B2TrialErasureGuardTest {
    @TempDir Path root;

    @Test void ordinaryReleaseDoesNotReadAnyTrialStateOrPermitErasure() {
        var jdbc = mock(JdbcTemplate.class);
        var gate = new B2TrialWorkGate(jdbc, false);
        assertTrue(gate.allowed(7L));
        assertTrue(gate.runIfOpen(() -> true, false));
        assertThrows(IllegalStateException.class, () -> gate.exclusive(() -> true));
        verifyNoInteractions(jdbc);
    }

    @Test void authorityDoesNotStoreIdentityAndWillNotAcceptCorruptionOrForks() throws Exception {
        var path = root.resolve("authority");
        Files.writeString(path, B2TrialExclusions.HEADER);
        var authority = new B2TrialExclusions(path, root.resolve("a"), root.resolve("b"));
        UUID key = UUID.randomUUID();
        var first = authority.exclude(B2TrialExclusions.EMPTY, key);
        assertTrue(first.excludes(key));
        assertFalse(Files.readString(path).contains(key.toString()));
        assertEquals(first, authority.exclude(first.head(), key));
        assertThrows(IllegalStateException.class, () -> authority.exclude(B2TrialExclusions.EMPTY, UUID.randomUUID()));
        var closed = authority.exclude(first.head(), null);
        assertTrue(closed.closed());
        assertTrue(closed.excludes(UUID.randomUUID()));
        assertEquals(closed, authority.exclude(closed.head(), key));
        String saved = Files.readString(path);
        Files.writeString(path, saved.substring(0, saved.length() - 1));
        assertThrows(IllegalStateException.class, authority::read);
        Files.writeString(path, saved.replace("CLOSE", "STALE"));
        assertThrows(IllegalStateException.class, authority::read);
        assertThrows(IllegalStateException.class, () -> new B2TrialExclusions(path, root, root.resolve("b")));
    }

    private record Trial(JdbcTemplate jdbc, B2TrialWorkGate gate, B2TrialErasureService service,
                         StorageService storage, WithdrawalBillingCleanupService cleanup) implements AutoCloseable {
        @Override public void close() { jdbc.execute("SHUTDOWN"); }
    }

    private Trial openTrial() throws Exception {
        var ds = new DriverManagerDataSource("jdbc:h2:mem:" + UUID.randomUUID()
                + ";MODE=MySQL;DB_CLOSE_DELAY=-1;NON_KEYWORDS=ROLE");
        var jdbc = new JdbcTemplate(ds);
        jdbc.execute("CREATE TABLE users(id BIGINT, role VARCHAR(10),password VARCHAR(20),is_deleted BOOLEAN CHECK (is_deleted=FALSE),refresh_token VARCHAR(50))");
        jdbc.execute("CREATE TABLE b2_trial_control(id BIGINT,closed_at TIMESTAMP,erasure_head CHAR(64))");
        jdbc.execute("CREATE TABLE b2_trial_members(user_id BIGINT,trial_key CHAR(36),source VARCHAR(16),closing_at TIMESTAMP)");
        jdbc.execute("CREATE TABLE b2_trial_file_cleanup(file_key VARCHAR(500))");
        jdbc.execute("CREATE TABLE tracks(user_id BIGINT)");
        jdbc.execute("CREATE TABLE albums(created_by BIGINT)");
        jdbc.execute("CREATE TABLE notices(user_id BIGINT)");
        jdbc.execute("CREATE TABLE mail_campaigns(created_by BIGINT,published_by BIGINT)");
        // Match the archive inventory, without relying on MySQL DDL support in H2.
        var tables = Pattern.compile("(?m)^CREATE TABLE ([a-z0-9_]+)").matcher(
                Files.readString(Path.of("src/main/resources/schema.sql")));
        while (tables.find()) jdbc.execute("CREATE TABLE IF NOT EXISTS " + tables.group(1) + "(id BIGINT)");
        jdbc.update("INSERT INTO b2_trial_control VALUES (1,NULL,?)", B2TrialExclusions.EMPTY);
        jdbc.update("INSERT INTO b2_trial_members VALUES (1,?,'SIGNUP',NULL)", UUID.randomUUID().toString());
        jdbc.update("INSERT INTO users VALUES (1,'USER','fixture',FALSE,'prior')");
        var path = root.resolve("authority");
        Files.writeString(path, B2TrialExclusions.HEADER);
        var gate = new B2TrialWorkGate(jdbc, true);
        gate.attach(new B2TrialExclusions(path, root.resolve("a"), root.resolve("b")));
        gate.verifyStartup();
        assertTrue(gate.allowed(1L));
        var storage = mock(StorageService.class);
        var cleanup = mock(WithdrawalBillingCleanupService.class);
        var service = new B2TrialErasureService(jdbc, new DataSourceTransactionManager(ds), gate, storage, cleanup);
        return new Trial(jdbc, gate, service, storage, cleanup);
    }

    @Test void evenARollbackFollowingTheDurableAppendStopsNewWork() throws Exception {
        try (var trial = openTrial()) {
            assertThrows(org.springframework.dao.DataIntegrityViolationException.class, () -> trial.service.withdraw(1L, "fixture"));
            assertEquals(B2TrialExclusions.EMPTY, trial.jdbc.queryForObject("SELECT erasure_head FROM b2_trial_control", String.class));
            assertNotEquals(B2TrialExclusions.EMPTY, trial.gate.authority().read().head());
            assertFalse(trial.gate.allowed(1L));
            trial.gate.run(() -> fail("No dispatch after a rolled back exclusion"));
            assertThrows(IllegalStateException.class, trial.gate::verifyStartup);
            verifyNoInteractions(trial.storage, trial.cleanup);
        }
    }

    @Test void salesSchemaAddedAfterPreviewBlocksEveryErasureEntryBeforeEffects() throws Exception {
        try (var trial = openTrial()) {
            var plan = trial.service.preview();
            trial.jdbc.execute("CREATE TABLE sales_license_period(user_id BIGINT)");
            trial.jdbc.update("INSERT INTO sales_license_period VALUES (1)");
            assertThrows(IllegalStateException.class, () -> trial.service.closeTrial(plan));
            assertThrows(IllegalStateException.class, () -> trial.service.withdraw(1L, "fixture"));
            assertThrows(IllegalStateException.class, () -> trial.service.replay(B2TrialExclusions.EMPTY));
            assertThrows(IllegalStateException.class, trial.gate::verifyStartup);
            assertEquals(B2TrialExclusions.EMPTY, trial.gate.authority().read().head());
            assertEquals(1L, trial.jdbc.queryForObject("SELECT user_id FROM sales_license_period", Long.class));
            verifyNoInteractions(trial.storage, trial.cleanup);
        }
    }

    @Test void replacementTableAtTheExpectedCountCannotPassOfflineRehearsal() throws Exception {
        try (var trial = openTrial()) {
            var plan = trial.service.preview();
            trial.jdbc.execute("ALTER TABLE social_accounts RENAME TO another_table");
            assertThrows(IllegalStateException.class, () -> trial.service.closeTrial(plan));
            assertThrows(IllegalStateException.class, () -> trial.service.replay(B2TrialExclusions.EMPTY));
            assertEquals(B2TrialExclusions.EMPTY, trial.gate.authority().read().head());
            verifyNoInteractions(trial.storage, trial.cleanup);
        }
    }

    @ParameterizedTest @ValueSource(longs = {-1, 0, 2})
    void nonpositiveOrOrphanedRegistryCannotBypassPagination(long id) throws Exception {
        try (var trial = openTrial()) {
            if (id <= 0) trial.jdbc.update("INSERT INTO users VALUES (?,'USER','fixture',FALSE,NULL)", id);
            trial.jdbc.update("INSERT INTO b2_trial_members VALUES (?,?,'SIGNUP',NULL)", id, UUID.randomUUID().toString());
            assertThrows(IllegalStateException.class, trial.service::preview);
            assertThrows(IllegalStateException.class, () -> trial.service.replay(B2TrialExclusions.EMPTY));
            assertThrows(IllegalStateException.class, trial.gate::verifyStartup);
            assertEquals(B2TrialExclusions.EMPTY, trial.gate.authority().read().head());
            verifyNoInteractions(trial.storage, trial.cleanup);
        }
    }

    @Test void closePlanBindsTheAccountAsWellAsItsTrialKey() throws Exception {
        try (var trial = openTrial()) {
            var plan = trial.service.preview();
            trial.jdbc.update("INSERT INTO users VALUES (2,'USER','fixture',FALSE,NULL)");
            trial.jdbc.update("UPDATE b2_trial_members SET user_id=2");
            assertNotEquals(plan, trial.service.preview());
            assertThrows(com.atstudio.atstudio.common.exception.BusinessException.class, () -> trial.service.closeTrial(plan));
            assertEquals(B2TrialExclusions.EMPTY, trial.gate.authority().read().head());
            verifyNoInteractions(trial.storage, trial.cleanup);
        }
    }

    @Test void paymentCleanupRequiresConsistentLocalEvidenceAndKeepsUnrelatedOwnersIndependent() {
        var db = new JdbcTemplate(new DriverManagerDataSource("jdbc:h2:mem:" + UUID.randomUUID()
                + ";MODE=MySQL;DB_CLOSE_DELAY=-1;NON_KEYWORDS=ROLE"));
        var records = new B2TrialRecords(db, null);
        try {
            db.execute("CREATE TABLE users(id BIGINT, role VARCHAR, is_deleted BOOLEAN)");
            db.execute("CREATE TABLE b2_trial_members(user_id BIGINT, closing_at TIMESTAMP)");
            db.execute("""
                    CREATE TABLE billing_agreements(id BIGINT,user_id BIGINT,provider VARCHAR,status VARCHAR,
                        billing_key_ciphertext VARCHAR,billing_key_fingerprint VARCHAR,billing_key_cleanup_status VARCHAR,
                        billing_key_cleanup_started_at TIMESTAMP,last_charged_at TIMESTAMP,failure_count INT)
                    """);
            db.execute("""
                    CREATE TABLE payment_orders(id BIGINT,user_id BIGINT,order_id VARCHAR,purpose VARCHAR,
                        amount DECIMAL,provider VARCHAR,status VARCHAR,subscription_id BIGINT,billing_cycle VARCHAR,
                        billing_agreement_id BIGINT,user_subscription_id BIGINT,pg_transaction_id VARCHAR,
                        provider_attempt INT DEFAULT 0,processing_started_at TIMESTAMP,provider_idempotency_key VARCHAR,
                        confirmed_at TIMESTAMP,failure_code VARCHAR,failure_message VARCHAR,command_key VARCHAR,provider_payload VARCHAR)
                    """);
            db.execute("""
                    CREATE TABLE subscription_payments(id BIGINT,user_id BIGINT,payment_order_id BIGINT,provider VARCHAR,
                        payment_status VARCHAR,subscription_id BIGINT,billing_cycle VARCHAR,amount DECIMAL,
                        user_subscription_id BIGINT,billing_agreement_id BIGINT,pg_transaction_id VARCHAR)
                    """);
            db.execute("CREATE TABLE payment_receipts(payment_order_id BIGINT)");
            db.execute("""
                    CREATE TABLE payment_reconciliation_incidents(user_id BIGINT,status VARCHAR,payment_order_id BIGINT,
                        billing_agreement_id BIGINT,order_id VARCHAR,provider_transaction_id VARCHAR)
                    """);
            db.execute("""
                    CREATE TABLE payment_settlements(user_id BIGINT,payment_order_id BIGINT,subscription_payment_id BIGINT,
                        order_id VARCHAR,provider_payment_key VARCHAR)
                    """);
            db.execute("CREATE TABLE payment_refunds(user_id BIGINT,status VARCHAR)");
            db.execute("CREATE TABLE payment_entitlement_corrections(user_id BIGINT,status VARCHAR)");
            db.execute("CREATE TABLE admin_subscription_corrections(user_id BIGINT,status VARCHAR)");
            db.update("INSERT INTO users VALUES(1,'USER',TRUE)");
            db.update("INSERT INTO b2_trial_members VALUES(1,CURRENT_TIMESTAMP)");
            db.update("INSERT INTO billing_agreements VALUES(8,1,'TOSS','CANCELLED','fixture',NULL,'NONE',NULL,NULL,0)");
            db.update("INSERT INTO payment_settlements VALUES(2,NULL,NULL,'other','other')");
            db.update("""
                    INSERT INTO payment_orders(id,user_id,order_id,purpose,amount,provider,status,subscription_id,
                        billing_cycle,billing_agreement_id,user_subscription_id,pg_transaction_id)
                    VALUES(9,1,'ord','BILLING_AGREEMENT',0,'TOSS','DONE',3,'MONTHLY',8,4,'local')
                    """);
            assertEquals(8L, records.cleanupCandidate(1));
            db.update("UPDATE payment_orders SET purpose='SUBSCRIBE', amount=1000");
            assertNull(records.cleanupCandidate(1));
            db.update("INSERT INTO subscription_payments VALUES(7,1,9,'TOSS','DONE',3,'MONTHLY',900,4,8,'local')");
            assertNull(records.cleanupCandidate(1));
            db.update("UPDATE subscription_payments SET amount=1000");
            for (String purpose : new String[]{"SUBSCRIBE","UPGRADE","RENEWAL"}) {
                db.update("UPDATE payment_orders SET purpose=?", purpose);
                assertEquals(8L, records.cleanupCandidate(1));
            }
            db.update("UPDATE subscription_payments SET payment_status='REFUND'");
            assertEquals(8L, records.cleanupCandidate(1));
            db.update("INSERT INTO payment_settlements VALUES(NULL,NULL,NULL,'ord',NULL)");
            assertNull(records.cleanupCandidate(1));
            db.update("UPDATE payment_settlements SET order_id='external',provider_payment_key='local' WHERE user_id IS NULL");
            assertNull(records.cleanupCandidate(1));
            db.update("DELETE FROM payment_settlements WHERE user_id IS NULL");
            db.update("INSERT INTO payment_reconciliation_incidents VALUES(NULL,'OPEN',NULL,NULL,'ord',NULL)");
            assertNull(records.cleanupCandidate(1));
            db.update("UPDATE payment_reconciliation_incidents SET status='RESOLVED'");
            assertEquals(8L, records.cleanupCandidate(1));
            db.update("INSERT INTO payment_entitlement_corrections VALUES(1,'APPROVED')");
            assertNull(records.cleanupCandidate(1));
            db.update("UPDATE payment_entitlement_corrections SET status='CANCELLED'");
            db.update("INSERT INTO admin_subscription_corrections VALUES(1,'REQUESTED')");
            assertNull(records.cleanupCandidate(1));
            db.update("UPDATE admin_subscription_corrections SET status='CANCELLED'");
            assertEquals(8L, records.cleanupCandidate(1));
            db.update("UPDATE billing_agreements SET billing_key_cleanup_started_at=CURRENT_TIMESTAMP");
            assertNull(records.cleanupCandidate(1));
        } finally {
            db.execute("SHUTDOWN");
        }
    }

    @Test void fileQueueCannotAddressCatalogOrOtherNamespaces() {
        String tail = "a".repeat(32) + ".jpg";
        for (String unsafe : new String[]{"../" + tail, "questions/attachments/../" + tail,
                "tracks/audio/" + tail, "company-docs/1/../" + tail, "playlists/thumbnails/" + tail}) {
            assertThrows(IllegalStateException.class, () -> new B2TrialFiles.Entry(StorageRoot.PRIVATE, unsafe));
        }
        assertThrows(IllegalStateException.class, () -> new B2TrialFiles.Entry(StorageRoot.PUBLIC,
                "questions/attachments/" + tail));
    }

    @Test void duplicatePathsDoNotBypassTheRawRowLimit() {
        var jdbc = new JdbcTemplate(new DriverManagerDataSource("jdbc:h2:mem:" + UUID.randomUUID()
                + ";MODE=MySQL;DB_CLOSE_DELAY=-1"));
        jdbc.execute("CREATE TABLE playlists(user_id BIGINT,thumbnail VARCHAR(500))");
        jdbc.execute("CREATE TABLE questions(user_id BIGINT,id BIGINT)");
        jdbc.execute("CREATE TABLE question_attachments(question_id BIGINT,file_path VARCHAR(500))");
        jdbc.execute("CREATE TABLE company_certifications(user_id BIGINT,id BIGINT)");
        jdbc.execute("CREATE TABLE company_certification_documents(certification_id BIGINT,stored_path VARCHAR(500))");
        jdbc.update("INSERT INTO playlists SELECT 1, ? FROM SYSTEM_RANGE(1,4097)",
                "playlists/thumbnails/" + "b".repeat(32) + ".jpg");
        var store = mock(StorageService.class);
        var files = new B2TrialFiles(jdbc, store);
        assertThrows(IllegalStateException.class, () -> files.collect(1));
        verifyNoInteractions(store);
        jdbc.execute("SHUTDOWN");
    }
}
