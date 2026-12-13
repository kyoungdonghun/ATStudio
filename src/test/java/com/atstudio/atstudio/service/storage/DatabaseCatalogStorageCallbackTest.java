package com.atstudio.atstudio.service.storage;

import com.atstudio.atstudio.config.JpaConfig;
import com.atstudio.atstudio.config.ListeningCatalogWriteConfiguration;
import com.atstudio.atstudio.config.ListeningProperties;
import com.atstudio.atstudio.config.StorageReferenceAdmissionConfiguration;
import com.atstudio.atstudio.entity.SiteSetting;
import com.atstudio.atstudio.entity.StorageMutation;
import com.atstudio.atstudio.entity.Track;
import com.atstudio.atstudio.entity.User;
import com.atstudio.atstudio.entity.enums.UserRole;
import com.atstudio.atstudio.repository.SiteSettingRepository;
import com.atstudio.atstudio.repository.StorageMutationRepository;
import com.atstudio.atstudio.repository.TrackRepository;
import com.atstudio.atstudio.repository.UserRepository;
import com.atstudio.atstudio.service.AdminOperationAuditService;
import com.atstudio.atstudio.service.ListeningCatalogService;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.io.TempDir;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.EnumSource;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.data.jpa.test.autoconfigure.DataJpaTest;
import org.springframework.boot.test.context.TestConfiguration;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Import;
import org.springframework.mock.web.MockMultipartFile;
import org.springframework.transaction.annotation.Propagation;
import org.springframework.transaction.annotation.Transactional;

import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.time.LocalDateTime;
import java.util.UUID;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;

@DataJpaTest(showSql = false, properties = {"spring.jpa.hibernate.ddl-auto=create-drop","spring.sql.init.mode=never",
        "app.storage.recovery.stale-seconds=0"})
@Import({JpaConfig.class, ListeningCatalogWriteConfiguration.class, StorageReferenceAdmissionConfiguration.class,
        ListeningCatalogService.class, AdminOperationAuditService.class, StorageMutationCoordinator.class,
        StorageMutationJournalService.class, StorageMutationRecoveryService.class, StorageCleanupService.class, StorageReferenceChecker.class,
        DatabaseCatalogStorageCallbackTest.Fixtures.class})
@Transactional(propagation = Propagation.NOT_SUPPORTED)
class DatabaseCatalogStorageCallbackTest {
    @TempDir static Path root;
    @Autowired Writer writer;
    @Autowired StorageMutationRepository journal;
    @Autowired SiteSettingRepository settings;
    @Autowired StorageService storage;
    @Autowired TrackRepository tracks;
    @Autowired UserRepository users;
    @Autowired StorageMutationRecoveryService recovery;

    @BeforeEach void seedCatalog() {
        if (settings.findBySettingKey("listening.catalog.v1").isEmpty()) {
            settings.save(new SiteSetting("listening.catalog.v1", "{\"revision\":0,\"trackIds\":[]}"));
        }
        journal.deleteAll();
        tracks.deleteAllInBatch();
        users.deleteAllInBatch();
    }

    @Test void commitFinishesCreateInAnIndependentTransaction() {
        String key = writer.store(false);
        assertThat(journal.findAll()).extracting(StorageMutation::getState).containsExactly(StorageMutationState.DONE);
        assertThat(storage.exists(StorageRoot.PUBLIC, key)).isTrue();
    }

    @Test void rollbackFinishesCleanupInAnIndependentTransaction() {
        assertThatThrownBy(() -> writer.store(true)).hasMessage("fixture rollback");
        assertThat(journal.findAll()).singleElement().satisfies(row -> {
            assertThat(row.getState()).isEqualTo(StorageMutationState.DONE);
            assertThat(storage.exists(StorageRoot.PUBLIC, row.getNewKey())).isFalse();
        });
    }

    @Test void deleteAfterCommitRetainsBothReferencedAudioFiles() {
        String original = writer.store(false);
        String stream = writer.store(false);
        User user = users.save(User.builder().email("fixture@example.test").nickname("fixture").role(UserRole.USER).build());
        Track track = Track.builder().title("test").tonality("C").audioFile(original)
                .streamAudioFile(stream).user(user).build();
        tracks.save(track);
        writer.retire(original, stream);
        assertThat(journal.findAll()).hasSize(4).allMatch(row -> row.getState() == StorageMutationState.DONE);
        assertThat(storage.exists(StorageRoot.PUBLIC, original)).isTrue();
        assertThat(storage.exists(StorageRoot.PUBLIC, stream)).isTrue();
    }

    @ParameterizedTest @EnumSource(StorageMutationType.class)
    void missingReferencedFileRequiresRecoveryAndPreservesPreviousBytes(StorageMutationType type) throws IOException {
        String previous = writer.store(false);
        String missing = "tracks/audio/" + UUID.randomUUID() + ".wav";
        User user = users.save(User.builder().email(UUID.randomUUID() + "@example.test").nickname("fixture").role(UserRole.USER).build());
        tracks.save(Track.builder().title("registered but unavailable").tonality("C").audioFile(missing).user(user).build());
        var row = journal.saveAndFlush(StorageMutation.prepared(UUID.randomUUID().toString(), StorageDomain.TRACK, type,
                StorageRoot.PUBLIC, type == StorageMutationType.DELETE ? null : missing,
                type == StorageMutationType.DELETE ? missing : type == StorageMutationType.REPLACE ? previous : null));

        assertThat(recovery.recoverBatch().claimed()).isOne();
        assertThat(storage.exists(StorageRoot.PUBLIC, previous)).as("last available media").isTrue();
        var remaining = journal.findById(row.getId()).orElseThrow();
        assertThat(remaining.getState()).isEqualTo(StorageMutationState.RETRY);
        assertThat(remaining.getReasonCode()).isEqualTo("REFERENCED_MEDIA_UNAVAILABLE");
        assertThat(recovery.recoverBatch().claimed()).isZero();

        byte[] restored = {7, 8, 9};
        Files.write(root.resolve("public").resolve(missing), restored);
        makeRetryDue(remaining);
        assertThat(recovery.recoverBatch().claimed()).isOne();
        assertThat(journal.findById(row.getId()).orElseThrow().getState()).isEqualTo(StorageMutationState.DONE);
        assertThat(Files.readAllBytes(root.resolve("public").resolve(missing))).containsExactly(restored);
        assertThat(storage.exists(StorageRoot.PUBLIC, previous)).isEqualTo(type != StorageMutationType.REPLACE);
        assertThat(recovery.recoverBatch().claimed()).isZero();
    }

    @Test void missingReferencedOriginalKeepsUnattachedReplacementForReconciliation() {
        String newer = writer.store(false);
        String missing = "tracks/audio/missing-old.wav";
        User user = users.save(User.builder().email("replace@example.test").nickname("fixture").role(UserRole.USER).build());
        tracks.save(Track.builder().title("original").tonality("C").audioFile(missing).user(user).build());
        var row = journal.saveAndFlush(StorageMutation.prepared(UUID.randomUUID().toString(), StorageDomain.TRACK,
                StorageMutationType.REPLACE, StorageRoot.PUBLIC, newer, missing));
        assertThat(recovery.recoverBatch().claimed()).isOne();
        assertThat(storage.exists(StorageRoot.PUBLIC, newer)).isTrue();
        for (int attempt = 2; attempt <= 8; attempt++) {
            makeRetryDue(journal.findById(row.getId()).orElseThrow());
            assertThat(recovery.recoverBatch().retried()).isOne();
        }
        StorageMutation exhausted = journal.findById(row.getId()).orElseThrow();
        assertThat(exhausted.getState()).isEqualTo(StorageMutationState.FAILED);
        assertThat(exhausted.getAttemptCount()).isEqualTo(8);
        assertThat(exhausted.getReasonCode()).isEqualTo("REFERENCED_MEDIA_UNAVAILABLE");
        assertThat(recovery.recoverBatch().claimed()).isZero();
        assertThat(storage.exists(StorageRoot.PUBLIC, newer)).isTrue();
    }

    private void makeRetryDue(StorageMutation row) {
        assertThat(row.getState()).isEqualTo(StorageMutationState.RETRY);
        row.scheduleRetry(row.getReasonCode(), LocalDateTime.now().minusSeconds(1), false);
        journal.saveAndFlush(row);
    }

    @Test void replacementDisappearingBeforeCommitDoesNotDiscardPreviousCopy() {
        String previous = writer.store(false);
        User user = users.save(User.builder().email("old@example.test").nickname("old").role(UserRole.USER).build());
        Track track = tracks.save(Track.builder().title("original").tonality("C").audioFile(previous).user(user).build());
        writer.replaceAndLoseNewFile(track.getId(), previous);
        assertThat(storage.exists(StorageRoot.PUBLIC, previous)).isTrue();
        assertThat(journal.findAll()).filteredOn(row -> row.getMutationType()==StorageMutationType.REPLACE)
                .singleElement().satisfies(row -> assertThat(row.getState()).isEqualTo(StorageMutationState.RETRY));
    }

    static class Writer {
        private final StorageMutationCoordinator mutations;
        private final TrackRepository tracks;
        private final StorageService storage;
        Writer(StorageMutationCoordinator mutations, TrackRepository tracks, StorageService storage) {
            this.mutations = mutations;
            this.tracks = tracks;
            this.storage = storage;
        }

        @StorageReferenceMutation @Transactional
        public String store(boolean rollback) {
            String key = mutations.store(StorageDomain.TRACK, StorageRoot.PUBLIC,
                    new MockMultipartFile("audio", "synthetic.wav", "audio/wav", new byte[]{1,2,3}), "tracks/audio");
            if (rollback) throw new IllegalStateException("fixture rollback");
            return key;
        }

        @StorageReferenceMutation @Transactional
        public void retire(String original, String stream) {
            mutations.deleteAfterCommit(StorageDomain.TRACK, StorageRoot.PUBLIC, java.util.List.of(original, stream));
        }

        @StorageReferenceMutation @Transactional
        public void replaceAndLoseNewFile(long id, String old) {
            String key = mutations.replace(StorageDomain.TRACK, StorageRoot.PUBLIC,
                    new MockMultipartFile("audio", "next.wav", "audio/wav", new byte[]{4,5,6}), "tracks/audio", old);
            tracks.findById(id).orElseThrow().useDirectAudio(key, 1, "[0]");
            // Simulate physical loss between promotion and database commit.
            storage.delete(StorageRoot.PUBLIC, key);
        }
    }

    @TestConfiguration(proxyBeanMethods = false)
    static class Fixtures {
        @Bean ListeningProperties listeningProperties() {
            var properties = new ListeningProperties();
            properties.setEnabled(true);
            properties.setCatalogSource(ListeningProperties.CatalogSource.DATABASE);
            return properties;
        }
        @Bean StorageContinuityGuard guard() { return new StorageContinuityGuard(root.resolve("continuity").toString()); }
        @Bean LocalStorageService storage() {
            return new LocalStorageService(root.resolve("public").toString(), root.resolve("private").toString());
        }
        @Bean Writer writer(StorageMutationCoordinator mutations, TrackRepository tracks, StorageService storage) {
            return new Writer(mutations, tracks, storage);
        }
    }
}
