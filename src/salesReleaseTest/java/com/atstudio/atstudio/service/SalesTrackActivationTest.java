package com.atstudio.atstudio.service;

import com.atstudio.atstudio.config.JpaConfig;
import com.atstudio.atstudio.dto.track.TrackUpdateRequest;
import com.atstudio.atstudio.entity.Track;
import com.atstudio.atstudio.entity.User;
import com.atstudio.atstudio.entity.enums.AudioProcessingState;
import com.atstudio.atstudio.repository.TrackRepository;
import com.atstudio.atstudio.repository.UserRepository;
import com.atstudio.atstudio.service.audio.AudioAnalysisService;
import com.atstudio.atstudio.service.image.CanonicalImageService;
import com.atstudio.atstudio.service.storage.StorageMutationCoordinator;
import com.atstudio.atstudio.service.storage.StorageRoot;
import com.atstudio.atstudio.service.storage.StorageService;
import com.atstudio.atstudio.support.OrdinaryModeTestConfiguration;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.io.TempDir;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.data.jpa.test.autoconfigure.DataJpaTest;
import org.springframework.boot.jdbc.test.autoconfigure.AutoConfigureTestDatabase;
import org.springframework.context.annotation.Import;
import org.springframework.core.io.ByteArrayResource;
import org.springframework.core.io.FileSystemResource;
import org.springframework.http.HttpStatus;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.test.context.bean.override.mockito.MockitoBean;
import org.springframework.transaction.annotation.Propagation;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.server.ResponseStatusException;

import java.nio.file.Files;
import java.nio.file.Path;

import static org.assertj.core.api.Assertions.assertThat;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.mockito.Mockito.when;

@DataJpaTest(showSql = false, properties = {
        "spring.datasource.url=jdbc:h2:mem:trackActivation;MODE=MySQL",
        "spring.jpa.hibernate.ddl-auto=create-drop", "spring.sql.init.mode=never"
})
@AutoConfigureTestDatabase(replace = AutoConfigureTestDatabase.Replace.NONE)
@Import({OrdinaryModeTestConfiguration.class, JpaConfig.class, TrackService.class, SalesRecordingController.class})
@Transactional(propagation = Propagation.NOT_SUPPORTED)
class SalesTrackActivationTest {
    @Autowired TrackService service;
    @Autowired SalesRecordingController recordings;
    @Autowired TrackRepository tracks;
    @Autowired UserRepository users;
    @Autowired JdbcTemplate jdbc;
    @MockitoBean AudioAnalysisService analysis;
    @MockitoBean CanonicalImageService images;
    @MockitoBean StorageService storage;
    @MockitoBean StorageMutationCoordinator mutations;

    @Test
    void activationNeedsVerifiedStreamAndMatchingRecordingEvenWhenOldStreamExists(@TempDir Path root) throws Exception {
        jdbc.execute("""
                CREATE TABLE sales_recording(track_id BIGINT, audio_generation BIGINT, audio_sha256 CHAR(64),
                    isrc CHAR(12), PRIMARY KEY(track_id,audio_generation))
                """);
        User admin = users.save(User.builder().email("operator@example.invalid").nickname("operator").build());
        String source = "tracks/audio/source.wav";
        String stream = "tracks/audio/stream.mp3";
        var original = new ByteArrayResource(new byte[]{1, 2, 3});
        Path playable = Files.write(root.resolve("stream.mp3"), new byte[]{4, 5, 6});
        when(storage.loadAsResource(StorageRoot.PUBLIC, source)).thenReturn(original);
        when(storage.loadAsResource(StorageRoot.PUBLIC, stream)).thenReturn(new FileSystemResource(playable));
        long id = tracks.saveAndFlush(Track.builder().title("Synthetic").bpm(120).tonality("C").audioFile(source)
                .streamRequired(true).streamAudioFile(stream).audioGeneration(2).user(admin).build()).getId();
        recordings.initializeEditableStreams();
        rejected(id);
        jdbc.update("INSERT INTO sales_recording VALUES(?,1,?,'ZZAAA2600001')", id, SalesLicenseEvidence.sha256(original));
        rejected(id);
        jdbc.update("UPDATE sales_recording SET audio_generation=2, audio_sha256=?", "0".repeat(64));
        rejected(id);
        jdbc.update("UPDATE sales_recording SET audio_sha256=?", SalesLicenseEvidence.sha256(original));
        jdbc.update("INSERT INTO sales_recording VALUES(?,2,?,'ZZAAA2600001')", id + 1, SalesLicenseEvidence.sha256(original));
        rejected(id);
        jdbc.update("DELETE FROM sales_recording WHERE track_id=?", id + 1);
        jdbc.update("INSERT INTO sales_recording VALUES(?,3,?,'ZZAAA2600002')", id, SalesLicenseEvidence.sha256(original));
        rejected(id);
        jdbc.update("DELETE FROM sales_recording WHERE audio_generation=3");
        var registered = jdbc.queryForMap("SELECT * FROM sales_recording");
        long other = tracks.saveAndFlush(Track.builder().title("Other").bpm(120).tonality("C").audioFile("other.wav")
                .isActive(true).user(admin).build()).getId();
        status(id, true);
        assertThat(recordings.separateStream(Long.toString(id))).isTrue();
        assertThat(recordings.catalogReady()).isFalse();
        status(other, false);
        assertThat(recordings.catalogReady()).isTrue();
        status(id, false);
        assertThat(recordings.separateStream(Long.toString(id))).isFalse();
        status(id, true);
        assertThat(recordings.catalogReady()).isTrue();

        jdbc.execute("""
                CREATE TABLE sales_license_period(track_id BIGINT,audio_generation BIGINT,audio_sha256 CHAR(64),
                    isrc CHAR(12),license_id BIGINT,license_code VARCHAR(50),user_id BIGINT)
                """);
        jdbc.update("INSERT INTO sales_license_period(track_id,audio_generation,audio_sha256,isrc) SELECT * FROM sales_recording");
        jdbc.update("UPDATE tracks SET audio_processing_state='PROCESSING',pending_audio_file='pending.wav',"
                + "audio_claim_token='old',claimed_audio_file='pending.wav',audio_generation=3 WHERE id=?", id);
        assertThat(recordings.canActivate(id)).isFalse();
        status(id, false);
        Track cancelled = tracks.findById(id).orElseThrow();
        assertThat(cancelled.isStreamReady()).isTrue();
        assertThat(cancelled.getAudioProcessingState()).isEqualTo(AudioProcessingState.CANCELLED);
        assertThat(cancelled.getPendingAudioFile()).isNull();
        assertThat(cancelled.getAudioGeneration()).isEqualTo(4);
        rejected(id);
        jdbc.update("UPDATE tracks SET audio_claim_token=NULL,claimed_audio_file=NULL WHERE id=?", id);
        jdbc.update("UPDATE sales_license_period SET audio_generation=1");
        rejected(id);
        jdbc.update("UPDATE sales_license_period SET audio_generation=2");
        var date = Files.getLastModifiedTime(playable);
        Files.write(playable,new byte[]{7,8,9});
        Files.setLastModifiedTime(playable,date);
        rejected(id);
        Files.write(playable,new byte[]{4,5,6});
        Files.setLastModifiedTime(playable,date);
        when(storage.loadAsResource(StorageRoot.PUBLIC, source)).thenReturn(new ByteArrayResource(new byte[]{7}));
        rejected(id);
        var stillCancelled = tracks.findById(id).orElseThrow();
        assertThat(stillCancelled.getAudioProcessingState()).isEqualTo(AudioProcessingState.CANCELLED);
        assertThat(stillCancelled.getAudioGeneration()).isEqualTo(4);
        when(storage.loadAsResource(StorageRoot.PUBLIC, source)).thenReturn(original);
        var mixed = new TrackUpdateRequest();
        mixed.setIsActive(true);
        mixed.setTitle("Stale title");
        assertThrows(ResponseStatusException.class, () -> service.updateTrack(id, mixed, null, null));
        status(id, true);
        var restored = tracks.findById(id).orElseThrow();
        assertThat(restored.getTitle()).isEqualTo("Synthetic");
        assertThat(restored.getAudioProcessingState()).isEqualTo(AudioProcessingState.READY);
        assertThat(restored.getAudioGeneration()).isEqualTo(2);
        assertThat(restored.getAudioFile()).isEqualTo(source);
        assertThat(restored.getStreamAudioFile()).isEqualTo(stream);
        assertThat(restored.getPendingAudioFile()).isNull();
        assertThat(restored.ownsAudioClaim(3,"old")).isFalse();
        restored.enqueueAudio("other.wav",false);
        restored.claimAudio("new");
        assertThat(restored.ownsAudioClaim(3,"old")).isFalse();
        assertThat(recordings.catalogReady()).isTrue();
        assertThat(recordings.separateStream(Long.toString(id))).isTrue();
        assertThat(jdbc.queryForMap("SELECT * FROM sales_recording")).isEqualTo(registered);
        assertThat(jdbc.queryForMap("SELECT track_id,audio_generation,audio_sha256,isrc FROM sales_license_period"))
                .isEqualTo(registered);
        long initial = tracks.saveAndFlush(Track.builder().title("No prior").bpm(120).tonality("C")
                .audioFile(source).streamAudioFile(stream).audioProcessingState(AudioProcessingState.CANCELLED)
                .audioGeneration(2).user(admin).build()).getId();
        rejected(initial);
        jdbc.update("UPDATE tracks SET audio_processing_state='PENDING',pending_audio_file='next.wav',audio_generation=3 WHERE id=?", id);
        status(id, false);
        when(storage.loadAsResource(StorageRoot.PUBLIC, "other.wav")).thenReturn(original);
        recordings.initializeEditableStreams();
        rejected(id);
    }

    private void status(long id, boolean active) {
        var request = new TrackUpdateRequest();
        request.setIsActive(active);
        assertThat(service.updateTrack(id, request, null, null).isActive()).isEqualTo(active);
    }

    private void rejected(long id) {
        var error = assertThrows(ResponseStatusException.class, () -> status(id, true));
        assertThat(error.getStatusCode()).isEqualTo(HttpStatus.CONFLICT);
        assertThat(tracks.findById(id).orElseThrow().isActive()).isFalse();
    }
}
