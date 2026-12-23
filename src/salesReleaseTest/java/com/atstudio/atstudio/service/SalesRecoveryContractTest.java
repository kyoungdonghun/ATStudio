package com.atstudio.atstudio.service;

import com.atstudio.atstudio.config.JpaConfig;
import com.atstudio.atstudio.dto.track.TrackUpdateRequest;
import com.atstudio.atstudio.entity.License;
import com.atstudio.atstudio.entity.Track;
import com.atstudio.atstudio.entity.User;
import com.atstudio.atstudio.entity.enums.AudioProcessingState;
import com.atstudio.atstudio.repository.LicenseRepository;
import com.atstudio.atstudio.repository.TrackRepository;
import com.atstudio.atstudio.repository.UserRepository;
import com.atstudio.atstudio.service.audio.AudioAnalysisService;
import com.atstudio.atstudio.service.audio.TrackAudioProcessingTransactions;
import com.atstudio.atstudio.service.image.CanonicalImageService;
import com.atstudio.atstudio.service.storage.LocalStorageService;
import com.atstudio.atstudio.service.storage.StorageMutationCoordinator;
import com.atstudio.atstudio.support.OrdinaryModeTestConfiguration;
import org.junit.jupiter.api.BeforeAll;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.io.TempDir;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.ValueSource;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.data.jpa.test.autoconfigure.DataJpaTest;
import org.springframework.boot.jdbc.test.autoconfigure.AutoConfigureTestDatabase;
import org.springframework.context.annotation.Import;
import org.springframework.core.io.FileSystemResource;
import org.springframework.http.HttpStatus;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.jdbc.datasource.init.ResourceDatabasePopulator;
import org.springframework.test.context.DynamicPropertyRegistry;
import org.springframework.test.context.DynamicPropertySource;
import org.springframework.test.context.bean.override.mockito.MockitoBean;
import org.springframework.transaction.annotation.Propagation;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.server.ResponseStatusException;

import javax.sql.DataSource;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.UUID;

import static org.assertj.core.api.Assertions.assertThat;
import static org.junit.jupiter.api.Assertions.assertThrows;

/** Exercise the real file adapter, sales schema and worker callbacks within an H2 service slice. */
@DataJpaTest(showSql = false, properties = {
        "spring.datasource.url=jdbc:h2:mem:salesRecovery;MODE=MySQL",
        "spring.jpa.hibernate.ddl-auto=create-drop", "spring.sql.init.mode=never"
})
@AutoConfigureTestDatabase(replace = AutoConfigureTestDatabase.Replace.NONE)
@Import({OrdinaryModeTestConfiguration.class, JpaConfig.class, LocalStorageService.class,
        TrackService.class, SalesRecordingController.class, TrackAudioProcessingTransactions.class})
@Transactional(propagation = Propagation.NOT_SUPPORTED)
class SalesRecoveryContractTest {
    @TempDir static Path root;
    @Autowired TrackService service;
    @Autowired SalesRecordingController recordings;
    @Autowired TrackAudioProcessingTransactions worker;
    @Autowired TrackRepository tracks;
    @Autowired UserRepository users;
    @Autowired LicenseRepository licenses;
    @Autowired JdbcTemplate db;
    @MockitoBean AudioAnalysisService analysis;
    @MockitoBean CanonicalImageService images;
    @MockitoBean StorageMutationCoordinator mutations;
    private Track track;
    private User owner;
    private String code;
    private String digest;
    private Path original;
    private Path stream;

    @DynamicPropertySource
    static void paths(DynamicPropertyRegistry registry) {
        registry.add("app.storage.public-path", () -> root.resolve("public").toString());
        registry.add("app.storage.private-path", () -> root.resolve("private").toString());
    }

    @BeforeAll
    static void schema(@Autowired DataSource source) throws Exception {
        try (var connection = source.getConnection()) {
            assertThat(connection.getMetaData().getURL()).startsWith("jdbc:h2:mem:");
        }
        new ResourceDatabasePopulator(
                new FileSystemResource("src/salesCandidate/resources/sales-order-evidence.sql"),
                new FileSystemResource("src/salesCandidate/resources/sales-refund.sql"),
                new FileSystemResource("src/salesCandidate/resources/sales-license-evidence.sql")).execute(source);
    }

    @BeforeEach
    void cancelledReplacement() throws Exception {
        String name = UUID.randomUUID().toString();
        String key = "tracks/audio/" + name;
        Path audio = Files.createDirectories(root.resolve("public/tracks/audio"));
        original = Files.write(audio.resolve(name + ".wav"), new byte[]{1, 2, 3});
        stream = Files.write(audio.resolve(name + ".mp3"), new byte[]{7, 8, 9});
        owner = users.save(User.builder().email(name + "@example.invalid").nickname(name.substring(0, 8)).build());
        track = tracks.saveAndFlush(Track.builder().title("Existing").bpm(120).tonality("C").audioFile(key + ".wav")
                .streamRequired(true).streamAudioFile(key + ".mp3").audioGeneration(2).user(owner).isActive(true).build());
        digest = SalesLicenseEvidence.sha256(new FileSystemResource(original));
        code = "ZZAAA%07d".formatted(track.getId());
        db.update("INSERT INTO sales_recording VALUES (?,2,?,?)", track.getId(), digest, code);
        recordings.initializeEditableStreams();
        startReplacement();
        activate(false);
        assertCancelled();
    }

    private void startReplacement() {
        db.update("UPDATE tracks SET pending_audio_file=?,audio_processing_state='PENDING',audio_generation=3 WHERE id=?",
                "tracks/audio/" + UUID.randomUUID() + ".wav", track.getId());
    }

    private void activate(boolean active) {
        var edit = new TrackUpdateRequest();
        edit.setIsActive(active);
        assertThat(service.updateTrack(track.getId(), edit, null, null).isActive()).isEqualTo(active);
    }

    private void assertCancelled() {
        Track actual = tracks.findById(track.getId()).orElseThrow();
        assertThat(actual.isActive()).isFalse();
        assertThat(actual.getAudioProcessingState()).isEqualTo(AudioProcessingState.CANCELLED);
        assertThat(actual.getAudioGeneration()).isEqualTo(4);
        assertThat(actual.getAudioFile()).isEqualTo(track.getAudioFile());
        assertThat(actual.getStreamAudioFile()).isEqualTo(track.getStreamAudioFile());
    }

    private void conflict() {
        var failure = assertThrows(ResponseStatusException.class, () -> activate(true));
        assertThat(failure.getStatusCode()).isEqualTo(HttpStatus.CONFLICT);
        assertCancelled();
    }

    @ParameterizedTest
    @ValueSource(booleans = {true, false})
    void missingFileLeavesCancelledRecordingIntact(boolean missingOriginal) throws Exception {
        Path file = missingOriginal ? original : stream;
        Path held = file.resolveSibling(file.getFileName() + ".held");
        Files.move(file, held);
        try {
            conflict();
        } finally {
            Files.move(held, file);
        }
    }

    @Test
    void registrationMustStillIdentifyTheOriginal() {
        db.update("UPDATE sales_recording SET audio_sha256=? WHERE track_id=?", "0".repeat(64), track.getId());
        conflict();
        db.update("UPDATE sales_recording SET audio_sha256=?,audio_generation=3 WHERE track_id=?", digest, track.getId());
        conflict();
        db.update("UPDATE sales_recording SET audio_generation=2,isrc='INVALID' WHERE track_id=?", track.getId());
        conflict();
        db.update("UPDATE sales_recording SET isrc=? WHERE track_id=?", code, track.getId());
        activate(true);
        assertThat(recordings.separateStream(track.getId().toString())).isTrue();
    }

    @Test
    void survivingLicenseNeedsItsOwnPeriod() {
        var issued = licenses.saveAndFlush(License.builder().user(owner).track(track)
                .licenseCode(UUID.randomUUID().toString()).build());
        conflict();
        db.update("""
                INSERT INTO sales_license_period(license_id,license_code,user_id,track_id,order_id,plan_name,
                  user_type,rights_scope,rights_version,terms_version,starts_on,ends_on,title,isrc,
                  audio_generation,audio_sha256,recorded_at,last_delivery_at)
                VALUES(?,?,?,?,'order','STANDARD','INDIVIDUAL','scope','1','1',CURRENT_DATE,CURRENT_DATE,
                  'Existing',?,2,?,CURRENT_TIMESTAMP,CURRENT_TIMESTAMP)
                """, issued.getId(), "other", owner.getId(), track.getId(), code, digest);
        conflict();
        db.update("UPDATE sales_license_period SET license_code=? WHERE license_id=?",
                issued.getLicenseCode(), issued.getId());
        db.update("UPDATE sales_license_period SET user_id=? WHERE license_id=?", owner.getId() + 1, issued.getId());
        conflict();
        db.update("UPDATE sales_license_period SET user_id=? WHERE license_id=?", owner.getId(), issued.getId());
        var period = db.queryForMap("SELECT * FROM sales_license_period WHERE license_id=?", issued.getId());
        activate(true);
        assertThat(db.queryForMap("SELECT * FROM sales_license_period WHERE license_id=?", issued.getId())).isEqualTo(period);
    }

    @Test
    void lateWorkerCannotPublishOrReleaseANewerClaim() {
        activate(true); // no issued license
        startReplacement();
        var first = worker.claimNext();
        assertThat(first.trackId()).isEqualTo(track.getId());
        activate(false);
        conflict();
        assertThat(worker.complete(first, null, null)).isFalse();
        activate(true);
        startReplacement();
        var second = worker.claimNext();
        assertThat(second.generation()).isEqualTo(first.generation());
        assertThat(second.token()).isNotEqualTo(first.token());
        assertThat(worker.complete(first, null, null)).isFalse();
        var current = tracks.findById(track.getId()).orElseThrow();
        assertThat(current.ownsAudioClaim(second.generation(), second.token())).isTrue();
        assertThat(current.getAudioFile()).isEqualTo(track.getAudioFile());
        assertThat(current.getStreamAudioFile()).isEqualTo(track.getStreamAudioFile());
        activate(false);
        assertThat(worker.complete(second, null, null)).isFalse();
        activate(true);
        assertThat(recordings.separateStream(track.getId().toString())).isTrue();
    }
}
