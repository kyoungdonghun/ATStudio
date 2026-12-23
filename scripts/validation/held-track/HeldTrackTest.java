package com.atstudio.atstudio.security;

import com.atstudio.atstudio.entity.*;
import com.atstudio.atstudio.entity.enums.*;
import com.atstudio.atstudio.repository.*;
import com.atstudio.atstudio.dto.track.TrackUpdateRequest;
import com.atstudio.atstudio.service.TrackService;
import com.atstudio.atstudio.service.mail.AuthenticatedBillingRelay;
import com.atstudio.atstudio.service.mail.NcpMailTransport;
import com.atstudio.atstudio.service.payment.provider.recurring.TossBillingProvider;
import org.junit.jupiter.api.Timeout;
import org.junit.jupiter.api.io.TempDir;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.mail.javamail.JavaMailSender;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.test.annotation.DirtiesContext;
import org.springframework.test.context.DynamicPropertyRegistry;
import org.springframework.test.context.DynamicPropertySource;
import org.springframework.test.context.bean.override.convention.TestBean;
import org.springframework.test.context.bean.override.mockito.MockitoBean;

import java.io.*;
import com.atstudio.atstudio.service.audio.*;
import com.atstudio.atstudio.service.storage.*;
import java.nio.charset.StandardCharsets;
import java.nio.file.Path;
import java.util.*;
import java.util.concurrent.TimeUnit;

import static org.assertj.core.api.Assertions.assertThat;
import static org.mockito.Mockito.*;

/** A real HTTP server and database. Only outbound delivery and payment transports are inert. */
@SpringBootTest(webEnvironment = SpringBootTest.WebEnvironment.RANDOM_PORT, properties = {
        "server.address=127.0.0.1", "server.ssl.enabled=false",
        "spring.datasource.url=jdbc:h2:mem:heldTrack;MODE=MySQL",
        "spring.jpa.hibernate.ddl-auto=create-drop", "spring.sql.init.mode=never",
        "spring.config.location=classpath:/application.yml",
        "app.listening.enabled=false", "app.bootstrap.test-users.enabled=false",
        "app.background-tasks.enabled=false", "app.audio.worker-enabled=false",
        "app.mail.transport=ncp", "app.mail.base-url=http://127.0.0.1:19460",
        "cors.allowed-origins=http://127.0.0.1:19460",
        "app.consent.policy.bind-at-signup=true", "app.consent.policy.terms-of-service-text=Local terms",
        "app.consent.policy.privacy-collection-and-use-text=Local privacy",
        "app.consent.policy.marketing-text=Local marketing", "logging.level.root=WARN"
})
@DirtiesContext(classMode = DirtiesContext.ClassMode.AFTER_EACH_TEST_METHOD)
class HeldTrackTest {
    @TempDir static Path storage;

    @DynamicPropertySource
    static void paths(DynamicPropertyRegistry properties) {
        properties.add("app.storage.public-path", () -> storage.resolve("public").toString());
        properties.add("app.storage.private-path", () -> storage.resolve("private").toString());
    }

    @Autowired UserRepository users;
    @Autowired JdbcTemplate jdbc;
    @Autowired PasswordEncoder encoder;
    @Value("${local.server.port}") int port;
    @MockitoBean NcpMailTransport mail;
    @MockitoBean JavaMailSender smtp;
    @MockitoBean AuthenticatedBillingRelay relay;
    @TestBean TossBillingProvider toss;

    static TossBillingProvider toss() {
        var provider = mock(TossBillingProvider.class);
        when(provider.getProviderType()).thenReturn(PaymentProviderType.TOSS);
        return provider;
    }

    private final String password = "Fixture9!" + UUID.randomUUID().toString().substring(0, 11);
    private User member;
    private User admin;

    private User account(String name, UserRole role, UserType type) {
        return users.saveAndFlush(User.builder().nickname(name).role(role).userType(type)
                .email(name + "@example.invalid").isVerified(true).password(encoder.encode(password)).build());
    }


    @Autowired TrackAudioProcessingTransactions transactions;
    @Autowired StorageService files;
    @Autowired StorageMutationCoordinator mutations;
    @Autowired AudioAnalysisService analysis;
    @Autowired TrackRepository tracks;
    @Autowired TrackService service;

    private void finishObsoleteReplacement(TrackAudioProcessingTransactions.Claim claim) throws IOException {
        var input = files.loadAsResource(StorageRoot.PUBLIC, claim.sourceKey());
        var source = analysis.analyze("replacement.wav", input);
        var path = input.getFile().toPath();
        var encoder = new FfmpegAudioEncoder(Objects.requireNonNull(System.getenv("HELD_FFMPEG")), 20);
        try (var output = mutations.generate(StorageDomain.TRACK, StorageRoot.PUBLIC, "tracks/audio",
                "stream.mp3", target -> encoder.encode(path, target, source))) {
            assertThat(transactions.complete(claim, output, source)).isFalse();
        }
        assertThat(transactions.claimNext()).isNull();
    }

    private void runWorker(String exe) {
        var worker = new TrackAudioProcessingWorker(transactions, files, mutations, analysis, new FfmpegAudioEncoder(exe, 20));
        try {
            worker.start();
            worker.processNext();
        } finally {
            worker.stop();
        }
    }

    private void seedLinks() {
        jdbc.update("insert into albums(title,created_by,is_active,like_count,created_at,updated_at) values('album',?,true,0,now(),now())", admin.getId());
        jdbc.update("insert into playlists(title,user_id,is_active,created_at,updated_at) values('list',?,true,now(),now())", member.getId());
        jdbc.update("insert into tags(name,type,created_at,updated_at) values('sample','GENRE',now(),now())");
        jdbc.update("insert into track_tags(track_id,tag_id) values(1,1)");
        jdbc.update("insert into likes(user_id,track_id,created_at) values(?,1,now())", member.getId());
        jdbc.update("insert into album_tracks(album_id,track_id,track_order) values(1,1,3)");
        jdbc.update("insert into playlist_tracks(playlist_id,track_id,track_order) values(1,1,4)");
        jdbc.update("insert into licenses(user_id,track_id,license_code,created_at,updated_at) values(?,1,'local',now(),now())", member.getId());
        jdbc.update("insert into track_downloads(user_id,track_id,downloaded_at) values(?,1,now())", member.getId());
    }

    private List<Map<String,Object>> links() {
        return List.of("likes","playlist_tracks","album_tracks","track_tags","licenses","track_downloads").stream()
                .map(table -> jdbc.queryForMap("select * from " + table + " where track_id=1")).toList();
    }

    @org.junit.jupiter.api.Test
    @Timeout(160)
    void browser() throws Exception {
        member = account("member", UserRole.USER, UserType.INDIVIDUAL);
        admin = account("operator", UserRole.ADMIN, UserType.INDIVIDUAL);
        var stages = List.of("UPLOAD", "RETRY", "ACTIVE", "REPLACEMENT", "INACTIVE", "RESTORED");
        List<Map<String,Object>> original = null;
        String stream = null;
        byte[] source = null;
        byte[] playable = null;
        TrackAudioProcessingTransactions.Claim replacement = null;
        var node = new ProcessBuilder("node", "scripts/validation/held-track/screens.cjs")
                .redirectError(ProcessBuilder.Redirect.INHERIT).start();
        try (var out = new PrintWriter(node.getOutputStream(), true, StandardCharsets.UTF_8);
             var in = node.inputReader(StandardCharsets.UTF_8)) {
            out.println(port + " " + password);
            for (var stage : stages) {
                String line;
                while ((line = in.readLine()) != null && line.startsWith("UI ")) System.out.println(line);
                assertThat(line).isEqualTo(stage);

                Track track = tracks.findById(1L).orElseThrow();
                assertThat(tracks.count()).isEqualTo(1);
                assertThat(track.isActive()).isEqualTo(Set.of("ACTIVE","REPLACEMENT","RESTORED").contains(stage));
                if ("UPLOAD".equals(stage)) {
                    assertThat(track.getAudioProcessingState()).isEqualTo(AudioProcessingState.PENDING);
                    source = files.loadAsResource(StorageRoot.PUBLIC, track.getPendingAudioFile()).getContentAsByteArray();
                    assertThat(source).hasSize(44 + 44100 * 4);
                    runWorker(storage.resolve("missing-encoder").toString());
                    assertThat(tracks.findById(1L).orElseThrow().canRetryAudio()).isTrue();
                } else if ("RETRY".equals(stage)) {
                    assertThat(track.getAudioProcessingState()).isEqualTo(AudioProcessingState.PENDING);
                    assertThat(track.getAudioGeneration()).isEqualTo(2);
                    runWorker(Objects.requireNonNull(System.getenv("HELD_FFMPEG")));
                    Track ready = tracks.findById(1L).orElseThrow();
                    assertThat(ready.getAudioProcessingState()).as(ready.getAudioErrorCode()).isEqualTo(AudioProcessingState.READY);
                    assertThat(ready.isActive()).isFalse();
                    stream = ready.getStreamAudioFile();
                    assertThat(stream).isNotBlank();
                    playable = files.loadAsResource(StorageRoot.PUBLIC, stream).getContentAsByteArray();
                    assertThat(playable).isNotEmpty().isNotEqualTo(source);
                    seedLinks();
                    original = links();
                } else {
                    if ("REPLACEMENT".equals(stage)) {
                        replacement = transactions.claimNext();
                        assertThat(replacement).isNotNull();
                        assertThat(replacement.sourceKey()).isEqualTo(track.getPendingAudioFile());
                        var metadata = new TrackUpdateRequest();
                        metadata.setTitle("Revised while converting");
                        service.updateTrack(1L, metadata, null, null);
                    }
                    if ("INACTIVE".equals(stage)) {
                        assertThat(track.getAudioProcessingState()).isEqualTo(AudioProcessingState.CANCELLED);
                        assertThat(track.getPendingAudioFile()).isNull();
                        assertThat(track.getClaimedAudioFile()).isEqualTo(replacement.sourceKey());
                        assertThat(track.getAudioGeneration()).isEqualTo(replacement.generation() + 1);
                        var off = new TrackUpdateRequest();
                        off.setIsActive(false);
                        service.updateTrack(1L, off, null, null);
                    }
                    if ("RESTORED".equals(stage)) {
                        finishObsoleteReplacement(replacement);
                        track = tracks.findById(1L).orElseThrow();
                        assertThat(track.isActive()).isTrue();
                        assertThat(track.getAudioProcessingState()).isEqualTo(AudioProcessingState.CANCELLED);
                        assertThat(track.getClaimedAudioFile()).isNull();
                        assertThat(track.getAudioGeneration()).isEqualTo(replacement.generation() + 1);
                        assertThat(track.getTitle()).isEqualTo("Revised while converting");
                    }
                    assertThat(files.loadAsResource(StorageRoot.PUBLIC, track.getAudioFile()).getContentAsByteArray()).isEqualTo(source);
                    assertThat(links()).isEqualTo(original);
                    assertThat(track.getStreamAudioFile()).isEqualTo(stream);
                    assertThat(files.loadAsResource(StorageRoot.PUBLIC, stream).getContentAsByteArray()).isEqualTo(playable);
                }
                System.out.println("Checked " + stage);
                out.println("ok");
            }
            assertThat(in.readLine()).isNull();
            assertThat(node.waitFor()).isZero();
            verifyNoInteractions(mail, smtp, relay);
            assertThat(mockingDetails(toss).getInvocations()).allMatch(call ->
                    Set.of("getProviderType", "supportsPureDeterministicPrepare").contains(call.getMethod().getName()));
        } finally {
            // Closing stdin lets the browser child clean up after a failed database assertion.
            if (!node.waitFor(10, TimeUnit.SECONDS)) {
                node.descendants().forEach(ProcessHandle::destroyForcibly);
                node.destroyForcibly().waitFor();
            }
        }
    }
}
