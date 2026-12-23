package com.atstudio.atstudio.service;

import com.atstudio.atstudio.common.exception.BUSINESS_ERROR;
import com.atstudio.atstudio.common.exception.BusinessException;
import com.atstudio.atstudio.service.storage.LocalStorageService;
import com.atstudio.atstudio.service.storage.StorageDeleteResult;
import com.atstudio.atstudio.service.storage.StorageRoot;
import org.springframework.dao.DuplicateKeyException;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.jdbc.datasource.DataSourceTransactionManager;
import org.springframework.jdbc.datasource.DriverManagerDataSource;
import org.springframework.mock.env.MockEnvironment;
import org.springframework.test.util.ReflectionTestUtils;
import org.springframework.transaction.support.TransactionSynchronizationManager;

import java.io.BufferedReader;
import java.io.InputStreamReader;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.UUID;
import java.util.concurrent.CountDownLatch;
import java.util.concurrent.Executors;
import java.util.concurrent.TimeUnit;

import static org.junit.jupiter.api.Assertions.*;

/** Invoked only by the disposable local MySQL harness. No endpoint or external provider. */
public final class B2TrialErasureMysqlFixture {
    private static final String COVER = "playlists/thumbnails/" + "a".repeat(32) + ".jpg";
    private static final String SHARED = "playlists/thumbnails/" + "b".repeat(32) + ".jpg";
    private static final String ATTACH = "questions/attachments/" + "c".repeat(32) + ".pdf";
    private static final String DOC = "company-docs/3/12345678/" + "d".repeat(32) + ".pdf";
    private final JdbcTemplate db;
    private final Path publicRoot;
    private final Path privateRoot;
    private final Path ledger;
    private final B2TrialWorkGate gate;
    private final B2TrialErasureService erasure;
    private boolean defer;
    private int providerCalls;

    public static void main(String[] args) throws Exception {
        assertEquals(0, args.length);
        Path work = Path.of("").toRealPath();
        assertTrue(work.getParent().getFileName().toString().equals("WI-20261212-ATS-012")
                && work.getFileName().toString().matches("erasure-[a-z0-9_]+"));
        var input = new BufferedReader(new InputStreamReader(System.in));
        String op = input.readLine(), name = input.readLine();
        assertTrue(name.matches("ats_erasure_[0-9a-f]{16}"));
        int port = Integer.parseInt(input.readLine());
        assertTrue(port > 1024 && port < 65536);
        var ds = new DriverManagerDataSource("jdbc:mysql://127.0.0.1:" + port + "/" + name
                + "?useSSL=false&allowPublicKeyRetrieval=true", "trial_fixture", input.readLine());
        var jdbc = new JdbcTemplate(ds);
        assertEquals(work.resolve("fixture/data"), Path.of(jdbc.queryForObject("SELECT @@datadir", String.class)).toRealPath());
        String folder = input.readLine();
        assertTrue(folder.equals("before") || folder.equals("restored") || folder.equals("rollback"));
        var fixture = new B2TrialErasureMysqlFixture(ds, work.resolve(folder));
        switch (op) {
            case "prepare" -> fixture.prepare();
            case "mixed", "substitution" -> fixture.rejectInvalidInventory(op.equals("mixed"));
            case "withdraw" -> fixture.withdraw();
            case "restore" -> fixture.restore();
            case "close" -> fixture.close();
            case "rollback" -> fixture.restoreAfterClose();
            case "fault" -> assertThrows(InjectedFailure.class, () -> fixture.cutover(true));
            case "cutover" -> fixture.cutover(false);
            case "repeat" -> assertThrows(DuplicateKeyException.class, () -> fixture.cutover(false));
            default -> throw new AssertionError();
        }
        System.out.println("PASS");
    }

    private B2TrialErasureMysqlFixture(DriverManagerDataSource ds, Path root) {
        db = new JdbcTemplate(ds);
        publicRoot = root.resolve("public");
        privateRoot = root.resolve("private");
        ledger = root.getParent().resolve("independent.log");
        var storage = new LocalStorageService(publicRoot.toString(), privateRoot.toString(), true, new MockEnvironment()) {
            @Override public StorageDeleteResult delete(StorageRoot root, String key) {
                if (defer && DOC.equals(key)) return StorageDeleteResult.DEFERRED;
                return super.delete(root, key);
            }
        };
        ReflectionTestUtils.invokeMethod(storage, "init");
        gate = new B2TrialWorkGate(db, true);
        var mock = new WithdrawalBillingCleanupService(null, null, null) {
            @Override public CleanupOutcome cleanup(Long id) {
                assertFalse(TransactionSynchronizationManager.isActualTransactionActive());
                providerCalls++;
                assertEquals(1, db.update("""
                        UPDATE billing_agreements SET billing_key_ciphertext=NULL,billing_key_fingerprint=NULL
                        WHERE id=? AND status='CANCELLED' AND billing_key_cleanup_status='NONE'
                        """, id));
                return CleanupOutcome.SUCCEEDED;
            }
        };
        erasure = new B2TrialErasureService(db, new DataSourceTransactionManager(ds), gate, storage, mock);
    }

    private void prepare() throws Exception {
        Files.writeString(ledger, B2TrialExclusions.HEADER);
        for (String key : new String[]{COVER, SHARED, ATTACH, DOC, "tracks/local.wav", "tracks/local.mp3"}) {
            Path path = (key.equals(ATTACH) || key.equals(DOC) ? privateRoot : publicRoot).resolve(key);
            Files.createDirectories(path.getParent());
            Files.writeString(path, "fixture");
        }
        statements("""
                INSERT INTO users(id,nickname,email,role,password,is_verified,refresh_token) VALUES
                 (1,'admin','admin@example.invalid','ADMIN','fixture',1,NULL),
                 (2,'paid','paid@example.invalid','USER','fixture',1,NULL),
                 (3,'trial','trial@example.invalid','USER','fixture',1,'old'),
                 (4,'unverified','new@example.invalid','USER','fixture',0,NULL),
                 (5,'other','other@example.invalid','USER','fixture',1,NULL);
                INSERT INTO subscriptions(id,name,user_type,price_monthly,price_yearly,download_per_day,max_whitelist_channels)
                 VALUES(1,'STANDARD','INDIVIDUAL',1000,10000,3,1);
                INSERT INTO user_subscriptions(id,user_id,subscription_id,billing_cycle,status,started_at,expires_at)
                 VALUES(1,2,1,'MONTHLY','ACTIVE','2026-12-01','2027-01-01'),(2,3,1,'MONTHLY','CANCELLED','2026-11-23','2026-12-22');
                INSERT INTO tracks(id,title,bpm,tonality,user_id,audio_file,stream_audio_file,is_active)
                 VALUES (1,'First',100,'D',1,'tracks/local.wav','tracks/local.mp3',1),
                        (2,'Second',90,'C',1,'tracks/local.wav','tracks/local.mp3',0);
                INSERT INTO tags(id,name,type) VALUES(1,'Test','GENRE');
                INSERT INTO track_tags(track_id,tag_id) VALUES(1,1);
                INSERT INTO albums(id,title,created_by) VALUES(1,'Fixture',1),(2,'Trial likes only',1);
                INSERT INTO album_tracks(album_id,track_id) VALUES(1,1);
                INSERT INTO album_likes(user_id,album_id) VALUES(3,1),(2,1),(3,2);
                INSERT INTO likes(user_id,track_id) VALUES (3,1),(2,1),(3,2);
                INSERT INTO licenses(user_id,track_id,license_code) VALUES(3,1,'trial-proof'),(2,1,'paid-proof');
                INSERT INTO track_downloads(user_id,track_id) VALUES(3,1),(3,2);
                UPDATE tracks SET like_count=2,download_count=1,play_count=9 WHERE id=1;
                UPDATE tracks SET like_count=1,download_count=1,play_count=3 WHERE id=2;
                UPDATE albums SET like_count=2 WHERE id=1;
                UPDATE albums SET like_count=1 WHERE id=2;
                INSERT INTO email_verification_tokens(user_id,token,expires_at) VALUES(3,'verify',NOW()),(4,'pending',NOW());
                INSERT INTO password_reset_tokens(user_id,token,expires_at) VALUES(3,'reset',NOW());
                INSERT INTO social_accounts(user_id,provider,provider_id) VALUES(3,'GOOGLE','fixture');
                INSERT INTO user_consents(user_id,consent_type,policy_version) VALUES(3,'TERMS_OF_SERVICE','fixture');
                INSERT INTO marketing_choices(user_id,allowed,source,policy_version,decided_at) VALUES(3,1,'PROFILE','fixture',NOW());
                INSERT INTO mail_campaigns(id,kind,audience,revision,title,details,send_on,effective_on,state,created_by,created_at)
                 VALUES(1,'MARKETING','MEMBERS','fixture','Fixture','test',CURDATE(),CURDATE(),'DRAFT',1,NOW());
                INSERT INTO campaign_recipients(campaign_id,user_id,status,updated_at) VALUES(1,3,'PENDING',NOW());
                INSERT INTO questions(id,user_id,title,content,category) VALUES(1,3,'fixture','fixture','OTHER');
                INSERT INTO answers(user_id,question_id,content) VALUES(1,1,'fixture');
                INSERT INTO billing_mail_notices(fingerprint,user_id,event_key,kind,details,status,created_at,updated_at)
                 VALUES('first',3,'question:1','INQUIRY_RECEIVED','fixture','PENDING',NOW(),NOW()),
                  ('second',NULL,'question:1','OPERATOR_INQUIRY','fixture','PENDING',NOW(),NOW());
                INSERT INTO company_certifications(id,user_id,document_path) VALUES(1,3,'company-docs/3/12345678');
                INSERT INTO company_certification_audit_logs(certification_id,actor_user_id,action) VALUES(1,1,'REVIEWED');
                INSERT INTO whitelist_channels(id,user_id,channel_url,channel_name) VALUES(1,3,'fixture','Test'),(2,2,'paid','Paid');
                INSERT INTO whitelist_export_batches(id,file_name,item_count,exported_by,keyword_filter,note) VALUES(1,'batch.csv',2,1,'trial','trial');
                INSERT INTO whitelist_export_items(batch_id,whitelist_channel_id,status_at_export,user_email_snapshot,channel_name_snapshot,channel_url_snapshot,exported_at_snapshot)
                 VALUES(1,1,'DRAFT','trial@example.invalid','Test','fixture',NOW()),(1,2,'DRAFT','paid@example.invalid','Paid','paid',NOW());
                """);
        db.update("INSERT INTO playlists(id,user_id,title,thumbnail) VALUES(1,3,'one',?),(2,3,'two',?),(3,2,'paid',?)",
                COVER, SHARED, SHARED);
        db.update("INSERT INTO playlist_tracks(playlist_id,track_id,track_order) VALUES(1,1,1)");
        db.update("INSERT INTO question_attachments(question_id,original_name,file_path,file_size) VALUES(1,'fixture',?,7)", ATTACH);
        db.update("INSERT INTO company_certification_documents(certification_id,original_filename,stored_path,size_bytes) VALUES(1,'fixture',?,7)", DOC);
        db.update("""
                INSERT INTO b2_trial_members(user_id,trial_key,source,pilot_grant_id,pilot_plan_id,pilot_started_at,pilot_expires_at,pilot_quota)
                 VALUES(3,?,'PILOT',2,1,'2026-11-23','2026-12-22',3)
                """, UUID.randomUUID().toString());
        enroll(4);
        attach();
        db.update("UPDATE b2_trial_control SET erasure_head=? WHERE id=1", gate.authority().sealPilot().head());
        assertEquals(2, erasure.preview().members());
    }

    private void rejectInvalidInventory(boolean mixed) {
        gate.attach(new B2TrialExclusions(ledger, publicRoot, privateRoot));
        String initial = head();
        if (mixed) {
            assertThrows(IllegalStateException.class, gate::verifyStartup);
            assertThrows(IllegalStateException.class, () -> erasure.withdraw(3L, "fixture"));
        }
        assertThrows(IllegalStateException.class, () -> erasure.replay(initial));
        assertEquals(initial, head());
        assertEquals(initial, gate.authority().read().head());
        assertEquals(2, count("b2_trial_members"));
        assertEquals(1, scalar("SELECT COUNT(*) FROM users WHERE id=3 AND NOT is_deleted AND password='fixture'"));
        if (mixed) assertEquals(1, scalar("SELECT COUNT(*) FROM sales_license_period WHERE user_id=3"));
        assertEquals(0, providerCalls);
    }

    private void withdraw() throws Exception {
        attach();
        String initial = head();
        enroll(1);
        assertThrows(IllegalStateException.class, erasure::preview);
        assertThrows(IllegalStateException.class, () -> erasure.replay(initial));
        assertThrows(IllegalStateException.class, gate::verifyStartup);
        assertEquals(initial, head());
        assertEquals(initial, gate.authority().read().head());
        assertEquals(1, db.update("DELETE FROM b2_trial_members WHERE user_id=1"));
        gate.verifyStartup();
        String operation = UUID.randomUUID().toString();
        db.update("""
                INSERT INTO storage_mutations(operation_id,domain,mutation_type,storage_root,new_key,old_key,state)
                VALUES(?,'PLAYLIST','REPLACE','PUBLIC',?,?,'RETRY')
                """, operation, COVER, "playlists/thumbnails/" + "f".repeat(32) + ".jpg");
        assertThrows(IllegalStateException.class, () -> new B2TrialFiles(db, null).collect(3L));
        assertTrue(Files.exists(publicRoot.resolve(COVER)));
        assertEquals(1, db.update("DELETE FROM storage_mutations WHERE operation_id=?", operation));
        assertThrows(BusinessException.class, () -> erasure.withdraw(1L, "fixture"));
        assertThrows(BusinessException.class, () -> erasure.withdraw(2L, "fixture"));
        assertThrows(BusinessException.class, () -> erasure.withdraw(3L, "stale"));
        assertTrue(gate.authority().read().pilotSealed());
        assertTrue(gate.authority().read().withdrawn().isEmpty());
        defer = true;
        assertEquals(BUSINESS_ERROR.TRIAL_ERASURE_PENDING,
                assertThrows(BusinessException.class, () -> erasure.withdraw(3L, "fixture")).getErrorCode());
        assertEquals(1, count("b2_trial_file_cleanup"));
        assertEquals(BUSINESS_ERROR.TRIAL_ERASURE_PENDING,
                assertThrows(BusinessException.class, () -> erasure.withdraw(3L, "fixture")).getErrorCode());
        assertFalse(gate.allowed(3L));
        assertThrows(IllegalStateException.class, gate::verifyStartup);
        defer = false;
        assertTrue(erasure.replay(head()).complete());
        assertTrue(erasure.replay(head()).complete());
        verifyRemoved();
        erasure.withdraw(3L, "fixture");
        db.update("INSERT INTO users(nickname,email) VALUES('trial','trial@example.invalid')");
        assertEquals(0, scalar("SELECT COUNT(*) FROM users WHERE email='trial@example.invalid' AND (is_verified OR refresh_token IS NOT NULL)"));
        assertEquals(0, providerCalls);
        String after = Files.readString(ledger);
        assertFalse(after.contains("@"));
        Files.writeString(ledger, B2TrialExclusions.HEADER);
        assertThrows(IllegalStateException.class, gate::verifyStartup);
        Files.writeString(ledger, after);
        gate.verifyStartup();
    }

    private void restore() throws Exception {
        assertTrue(Files.exists(privateRoot.resolve(DOC)));
        assertEquals(2, count("licenses"));
        assertThrows(IllegalStateException.class, () -> new B2TrialExclusions(publicRoot.resolve("missing"), publicRoot, privateRoot));
        assertThrows(IllegalStateException.class, () -> new B2TrialExclusions(ledger.resolveSibling("missing"), publicRoot, privateRoot));
        String saved = Files.readString(ledger);
        Files.writeString(ledger, saved + "damaged\n");
        var authority = new B2TrialExclusions(ledger, publicRoot, privateRoot);
        assertThrows(IllegalStateException.class, authority::read);
        Files.writeString(ledger, saved);
        gate.attach(authority);
        assertThrows(IllegalStateException.class, gate::verifyStartup);
        assertFalse(gate.allowed(3L));
        assertThrows(IllegalStateException.class, () -> erasure.replay(B2TrialExclusions.EMPTY));
        // A pre-registration copy has the accounts but no trial identities. The ledger must not
        // bless it by advancing to the new head and permitting the withdrawn pilot to re-enroll.
        String prior = head();
        String oldTrial = db.queryForObject("SELECT trial_key FROM b2_trial_members WHERE user_id=3", String.class);
        db.update("DELETE FROM b2_trial_members WHERE user_id=3");
        db.update("UPDATE b2_trial_control SET erasure_head=? WHERE id=1", B2TrialExclusions.EMPTY);
        assertThrows(IllegalStateException.class, () -> erasure.replay(authority.read().head()));
        assertEquals(B2TrialExclusions.EMPTY, head());
        assertFalse(gate.allowed(3L));
        db.update("""
                INSERT INTO b2_trial_members(user_id,trial_key,source,pilot_grant_id,pilot_plan_id,pilot_started_at,pilot_expires_at,pilot_quota)
                VALUES(3,?,'PILOT',2,1,'2026-11-23','2026-12-22',3)
                """,oldTrial);
        db.update("UPDATE b2_trial_control SET erasure_head=? WHERE id=1",prior);
        UUID old = UUID.fromString(db.queryForObject("SELECT trial_key FROM b2_trial_members WHERE user_id=3", String.class));
        // Restore a key that the exclusion ledger already treats as withdrawn. A second
        // preflight or close cannot replay any provider request during offline reconciliation.
        db.update("""
                INSERT INTO billing_agreements(id,user_id,provider,status,provider_customer_key,billing_key_ciphertext)
                VALUES(90,3,'TOSS','ACTIVE','restored','synthetic-unknown')
                """);
        assertEquals(1,erasure.replay(authority.read().head()).held());
        assertThrows(IllegalStateException.class, erasure::preview);
        assertThrows(IllegalStateException.class, () -> erasure.closeTrial(new B2TrialErasureService.Plan(1,"stale")));
        assertEquals(0, providerCalls);
        db.update("UPDATE billing_agreements SET billing_key_ciphertext=NULL WHERE id=90");
        var result = erasure.replay(authority.read().head());
        assertTrue(result.complete());
        assertEquals(1, result.erased());
        verifyRemoved();
        assertThrows(IllegalStateException.class, () -> gate.requireFresh(old));
        gate.requireFresh(UUID.randomUUID());
        assertEquals(0, providerCalls);
    }

    private void close() throws Exception {
        attach();
        abandonedPreparation();
        var stalePlan = erasure.preview();
        db.update("INSERT INTO users(id,nickname,email,password) VALUES(6,'charge','charge@example.invalid','fixture'),(7,'pending','pending@example.invalid','fixture')");
        enroll(6);
        enroll(7);
        assertThrows(BusinessException.class, () -> erasure.closeTrial(stalePlan));
        statements("""
                INSERT INTO user_subscriptions(id,user_id,subscription_id,billing_cycle,status,started_at,expires_at)
                 VALUES(3,6,1,'MONTHLY','ACTIVE','2026-12-01','2027-01-01');
                INSERT INTO billing_agreements(id,user_id,provider,status,provider_customer_key,billing_key_ciphertext)
                 VALUES(1,6,'TOSS','ACTIVE','fixture','synthetic'),(2,7,'TOSS','ACTIVE','fixture2','synthetic2');
                INSERT INTO payment_orders(id,order_id,user_id,purpose,provider,status,subscription_id,billing_cycle,amount,expires_at)
                 VALUES(1,'fixture1',6,'SUBSCRIBE','TOSS','DONE',1,'MONTHLY',1000,NOW()),
                       (2,'fixture2',7,'SUBSCRIBE','TOSS','PENDING_PROVIDER_CONFIRMATION',1,'MONTHLY',1000,NOW());
                UPDATE payment_orders SET billing_agreement_id=1 WHERE id=1;
                UPDATE billing_agreements SET last_charged_at=NOW() WHERE id=1;
                INSERT INTO payment_orders(id,order_id,user_id,command_key,purpose,provider,status,subscription_id,
                   billing_agreement_id,billing_cycle,amount,expires_at,provider_payload)
                 VALUES(3,'abandoned-before-success',6,'prep','SUBSCRIBE','TOSS','IN_PROGRESS',1,1,'YEARLY',9000,
                    NOW(),'tossBillingClientKeyConfigured=true');
                INSERT INTO subscription_payments(user_id,user_subscription_id,subscription_id,payment_order_id,billing_agreement_id,billing_cycle,provider,amount,payment_status)
                 VALUES(6,3,1,1,1,'MONTHLY','TOSS',1000,'DONE');
                """);
        erasure.withdraw(6L, "fixture");
        assertEquals(1, providerCalls);
        assertEquals(0, scalar("SELECT COUNT(*) FROM users WHERE id=6"));
        assertEquals(0, count("subscription_payments"));
        var plan = erasure.preview();
        String openHead = head();
        assertEquals(2, plan.members());
        var pool = Executors.newFixedThreadPool(2);
        CountDownLatch entered = new CountDownLatch(1), release = new CountDownLatch(1);
        try {
            var reader = pool.submit(() -> gate.run(() -> {
                entered.countDown();
                try { assertTrue(release.await(10, TimeUnit.SECONDS)); }
                catch (InterruptedException e) { throw new AssertionError(e); }
            }));
            assertTrue(entered.await(10, TimeUnit.SECONDS));
            var close = pool.submit(() -> erasure.closeTrial(plan));
            assertFalse(close.isDone());
            release.countDown();
            reader.get(10, TimeUnit.SECONDS);
            var result = close.get(15, TimeUnit.SECONDS);
            assertEquals(1, result.held());
            assertEquals(1, result.erased());
        } finally {
            pool.shutdownNow();
        }
        assertEquals(0, scalar("SELECT COUNT(*) FROM users WHERE id=4"));
        assertEquals(0, count("email_verification_tokens"));
        assertEquals(1, scalar("SELECT COUNT(*) FROM users WHERE id=7 AND is_deleted AND password IS NULL AND email<>'pending@example.invalid'"));
        assertEquals(1, count("payment_orders"));
        assertEquals(1, providerCalls);
        gate.run(() -> fail("delivery after closure"));
        erasure.withdraw(4L, "fixture");
        assertThrows(IllegalStateException.class, gate::verifyStartup);
        String closedHead = gate.authority().read().head();
        assertNotEquals(openHead, closedHead);
        assertThrows(IllegalStateException.class, () -> erasure.closeTrial(plan));
        assertThrows(IllegalStateException.class, () -> erasure.replay(openHead));
        assertEquals(1, erasure.replay(closedHead).held());
        assertEquals(1, scalar("SELECT COUNT(*) FROM payment_orders WHERE user_id=7 AND status='PENDING_PROVIDER_CONFIRMATION'"));
        assertEquals(closedHead, head());
        preserved();
        assertEquals(1, providerCalls);
        // Simulated independent reconciliation, not a retry and not an inferred provider response.
        db.update("UPDATE payment_orders SET status='FAILED' WHERE user_id=7");
        db.update("UPDATE billing_agreements SET billing_key_ciphertext=NULL WHERE user_id=7");
        assertTrue(erasure.replay(closedHead).complete());
        assertThrows(IllegalStateException.class, () -> erasure.closeTrial(plan));
        assertEquals(0, erasure.replay(closedHead).erased());
        assertEquals(1, providerCalls);
        verifyClosed(closedHead);
    }

    private void restoreAfterClose() throws Exception {
        gate.attach(new B2TrialExclusions(ledger, publicRoot, privateRoot));
        String trusted = gate.authority().read().head();
        String stale = head();
        assertNotEquals(stale, trusted);
        assertThrows(IllegalStateException.class, gate::verifyStartup);
        assertThrows(IllegalStateException.class, () -> erasure.replay(stale));
        assertEquals(stale, head());
        assertEquals(2, count("b2_trial_members"));
        assertEquals(2, erasure.replay(trusted).erased());
        assertEquals(0, erasure.replay(trusted).erased());
        assertEquals(0, providerCalls);
        verifyClosed(trusted);
    }

    private static final class InjectedFailure extends RuntimeException {}

    // Only the sales rehearsal invokes this. The unique claim lives outside all three snapshots.
    private void cutover(boolean injectFailure) throws Exception {
        gate.attach(new B2TrialExclusions(ledger, publicRoot, privateRoot));
        String trusted = gate.authority().read().head();
        assertTrue(gate.authority().read().closed());
        var tx = new org.springframework.transaction.support.TransactionTemplate(
                new DataSourceTransactionManager(db.getDataSource()));
        tx.executeWithoutResult(status -> {
            db.update("INSERT INTO fixture_control.sale_start(id,closed_head) VALUES(1,?)", trusted);
            assertDoesNotThrow(() -> verifyClosed(trusted));
            db.update("""
                    UPDATE tracks t SET play_count=0, download_count=0,
                    like_count=(SELECT COUNT(*) FROM likes l WHERE l.track_id=t.id)
                    """);
            if (injectFailure) throw new InjectedFailure();
            db.update("UPDATE albums a SET like_count=(SELECT COUNT(*) FROM album_likes l WHERE l.album_id=a.id)");
            assertEquals(2, scalar("SELECT COUNT(*) FROM tracks WHERE play_count=0 AND download_count=0 AND like_count=(id=1)"));
            assertEquals(2, scalar("SELECT COUNT(*) FROM albums WHERE like_count=(id=1)"));
        });
        verifyClosed(trusted);
    }

    private void verifyClosed(String trusted) throws Exception {
        assertEquals(trusted, head());
        assertEquals(trusted, gate.authority().read().head());
        assertEquals(1, scalar("SELECT COUNT(*) FROM b2_trial_control WHERE closed_at IS NOT NULL"));
        assertEquals(1, count("licenses"));
        assertEquals(1, count("user_subscriptions"));
        assertEquals(0, scalar("SELECT COUNT(*) FROM users WHERE id NOT IN (1,2,5)"));
        for (String table : new String[]{"payment_orders", "billing_agreements", "subscription_payments",
                "email_verification_tokens", "b2_trial_file_cleanup", "track_downloads"})
            assertEquals(0, count(table), table);
        assertFalse(Files.exists(publicRoot.resolve(COVER)));
        assertFalse(Files.exists(privateRoot.resolve(ATTACH)));
        assertFalse(Files.exists(privateRoot.resolve(DOC)));
        assertEquals(0, count("b2_trial_members"));
        assertEquals(3, count("users"));
        assertThrows(IllegalStateException.class, gate::verifyStartup);
        preserved();
    }

    private void abandonedPreparation() {
        for (int id=8; id<=14; id++) {
            db.update("INSERT INTO users(id,nickname,email,password) VALUES(?,?,?,'fixture')",
                    id, "abandoned" + id, "abandoned" + id + "@example.invalid");
            enroll(id);
            db.update("""
                    INSERT INTO billing_agreements(id,user_id,provider,status,provider_customer_key)
                    VALUES(?,?,'TOSS','READY',?)
                    """, id, id, "customer" + id);
            db.update("""
                    INSERT INTO payment_orders(id,order_id,user_id,command_key,purpose,provider,status,subscription_id,
                       billing_agreement_id,billing_cycle,amount,expires_at,provider_payload)
                    VALUES(?,?,?,?,'SUBSCRIBE','TOSS','IN_PROGRESS',1,?,'MONTHLY',1000,NOW(),'tossBillingClientKeyConfigured=true')
                    """, id, "abandoned" + id, id, "command" + id, id);
        }
        db.update("UPDATE payment_orders SET provider_attempt=1 WHERE id=9");
        db.update("UPDATE payment_orders SET provider_payload='unexpected' WHERE id=10");
        db.update("UPDATE payment_orders SET pg_transaction_id='unexpected' WHERE id=11");
        db.update("UPDATE payment_orders SET status='DONE' WHERE id=12");
        db.update("UPDATE payment_orders SET status='READY', provider_attempt=1 WHERE id=13");
        db.update("""
                INSERT INTO payment_settlements(source,provider,deduplication_key,import_batch_key,order_id,
                    gross_amount,net_settlement_amount,settlement_base_date)
                VALUES('CSV_MANUAL','TOSS','fixture14','fixture','abandoned14',1000,1000,CURDATE())
                """);
        erasure.withdraw(8L, "fixture");
        assertEquals(0, scalar("SELECT COUNT(*) FROM users WHERE id=8"));
        assertEquals(0, scalar("SELECT COUNT(*) FROM payment_orders WHERE id=8"));
        for (long owner : new long[]{9,10,11,12,13,14}) {
            assertEquals(BUSINESS_ERROR.TRIAL_ERASURE_PENDING,
                    assertThrows(BusinessException.class, () -> erasure.withdraw(owner, "fixture")).getErrorCode());
        }
        assertEquals(6, scalar("SELECT COUNT(*) FROM users WHERE id BETWEEN 9 AND 14 AND is_deleted"));
        assertEquals(6, scalar("SELECT COUNT(*) FROM payment_orders WHERE id BETWEEN 9 AND 14"));
        assertEquals(6, erasure.replay(head()).held());
        assertEquals(0, providerCalls);
        // Synthetic resolution only, no provider invocation or assumed reconciliation in application code.
        assertEquals(1, db.update("DELETE FROM payment_settlements WHERE deduplication_key='fixture14'"));
        db.update("UPDATE payment_orders SET status='FAILED',pg_transaction_id=NULL WHERE id BETWEEN 9 AND 14");
        assertTrue(erasure.replay(head()).complete());
        assertEquals(0, scalar("SELECT COUNT(*) FROM users WHERE id BETWEEN 8 AND 14"));
    }

    private void verifyRemoved() throws Exception {
        for (String table : new String[]{"social_accounts","marketing_choices","campaign_recipients","billing_mail_notices",
                "questions","answers","question_attachments","company_certifications","company_certification_documents",
                "company_certification_audit_logs","user_consents","password_reset_tokens","track_downloads",
                "b2_trial_file_cleanup","playlist_tracks"}) assertEquals(0, count(table));
        assertEquals(1, count("licenses"));
        assertEquals(1, count("playlists"));
        assertEquals(1, count("email_verification_tokens"));
        assertEquals(1, count("whitelist_export_items"));
        assertEquals(1, scalar("SELECT COUNT(*) FROM whitelist_export_batches WHERE keyword_filter='retired' AND note IS NULL AND item_count=1"));
        assertFalse(Files.exists(publicRoot.resolve(COVER)));
        assertFalse(Files.exists(privateRoot.resolve(ATTACH)));
        assertFalse(Files.exists(privateRoot.resolve(DOC)));
        preserved();
    }

    private void preserved() throws Exception {
        for (String table : new String[]{"likes", "album_likes"}) {
            assertEquals(1, count(table));
            assertEquals(1, scalar("SELECT COUNT(*) FROM " + table + " WHERE user_id=2"));
        }
        assertEquals(1, scalar("SELECT COUNT(*) FROM users WHERE role='ADMIN' AND id=1"));
        assertEquals(1, scalar("SELECT COUNT(*) FROM users WHERE id=5 AND nickname='other'"));
        assertEquals(1, scalar("SELECT COUNT(*) FROM licenses WHERE user_id=2 AND license_code='paid-proof'"));
        assertEquals(1, scalar("SELECT COUNT(*) FROM user_subscriptions WHERE user_id=2 AND status='ACTIVE'"));
        assertEquals(2, count("tracks"));
        assertEquals(1, count("track_tags"));
        assertEquals(1, count("album_tracks"));
        for (String name : new String[]{SHARED, "tracks/local.wav", "tracks/local.mp3"}) {
            assertEquals("fixture", Files.readString(publicRoot.resolve(name)));
        }
    }

    private void attach() {
        gate.attach(new B2TrialExclusions(ledger, publicRoot, privateRoot));
        gate.verifyStartup();
    }
    private void enroll(long user) {
        db.update("INSERT INTO b2_trial_members(user_id,trial_key,source) VALUES(?,?,'SIGNUP')", user, UUID.randomUUID().toString());
    }
    private void statements(String sql) {
        for (String line : sql.split(";")) if (!line.isBlank()) db.update(line);
    }
    private int scalar(String sql) { return db.queryForObject(sql, Integer.class); }
    private int count(String table) { return scalar("SELECT COUNT(*) FROM " + table); }
    private String head() { return db.queryForObject("SELECT erasure_head FROM b2_trial_control WHERE id=1", String.class); }
}
