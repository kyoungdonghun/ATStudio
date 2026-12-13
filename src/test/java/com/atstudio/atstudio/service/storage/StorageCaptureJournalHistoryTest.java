package com.atstudio.atstudio.service.storage;

import com.atstudio.atstudio.repository.AlbumRepository;
import com.atstudio.atstudio.repository.CompanyCertificationDocumentRepository;
import com.atstudio.atstudio.repository.NoticeAttachmentRepository;
import com.atstudio.atstudio.repository.PlaylistRepository;
import com.atstudio.atstudio.repository.QuestionAttachmentRepository;
import com.atstudio.atstudio.repository.StorageMutationRepository;
import com.atstudio.atstudio.repository.TrackRepository;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.data.jpa.test.autoconfigure.DataJpaTest;
import org.springframework.jdbc.core.JdbcTemplate;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.when;

@DataJpaTest(showSql = false, properties = {"spring.jpa.hibernate.ddl-auto=create-drop", "spring.sql.init.mode=never"})
class StorageCaptureJournalHistoryTest {
    private static final String COLUMNS = "operation_id, domain, mutation_type, storage_root, old_key, state, attempt_count, created_at, updated_at";
    @Autowired JdbcTemplate db;
    @Autowired TrackRepository tracks;
    @Autowired AlbumRepository albums;
    @Autowired PlaylistRepository playlists;
    @Autowired CompanyCertificationDocumentRepository documents;
    @Autowired NoticeAttachmentRepository notices;
    @Autowired QuestionAttachmentRepository questions;
    @Autowired StorageMutationRepository mutations;

    private StorageCaptureReferences source() {
        StorageContinuityGuard guard = mock(StorageContinuityGuard.class);
        when(guard.retainedMode()).thenReturn("FROZEN");
        when(guard.retainedCaptureId()).thenReturn("test-capture");
        return new StorageCaptureReferences(guard, mock(StorageService.class), tracks, albums, playlists,
                documents, notices, questions, mutations);
    }

    private void insert(String state, String key) {
        db.update("INSERT INTO storage_mutations (" + COLUMNS + ") " +
                "VALUES ('00000000-0000-0000-0000-000000000001', 'TRACK', 'DELETE', 'PUBLIC', ?, ?, 0, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)", key, state);
    }

    // Portable set-based fixture; this test runs in its own rolled-back transaction.
    private void insertCopies(String state, String key, int total) {
        insert(state, key);
        for (int rows = 1; rows < total;) {
            int batch = Math.min(rows, total - rows);
            assertThat(db.update("INSERT INTO storage_mutations (" + COLUMNS + ") SELECT " + COLUMNS +
                    " FROM storage_mutations WHERE state = ? AND old_key = ? LIMIT " + batch, state, key)).isEqualTo(batch);
            rows += batch;
        }
    }

    @Test
    void completedHistoryDoesNotHideNewerUnfinishedWorkAcrossPages() {
        insertCopies("DONE", "tracks/history.wav", 100_001);
        insertCopies("PREPARED", "tracks/shared.wav", 500);
        insert("FAILED", "tracks/failed.wav");
        insert("COMMITTED", "tracks/committed.wav");
        insert("ROLLBACK_CLEANUP", "tracks/rollback.wav");
        insert("AFTER_COMMIT_DELETE", "tracks/delete.wav");
        insert("RETRY", "tracks/retry.wav");

        assertThat(source().snapshot()).extracting(CaptureReferenceSource.Reference::key)
                .containsExactly("tracks/committed.wav", "tracks/delete.wav", "tracks/failed.wav",
                        "tracks/retry.wav", "tracks/rollback.wav", "tracks/shared.wav");
        assertThat(db.queryForObject("SELECT COUNT(*) FROM storage_mutations WHERE state='DONE'", Integer.class))
                .isEqualTo(100_001);
    }

    @Test
    void actualUnfinishedRowsOverTheLimitStillRejectCapture() {
        insertCopies("FAILED", "tracks/failed.wav", 100_001);
        assertThatThrownBy(() -> source().snapshot()).isInstanceOf(IllegalStateException.class)
                .hasMessage("Capture table limit exceeded");
    }
}
