package com.atstudio.atstudio.service;

import com.atstudio.atstudio.entity.Track;
import com.atstudio.atstudio.repository.TrackRepository;
import com.atstudio.atstudio.service.SalesRecordingController.Recording;
import com.atstudio.atstudio.service.storage.StorageRoot;
import com.atstudio.atstudio.service.storage.StorageService;
import org.junit.jupiter.api.Test;
import org.springframework.core.io.ByteArrayResource;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.jdbc.datasource.DriverManagerDataSource;
import org.springframework.web.server.ResponseStatusException;

import java.util.Optional;
import java.util.UUID;

import static org.junit.jupiter.api.Assertions.*;
import static org.mockito.Mockito.*;

class SalesRecordingTest {
    @Test void streamRequiresDistinctPlaybackFileAcrossCatalog(@org.junit.jupiter.api.io.TempDir java.nio.file.Path root) throws Exception {
        var db = new JdbcTemplate(new DriverManagerDataSource("jdbc:h2:mem:"+ UUID.randomUUID()+";MODE=MySQL;DB_CLOSE_DELAY=-1"));
        db.execute("CREATE TABLE tracks(id BIGINT,audio_file VARCHAR(40),stream_audio_file VARCHAR(40),audio_processing_state VARCHAR(10),is_active INT,audio_generation BIGINT)");
        db.update("INSERT INTO tracks VALUES(1,'tracks/audio/one.wav',NULL,'READY',1,2),(2,'tracks/audio/two.mp3',NULL,'READY',0,1)");
        var audio=mock(StorageService.class);
        var api=new SalesRecordingController(null,audio,db);
        var one=new ByteArrayResource(new byte[]{1});
        var two=new org.springframework.core.io.FileSystemResource(java.nio.file.Files.write(root.resolve("two.mp3"),new byte[]{2}));
        when(audio.loadAsResource(StorageRoot.PUBLIC,"tracks/audio/one.wav")).thenReturn(one);
        when(audio.loadAsResource(StorageRoot.PUBLIC,"tracks/audio/two.mp3")).thenReturn(two);
        api.initializeStreams();
        assertFalse(api.separateStream("1"));
        db.update("UPDATE tracks SET stream_audio_file='tracks/audio/two.mp3' WHERE id=1");
        api.initializeStreams();
        assertFalse(api.separateStream("1"));
        db.update("UPDATE tracks SET stream_audio_file='tracks/audio/stream.mp3' WHERE id=1");
        var stream=root.resolve("stream.mp3");
        when(audio.loadAsResource(StorageRoot.PUBLIC,"tracks/audio/stream.mp3")).thenReturn(new org.springframework.core.io.FileSystemResource(stream));
        assertThrows(IllegalStateException.class,api::initializeStreams);
        java.nio.file.Files.write(stream,new byte[]{1});
        api.initializeStreams();
        assertFalse(api.separateStream("1"));
        java.nio.file.Files.write(stream,new byte[]{3});
        api.initializeStreams();
        clearInvocations(audio);
        assertTrue(api.separateStream("1"));
        assertTrue(api.separateStream("1"));
        verify(audio,never()).loadAsResource(StorageRoot.PUBLIC,"tracks/audio/one.wav");
        db.update("UPDATE tracks SET stream_audio_file=NULL WHERE id=1");
        assertFalse(api.separateStream("1"));
        db.update("UPDATE tracks SET stream_audio_file='tracks/audio/stream.mp3' WHERE id=1");
        db.update("UPDATE tracks SET audio_file='tracks/audio/stream.mp3' WHERE id=2");
        assertFalse(api.separateStream("1"));
        db.update("UPDATE tracks SET audio_file='tracks/audio/two.mp3' WHERE id=2");
        assertTrue(api.separateStream("1"));
        java.nio.file.Files.write(stream,new byte[]{1,2});
        assertFalse(api.separateStream("1"));
        api.initializeStreams();
        db.update("UPDATE tracks SET is_active=0");
        assertFalse(api.separateStream("1"));
        api.initializeStreams();
        db.update("UPDATE tracks SET is_active=1");
        assertFalse(api.separateStream("1")); // No edits in the earlier restricted release.
        db.update("UPDATE tracks SET is_active=0");
        api.initializeEditableStreams();
        assertFalse(api.separateStream("1"));
        db.update("UPDATE tracks SET is_active=1");
        assertTrue(api.separateStream("1"));
        db.update("UPDATE tracks SET is_active=0");
        assertFalse(api.separateStream("1"));
    }

    @Test void registrationAndHashChecks() {
        var db = new JdbcTemplate(new DriverManagerDataSource("jdbc:h2:mem:"+ UUID.randomUUID()+";MODE=MySQL;DB_CLOSE_DELAY=-1"));
        db.execute("CREATE TABLE tracks(id BIGINT,audio_file VARCHAR(30),audio_generation BIGINT,audio_processing_state VARCHAR(10),is_active INT)");
        db.execute("CREATE TABLE sales_recording(track_id BIGINT,audio_generation BIGINT,audio_sha256 CHAR(64),isrc CHAR(12),PRIMARY KEY(track_id,audio_generation))");
        db.execute("CREATE TABLE sales_license_period(track_id BIGINT)");
        db.update("INSERT INTO tracks VALUES(1,'a',2,'READY',1)");
        var repo=mock(TrackRepository.class);
        var audio=mock(StorageService.class);
        var file=new ByteArrayResource(new byte[]{1,2,3});
        when(audio.loadAsResource(StorageRoot.PUBLIC,"a")).thenReturn(file);
        for(long id=1;id<=2;id++)
            when(repo.findByIdForUpdate(id)).thenReturn(Optional.of(Track.builder().id(id).audioFile("a").audioGeneration(2).build()));
        var api=new SalesRecordingController(repo,audio,db);
        assertFalse(api.catalogReady());
        String isrc="ZZAAA2600001";
        String hash=SalesLicenseEvidence.sha256(file);
        var value=new Recording(isrc,2L,hash);
        assertThrows(ResponseStatusException.class,()->api.register(1,new Recording(isrc,1L,hash)));
        assertThrows(ResponseStatusException.class,()->api.register(1,new Recording(isrc,2L,"0".repeat(64))));
        assertEquals(value,api.register(1,value).getData());
        assertEquals(value,api.register(1,value).getData());
        assertTrue(api.catalogReady());
        db.update("INSERT INTO sales_recording VALUES(2,2,?,?)",hash,isrc);
        assertFalse(api.catalogReady());
        db.update("DELETE FROM sales_recording WHERE track_id=2");
        db.update("INSERT INTO sales_recording VALUES(1,3,?,'ZZAAA2600003')",hash);
        assertFalse(api.catalogReady());
        db.update("DELETE FROM sales_recording WHERE audio_generation=3");
        assertThrows(ResponseStatusException.class,()->api.register(2,value));
        assertThrows(ResponseStatusException.class,()->api.register(1,new Recording("ZZAAA2600002",2L,hash)));
        db.update("INSERT INTO sales_license_period VALUES(2)");
        assertThrows(ResponseStatusException.class,()->api.register(2,new Recording("ZZAAA2600002",2L,hash)));
        when(audio.loadAsResource(StorageRoot.PUBLIC,"a")).thenReturn(new ByteArrayResource(new byte[]{4}));
        assertFalse(api.catalogReady());
        assertEquals(1,db.queryForObject("SELECT COUNT(*) FROM sales_recording",Integer.class));
    }
}
