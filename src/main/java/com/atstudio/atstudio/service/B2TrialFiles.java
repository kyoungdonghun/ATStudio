package com.atstudio.atstudio.service;

import com.atstudio.atstudio.service.storage.StorageRoot;
import com.atstudio.atstudio.service.storage.StorageService;
import org.springframework.jdbc.core.JdbcTemplate;

import java.util.LinkedHashSet;
import java.util.Set;
import java.util.regex.Pattern;

/** Durable, transactionally staged erasure of the three user-owned file namespaces. */
final class B2TrialFiles {
    static final int PAGE = 64;
    private static final String NAME = "[a-f0-9]{32}(?:\\.[a-z0-9]{1,10})?";
    private static final Pattern PLAYLIST = Pattern.compile("playlists/thumbnails/" + NAME);
    private static final Pattern QUESTION = Pattern.compile("questions/attachments/" + NAME);
    private static final Pattern BUSINESS = Pattern.compile("company-docs/[1-9][0-9]{0,18}/[a-f0-9]{8}/" + NAME);
    private static final int MAX_FILES = 4096;
    private final JdbcTemplate db;
    private final StorageService storage;

    B2TrialFiles(JdbcTemplate db, StorageService storage) {
        this.db = db;
        this.storage = storage;
    }

    record Entry(StorageRoot root, String key) {
        Entry {
            boolean safe = root == StorageRoot.PUBLIC ? PLAYLIST.matcher(key).matches()
                    : QUESTION.matcher(key).matches() || BUSINESS.matcher(key).matches();
            if (!safe) throw new IllegalStateException("Trial file namespace mismatch");
        }
    }

    /** Invoked with the user locked before removing any references. */
    Set<Entry> collect(long id) {
        Set<Entry> keys = new LinkedHashSet<>();
        int rows = 0;
        for (String key : db.queryForList("""
                SELECT thumbnail FROM playlists WHERE user_id=? AND thumbnail IS NOT NULL LIMIT 4097 FOR UPDATE
                """, String.class, id)) {
            keys.add(new Entry(StorageRoot.PUBLIC, key));
            rows++;
        }
        for (String key : db.queryForList("""
                SELECT a.file_path FROM question_attachments a JOIN questions q ON a.question_id=q.id
                WHERE q.user_id=? LIMIT 4097 FOR UPDATE
                """, String.class, id)) {
            if (!QUESTION.matcher(key).matches()) throw new IllegalStateException("Invalid inquiry file");
            keys.add(new Entry(StorageRoot.PRIVATE, key));
            rows++;
        }
        for (String key : db.queryForList("""
                SELECT d.stored_path FROM company_certification_documents d
                JOIN company_certifications c ON c.id=d.certification_id WHERE c.user_id=? LIMIT 4097 FOR UPDATE
                """, String.class, id)) {
            if (!key.startsWith("company-docs/" + id + "/")) throw new IllegalStateException("Invalid trial file owner");
            keys.add(new Entry(StorageRoot.PRIVATE, key));
            rows++;
        }
        if (rows > MAX_FILES) throw new IllegalStateException("Trial attachment review required");
        // Replacement recovery decides which copy to keep from the current references.
        keys.forEach(this::requireSettled);
        return keys;
    }

    /** In the very same commit as reference removal, before any bytes can be unlinked. */
    void enqueue(Set<Entry> keys) {
        for (Entry item : keys) {
            if (!retained(item)) {
                db.update("INSERT INTO b2_trial_file_cleanup(storage_root,file_key) VALUES(?,?)",
                        item.root().name(), item.key());
            }
        }
    }

    Entry drainPage(Entry cursor) {
        String root = cursor == null ? "" : cursor.root().name();
        String key = cursor == null ? "" : cursor.key();
        var entries = db.query("""
                SELECT storage_root,file_key FROM b2_trial_file_cleanup
                WHERE storage_root>? OR (storage_root=? AND file_key>?)
                ORDER BY storage_root,file_key LIMIT 64 FOR UPDATE
                """, (rs, i) -> new Entry(StorageRoot.valueOf(rs.getString(1)), rs.getString(2)), root, root, key);
        drainOwned(new LinkedHashSet<>(entries));
        return entries.size() < PAGE ? null : entries.get(entries.size() - 1);
    }

    boolean drainOwned(Set<Entry> entries) {
        boolean done = true;
        for (Entry item : entries) {
            try {
                if (db.queryForList("""
                        SELECT file_key FROM b2_trial_file_cleanup WHERE storage_root=? AND file_key=? FOR UPDATE
                        """, String.class, item.root().name(), item.key()).isEmpty()) continue;
                requireSettled(item);
                if (retained(item) || storage.delete(item.root(), item.key()).isSuccess()) {
                    db.update("DELETE FROM b2_trial_file_cleanup WHERE storage_root=? AND file_key=?",
                            item.root().name(), item.key());
                } else done = false;
            } catch (RuntimeException failure) {
                done = false;
                // Keep the exact key in the durable queue for a retry. Do not log the path.
            }
        }
        return done;
    }

    int remaining() {
        return db.queryForObject("SELECT COUNT(*) FROM b2_trial_file_cleanup", Integer.class);
    }

    private void requireSettled(Entry item) {
        if (!db.queryForList("""
                SELECT 1 FROM storage_mutations WHERE storage_root=? AND state<>'DONE'
                AND (new_key=? OR old_key=?) LIMIT 1 FOR UPDATE
                """, Integer.class, item.root().name(), item.key(), item.key()).isEmpty()) {
            throw new IllegalStateException("Trial file mutation requires reconciliation");
        }
    }

    private boolean retained(Entry item) {
        if (!referenced(item)) return false;
        if (!storage.exists(item.root(), item.key())) {
            throw new IllegalStateException("Shared trial file unavailable");
        }
        return true;
    }

    private boolean referenced(Entry item) {
        String key = item.key();
        if (item.root() == StorageRoot.PUBLIC) {
            return Boolean.TRUE.equals(db.queryForObject("""
                    SELECT EXISTS(SELECT 1 FROM tracks WHERE ? IN
                      (audio_file,stream_audio_file,pending_audio_file,claimed_audio_file,thumbnail))
                      OR EXISTS(SELECT 1 FROM playlists WHERE thumbnail=?)
                      OR EXISTS(SELECT 1 FROM albums WHERE thumbnail=?)
                    """, Boolean.class, key, key, key));
        }
        return Boolean.TRUE.equals(db.queryForObject("""
                SELECT EXISTS(SELECT 1 FROM question_attachments WHERE file_path=?)
                  OR EXISTS(SELECT 1 FROM notice_attachments WHERE file_path=?)
                  OR EXISTS(SELECT 1 FROM company_certification_documents WHERE stored_path=?)
                """, Boolean.class, key, key, key));
    }
}
