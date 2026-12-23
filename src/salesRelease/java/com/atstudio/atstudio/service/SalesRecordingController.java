package com.atstudio.atstudio.service;

import com.atstudio.atstudio.common.dto.ResponseDTO;
import com.atstudio.atstudio.common.exception.BusinessException;
import com.atstudio.atstudio.common.exception.TECHNIC_ERROR;
import com.atstudio.atstudio.common.exception.TechnicException;
import com.atstudio.atstudio.entity.Track;
import com.atstudio.atstudio.entity.enums.AudioProcessingState;
import com.atstudio.atstudio.repository.TrackRepository;
import com.atstudio.atstudio.service.storage.StorageRoot;
import com.atstudio.atstudio.service.storage.StorageService;
import lombok.RequiredArgsConstructor;
import org.springframework.http.HttpStatus;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.security.access.prepost.PreAuthorize;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.bind.annotation.*;
import org.springframework.web.server.ResponseStatusException;

import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.LinkOption;
import java.nio.file.attribute.BasicFileAttributes;
import java.nio.file.attribute.FileTime;
import java.util.HashMap;
import java.util.HashSet;
import java.util.Map;

@RestController
@RequiredArgsConstructor
public class SalesRecordingController implements TrackService.ActivationPolicy {
    private final TrackRepository tracks;
    private final StorageService storage;
    private final JdbcTemplate db;

    public record Recording(String isrc, Long version, String sha256) {}

    private record Stamp(Object fileKey, FileTime created, FileTime modified, long size) {}
    private record Stream(String original, String playable, long generation, Stamp stamp, String originalHash, String streamHash) {}
    private volatile Map<Long,Stream> verified = Map.of();

    private Stamp stamp(String key) throws IOException {
        var path = storage.loadAsResource(StorageRoot.PUBLIC,key).getFile().toPath();
        var attrs = Files.readAttributes(path, BasicFileAttributes.class, LinkOption.NOFOLLOW_LINKS);
        if (!attrs.isRegularFile() || attrs.size()==0) throw new IOException("Expected a regular stream");
        return new Stamp(attrs.fileKey(),attrs.creationTime(),attrs.lastModifiedTime(),attrs.size());
    }

    // Frozen local fixture. Digest files once after receipt validation instead of reading every
    // original on each seek. A missing ISRC alone does not prevent listening.
    @Transactional(readOnly = true)
    public void initializeStreams() {
        initializeStreams(false);
    }

    // The integrated metadata editor can activate a previously inactive READY recording.
    // It still needs to be active at request time to pass separateStream().
    @Transactional(readOnly = true)
    public void initializeEditableStreams() {
        initializeStreams(true);
    }

    private void initializeStreams(boolean editable) {
        var originals = new HashMap<String,String>();
        for (String key : db.queryForList("SELECT DISTINCT audio_file FROM tracks",String.class)) {
            originals.put(key,SalesLicenseEvidence.sha256(storage.loadAsResource(StorageRoot.PUBLIC,key)));
        }
        var sourceHashes = new HashSet<>(originals.values());
        var streams = new HashMap<Long,Stream>();
        db.query("""
            SELECT id,audio_file,stream_audio_file,audio_generation FROM tracks
            WHERE (is_active=1 OR ?) AND audio_processing_state='READY' AND stream_audio_file IS NOT NULL
            """, rs -> {
            String key = rs.getString(3);
            if (!key.matches("tracks/audio/[A-Za-z0-9_-]+[.](?i:mp3)")) return;
            try {
                var before = stamp(key);
                var hash = SalesLicenseEvidence.sha256(storage.loadAsResource(StorageRoot.PUBLIC,key));
                if (!sourceHashes.contains(hash)
                        && before.equals(stamp(key))) {
                    streams.put(rs.getLong(1), new Stream(rs.getString(2),key,rs.getLong(4),before,originals.get(rs.getString(2)),hash));
                }
            } catch (IOException e) {
                throw new IllegalStateException("Cannot validate playback file",e);
            }
        }, editable);
        verified = Map.copyOf(streams);
    }

    // The ordinary player can fall back to the original. The rehearsal promises a separate stream.
    @Transactional(readOnly = true)
    public boolean separateStream(String track) {
        long id;
        try {
            id = Long.parseLong(track);
        } catch (NumberFormatException invalid) {
            return false;
        }
        return verifiedStream(id, true);
    }

    // TrackService holds the row lock. Any false result causes the entire edit to roll back.
    @Override
    @Transactional(propagation = org.springframework.transaction.annotation.Propagation.MANDATORY)
    public boolean prepareActivation(Track track) {
        if (track.getAudioProcessingState() != AudioProcessingState.CANCELLED) return canActivate(track.getId());
        try {
            return restoreRecording(track);
        } catch (IOException | BusinessException unavailableFile) {
            return false;
        } catch (TechnicException storageFailure) {
            // LocalStorageService reports a missing or unreadable file before returning a Resource.
            if (storageFailure.getErrorCode() != TECHNIC_ERROR.IO_EXCEPTION) throw storageFailure;
            return false;
        }
    }

    private boolean restoreRecording(Track track) throws IOException {
        Stream prior = verified.get(track.getId());
        if (prior == null || !prior.original().equals(track.getAudioFile())
                || !prior.playable().equals(track.getStreamAudioFile()) || prior.originalHash() == null) return false;
        if (!prior.stamp().equals(stamp(prior.playable()))
                || !prior.streamHash().equals(SalesLicenseEvidence.sha256(
                        storage.loadAsResource(StorageRoot.PUBLIC,prior.playable())))) return false;
        var codes = db.queryForList("""
                SELECT isrc FROM sales_recording WHERE track_id=? AND audio_generation=? AND audio_sha256=? FOR UPDATE
                """, String.class, track.getId(), prior.generation(), prior.originalHash());
        if (codes.size()!=1 || codes.get(0)==null) return false;
        var history = db.query("""
                SELECT audio_generation,audio_sha256,isrc FROM sales_license_period WHERE track_id=? FOR UPDATE
                """, (rs,n) -> rs.getLong(1)==prior.generation() && !rs.wasNull()
                && prior.originalHash().equals(rs.getString(2)) && codes.get(0).equals(rs.getString(3)), track.getId());
        if (history.contains(false)) return false;
        // Historical periods can outlive withdrawal. Every surviving license still needs its own evidence.
        var linked = db.query("""
                SELECT l.license_code,p.license_code FROM licenses l
                LEFT JOIN sales_license_period p ON p.license_id=l.id AND p.user_id=l.user_id AND p.track_id=l.track_id
                WHERE l.track_id=? FOR UPDATE
                """, (rs,n) -> rs.getString(1).equals(rs.getString(2)), track.getId());
        if (linked.contains(false) || !track.restoreCancelledRecording(prior.generation())) return false;
        tracks.flush();
        return canActivate(track.getId());
    }

    @Transactional(readOnly = true)
    public boolean canActivate(long trackId) {
        if (!verifiedStream(trackId, false)) return false;
        var recording = db.query("""
            SELECT t.audio_file,r.audio_sha256,r.isrc
            FROM tracks t JOIN sales_recording r ON t.id=r.track_id AND t.audio_generation=r.audio_generation
            WHERE t.id=? AND (SELECT COUNT(*) FROM sales_recording s WHERE s.track_id=t.id)=1
              AND (SELECT COUNT(*) FROM sales_recording s WHERE s.isrc=r.isrc)=1
            """, (rs,n) -> rs.getString(3).matches("[A-Z]{2}[A-Z0-9]{3}[0-9]{7}")
                && SalesLicenseEvidence.sha256(storage.loadAsResource(StorageRoot.PUBLIC,rs.getString(1)))
                           .equals(rs.getString(2)), trackId);
        return recording.equals(java.util.List.of(true));
    }

    private boolean verifiedStream(long id, boolean requireActive) {
        var known = verified.get(id);
        if (known == null) return false;
        var matched = db.query("""
            SELECT audio_file,stream_audio_file,audio_generation FROM tracks t
            WHERE id=? AND (is_active=1 OR ?) AND audio_processing_state='READY'
              AND NOT EXISTS (SELECT 1 FROM tracks o WHERE o.audio_file=t.stream_audio_file)
            """, (rs,n) -> known.original().equals(rs.getString(1)) && known.playable().equals(rs.getString(2))
                        && known.generation()==rs.getLong(3),id, !requireActive);
        try {
            return matched.equals(java.util.List.of(true)) && known.stamp().equals(stamp(known.playable()));
        } catch (IOException e) {
            return false;
        }
    }

    // Local fixture only. No live catalog scan per order is intended for the paid deployment.
    @Transactional(readOnly = true)
    public boolean catalogReady() {
        if (Boolean.TRUE.equals(db.queryForObject("""
                SELECT EXISTS (SELECT 1 FROM sales_recording GROUP BY isrc HAVING COUNT(*)>1)
                    OR EXISTS (SELECT 1 FROM sales_recording GROUP BY track_id HAVING COUNT(*)>1)
                """, Boolean.class))) return false;
        var ready = db.query("""
            SELECT t.audio_file,t.audio_processing_state,r.audio_sha256,r.isrc
            FROM tracks t LEFT JOIN sales_recording r ON t.id=r.track_id AND t.audio_generation=r.audio_generation
            WHERE t.is_active=1
            """, (rs,n) -> "READY".equals(rs.getString(2)) && rs.getString(4)!=null
                && rs.getString(4).matches("[A-Z]{2}[A-Z0-9]{3}[0-9]{7}")
                && SalesLicenseEvidence.sha256(storage.loadAsResource(StorageRoot.PUBLIC,rs.getString(1)))
                           .equals(rs.getString(3)));
        return !ready.isEmpty() && ready.stream().allMatch(Boolean.TRUE::equals);
    }

    @PostMapping("/api/admin/tracks/{trackId}/recording")
    @PreAuthorize("hasRole('ADMIN')")
    @Transactional
    public ResponseDTO<Recording> register(@PathVariable long trackId, @RequestBody Recording value) {
        if (value.version()==null || value.version()<0 || value.isrc()==null
                || !value.isrc().matches("[A-Z]{2}[A-Z0-9]{3}[0-9]{7}")
                || value.sha256()==null || !value.sha256().matches("[0-9a-f]{64}"))
            throw new ResponseStatusException(HttpStatus.BAD_REQUEST);
        var track = tracks.findByIdForUpdate(trackId).orElseThrow(() -> new ResponseStatusException(HttpStatus.NOT_FOUND));
        if (track.getAudioProcessingState()!=AudioProcessingState.READY || track.getAudioGeneration()!=value.version()
                || !SalesLicenseEvidence.sha256(storage.loadAsResource(StorageRoot.PUBLIC,track.getAudioFile()))
                .equals(value.sha256())) throw new ResponseStatusException(HttpStatus.CONFLICT);
        var existing = db.queryForList("SELECT isrc FROM sales_recording WHERE track_id=? FOR UPDATE",
                String.class,trackId);
        if (existing.isEmpty()) {
            if (!db.queryForList("SELECT track_id FROM sales_recording WHERE isrc=? FOR UPDATE",
                    Long.class,value.isrc()).isEmpty()) throw new ResponseStatusException(HttpStatus.CONFLICT);
            if (db.queryForObject("SELECT COUNT(*) FROM sales_license_period WHERE track_id=?",Long.class,trackId)!=0)
                throw new ResponseStatusException(HttpStatus.CONFLICT);
            db.update("INSERT INTO sales_recording(track_id,audio_generation,audio_sha256,isrc) VALUES (?,?,?,?)",
                    trackId,value.version(),value.sha256(),value.isrc());
        } else if (existing.size()!=1 || !existing.get(0).equals(value.isrc())
                || db.queryForObject("SELECT COUNT(*) FROM sales_recording WHERE track_id=? AND audio_generation=? AND audio_sha256=?",
                Long.class,trackId,value.version(),value.sha256())!=1) throw new ResponseStatusException(HttpStatus.CONFLICT);
        return ResponseDTO.<Recording>withSingleData().data(value).build();
    }
}
