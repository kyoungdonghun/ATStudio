package com.atstudio.atstudio.service;

import org.springframework.jdbc.core.JdbcTemplate;

import javax.crypto.Mac;
import javax.crypto.spec.SecretKeySpec;
import java.nio.charset.StandardCharsets;
import java.security.GeneralSecurityException;
import java.security.SecureRandom;
import java.util.HexFormat;
import java.util.Locale;

/** Internal B2 exports. No free-text search values or notes persist in new batches. */
final class B2TrialExports {
    private static final SecretKeySpec KEY = new SecretKeySpec(new SecureRandom().generateSeed(32), "HmacSHA256");

    private B2TrialExports() {}

    // A restart invalidates keyword history. Null stays reserved for a genuine status-only scope.
    static String scope(long ownerId, String keyword) {
        if (keyword == null) return null;
        try {
            Mac mac = Mac.getInstance("HmacSHA256");
            mac.init(KEY);
            byte[] input = (ownerId + "/" + keyword.toLowerCase(Locale.ROOT)).getBytes(StandardCharsets.UTF_8);
            return "b2-" + HexFormat.of().formatHex(mac.doFinal(input));
        } catch (GeneralSecurityException failure) {
            throw new IllegalStateException("Cannot protect export scope", failure);
        }
    }

    /** Called under the owner lock before deleting a channel or an account. Never match on email. */
    static void remove(JdbcTemplate db, long userId, Long channelId) {
        String owned = """
                SELECT c.id FROM whitelist_channels c JOIN b2_trial_members m ON m.user_id=c.user_id
                WHERE c.user_id=? AND m.source IN ('PILOT','SIGNUP') AND (? IS NULL OR c.id=?)
                """;
        var batches = db.queryForList("SELECT DISTINCT batch_id FROM whitelist_export_items WHERE "
                + "whitelist_channel_id IN (" + owned + ") ORDER BY batch_id LIMIT 4097",
                Long.class, userId, channelId, channelId);
        if (batches.size() > 4096) throw new IllegalStateException("Export review required");
        for (Long batch : batches) {
            db.queryForObject("SELECT id FROM whitelist_export_batches WHERE id=? FOR UPDATE",Long.class,batch);
            db.update("DELETE FROM whitelist_export_items WHERE batch_id=? AND whitelist_channel_id IN ("
                    + owned + ")",batch, userId, channelId, channelId);
            db.update("""
                    UPDATE whitelist_export_batches SET item_count=(
                        SELECT COUNT(*) FROM whitelist_export_items WHERE batch_id=?), note=NULL,
                        keyword_filter=CASE WHEN keyword_filter IS NULL THEN NULL ELSE 'retired' END
                    WHERE id=?
                    """, batch, batch);
            db.update("DELETE FROM whitelist_export_batches WHERE id=? AND item_count=0", batch);
        }
    }
}
