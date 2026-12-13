package com.atstudio.atstudio.service;

import com.atstudio.atstudio.service.storage.StorageRoot;
import com.atstudio.atstudio.service.storage.StorageService;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.io.TempDir;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.jdbc.datasource.DataSourceTransactionManager;
import org.springframework.jdbc.datasource.DriverManagerDataSource;

import java.nio.file.Files;
import java.nio.file.Path;
import java.util.UUID;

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

    @Test void evenARollbackFollowingTheDurableAppendStopsNewWork() throws Exception {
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
        assertThrows(org.springframework.dao.DataIntegrityViolationException.class, () -> service.withdraw(1L, "fixture"));
        assertEquals(B2TrialExclusions.EMPTY, jdbc.queryForObject("SELECT erasure_head FROM b2_trial_control", String.class));
        assertNotEquals(B2TrialExclusions.EMPTY, gate.authority().read().head());
        assertFalse(gate.allowed(1L));
        gate.run(() -> fail("No dispatch after a rolled back exclusion"));
        assertThrows(IllegalStateException.class, gate::verifyStartup);
        verifyNoInteractions(storage, cleanup);
        jdbc.execute("SHUTDOWN");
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
