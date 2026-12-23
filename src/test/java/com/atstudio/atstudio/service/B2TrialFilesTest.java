package com.atstudio.atstudio.service;

import com.atstudio.atstudio.service.storage.LocalStorageService;
import com.atstudio.atstudio.service.storage.StorageRoot;
import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.io.TempDir;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.jdbc.datasource.DriverManagerDataSource;
import org.springframework.mock.env.MockEnvironment;
import org.springframework.test.util.ReflectionTestUtils;

import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.LinkedHashSet;
import java.util.Set;
import java.util.UUID;

import static com.atstudio.atstudio.service.storage.StorageRoot.PRIVATE;
import static com.atstudio.atstudio.service.storage.StorageRoot.PUBLIC;
import static org.junit.jupiter.api.Assertions.*;

class B2TrialFilesTest {
    @TempDir Path root;
    private final JdbcTemplate db = new JdbcTemplate(new DriverManagerDataSource(
            "jdbc:h2:mem:" + UUID.randomUUID() + ";MODE=MySQL;DB_CLOSE_DELAY=-1"));
    private LocalStorageService storage;
    private B2TrialFiles files;

    @BeforeEach void setup() {
        storage = new LocalStorageService(root.resolve("PUBLIC").toString(), root.resolve("PRIVATE").toString(),
                true, new MockEnvironment());
        ReflectionTestUtils.invokeMethod(storage, "init");
        files = new B2TrialFiles(db, storage);
        db.execute("CREATE TABLE b2_trial_file_cleanup(storage_root VARCHAR, file_key VARCHAR, PRIMARY KEY(storage_root,file_key))");
        db.execute("CREATE TABLE storage_mutations(storage_root VARCHAR, state VARCHAR, new_key VARCHAR, old_key VARCHAR)");
        db.execute("CREATE TABLE playlists(user_id BIGINT, thumbnail VARCHAR)");
        db.execute("CREATE TABLE tracks(audio_file VARCHAR, stream_audio_file VARCHAR, pending_audio_file VARCHAR,"
                + "claimed_audio_file VARCHAR, thumbnail VARCHAR)");
        db.execute("CREATE TABLE albums(thumbnail VARCHAR)");
        db.execute("CREATE TABLE questions(user_id BIGINT, id BIGINT)");
        db.execute("CREATE TABLE question_attachments(question_id BIGINT, file_path VARCHAR)");
        db.execute("CREATE TABLE notice_attachments(file_path VARCHAR)");
        db.execute("CREATE TABLE company_certifications(user_id BIGINT, id BIGINT)");
        db.execute("CREATE TABLE company_certification_documents(certification_id BIGINT, stored_path VARCHAR)");
    }

    @AfterEach void close() {
        db.execute("SHUTDOWN");
    }

    @Test void unresolvedReplacementNeedsCurrentReferenceForRecovery() throws IOException {
        var cover = create(PUBLIC, "playlists/thumbnails", "cover.JPG");
        var previous = create(PUBLIC, "playlists/thumbnails", "old.jpg");
        db.update("INSERT INTO playlists VALUES(3, ?)", cover.key());
        db.update("INSERT INTO storage_mutations VALUES('PUBLIC', 'RETRY', ?, ?)", cover.key(), previous.key());
        assertThrows(IllegalStateException.class, () -> files.collect(3));
        db.update("UPDATE storage_mutations SET state='DONE'");
        assertEquals(Set.of(cover), files.collect(3));
    }

    @Test void queuedFileWaitsForJournalAndRetriesWithoutLosingBytes() throws IOException {
        var attachment = create(PRIVATE, "questions/attachments", "attachment");
        var keys = Set.of(attachment);
        files.enqueue(keys);
        db.update("INSERT INTO storage_mutations VALUES('PRIVATE', 'FAILED', NULL, ?)", attachment.key());
        assertFalse(files.drainOwned(keys));
        assertEquals(1, files.remaining());
        assertEquals("fixture", Files.readString(path(attachment)));
        db.update("UPDATE storage_mutations SET state='DONE'");
        assertTrue(files.drainOwned(keys));
        assertEquals(0, files.remaining());
        assertFalse(Files.exists(path(attachment)));
        assertTrue(files.drainOwned(keys));
    }

    @Test void recheckSharedFilesAtDrainAndRequireAvailableBytes() throws IOException {
        var cover = create(PUBLIC, "playlists/thumbnails", "cover.jpg");
        var inquiry = create(PRIVATE, "questions/attachments", "file.pdf");
        var keys = Set.of(cover, inquiry);
        files.enqueue(keys);
        db.update("INSERT INTO tracks(pending_audio_file) VALUES(?)", cover.key());
        db.update("INSERT INTO notice_attachments VALUES(?)", inquiry.key());
        Files.delete(path(inquiry));
        assertFalse(files.drainOwned(keys));
        assertEquals(1, files.remaining());
        assertEquals("fixture", Files.readString(path(cover)));
        Files.writeString(path(inquiry), "restored");
        assertTrue(files.drainOwned(keys));
        assertEquals(0, files.remaining());
        assertEquals("restored", Files.readString(path(inquiry)));
    }

    @Test void pendingPrivateFileDoesNotBlockFollowingPageOrMissingFileRetry() throws IOException {
        var inquiry = create(PRIVATE, "questions/attachments", "inquiry.pdf");
        var keys = new LinkedHashSet<B2TrialFiles.Entry>();
        keys.add(inquiry);
        for (int i = 0; i < B2TrialFiles.PAGE; i++) {
            keys.add(create(PUBLIC, "playlists/thumbnails", "cover.png"));
        }
        files.enqueue(keys);
        db.update("INSERT INTO storage_mutations VALUES('PRIVATE', 'PREPARED', ?, NULL)", inquiry.key());
        var cursor = files.drainPage(null);
        assertNotNull(cursor);
        assertEquals(2, files.remaining());
        assertNull(files.drainPage(cursor));
        assertEquals(1, files.remaining());
        assertEquals("fixture", Files.readString(path(inquiry)));
        assertEquals(1, keys.stream().filter(item -> Files.exists(path(item))).count());
        db.update("UPDATE storage_mutations SET state='DONE'");
        Files.delete(path(inquiry)); // Recovery already removed the file before the retry.
        assertNull(files.drainPage(null));
        assertEquals(0, files.remaining());
    }

    @Test void generatedKeysAndOwnershipAreCheckedBeforeQueueing() throws IOException {
        var cover = create(PUBLIC, "playlists/thumbnails", "cover.PNG");
        var inquiry = create(PRIVATE, "questions/attachments", "no-extension");
        var doc = create(PRIVATE, "company-docs/3/abc12345", "document.PdF");
        db.update("INSERT INTO playlists VALUES(3, ?)", cover.key());
        db.update("INSERT INTO questions VALUES(3, 1)");
        db.update("INSERT INTO question_attachments VALUES(1, ?)", inquiry.key());
        db.update("INSERT INTO company_certifications VALUES(3, 2)");
        db.update("INSERT INTO company_certification_documents VALUES(2, ?)", doc.key());
        var keys = files.collect(3);
        assertEquals(Set.of(cover, inquiry, doc), keys);
        db.update("UPDATE company_certifications SET user_id=30");
        assertThrows(IllegalStateException.class, () -> files.collect(30));
        db.update("DELETE FROM playlists");
        db.update("DELETE FROM question_attachments");
        db.update("INSERT INTO albums VALUES(?)", cover.key());
        Files.delete(path(cover));
        assertThrows(IllegalStateException.class, () -> files.enqueue(Set.of(cover)));
        Files.writeString(path(cover), "fixture");
        files.enqueue(keys);
        assertEquals(1, files.remaining());
        assertNull(files.drainPage(null));
        assertEquals(0, files.remaining());
        assertEquals("fixture", Files.readString(path(cover)));
        assertEquals("fixture", Files.readString(path(doc)));
        assertFalse(Files.exists(path(inquiry)));
    }

    private B2TrialFiles.Entry create(StorageRoot area, String directory, String name) throws IOException {
        var entry = new B2TrialFiles.Entry(area, storage.generateKey(directory, name));
        Files.createDirectories(path(entry).getParent());
        Files.writeString(path(entry), "fixture");
        return entry;
    }

    private Path path(B2TrialFiles.Entry item) {
        return root.resolve(item.root().name()).resolve(item.key());
    }
}
