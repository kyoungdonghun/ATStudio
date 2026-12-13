package com.atstudio.atstudio.service;

import com.atstudio.atstudio.config.B2TestRelease;
import com.atstudio.atstudio.service.B2PilotEnrollment.IssuedGrant;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.transaction.PlatformTransactionManager;
import org.springframework.transaction.support.TransactionSynchronizationManager;
import org.springframework.transaction.support.TransactionTemplate;

import java.nio.channels.FileChannel;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.security.MessageDigest;
import java.time.LocalDate;
import java.time.ZoneId;
import java.util.*;

/** Standalone maintenance entry only. No component scanning or application bootstrap. */
public final class PilotMaintenance {
    private PilotMaintenance() {}
    public enum Outcome { VERIFIED_30, HOLD }
    private record Inputs(Set<Long> ids, List<IssuedGrant> grants, LocalDate day) {}

    private static void require(boolean condition) {
        if (!condition) throw new IllegalStateException("HOLD");
    }

    private static String[] verified(byte[] data, String expected, String header) throws Exception {
        require(data.length > 0 && data.length <= 8192 && expected.matches("[a-f0-9]{64}"));
        byte[] copy = data.clone();
        require(MessageDigest.isEqual(MessageDigest.getInstance("SHA-256").digest(copy),
                HexFormat.of().parseHex(expected)));
        String[] lines = new String(copy, StandardCharsets.US_ASCII).split("\n", -1);
        require(lines.length == 32 && lines[0].equals(header) && lines[31].isEmpty());
        return lines;
    }

    private static long id(String value) {
        require(value.matches("[1-9][0-9]{0,18}"));
        return Long.parseLong(value);
    }

    private static Inputs parse(byte[] original, String rosterHash, byte[] current, String grantHash,
                                LocalDate today) throws Exception {
        require(!rosterHash.equals(grantHash) && original != current);
        var roster = verified(original, rosterHash, "B1-ISSUANCE-V1");
        var snapshot = verified(current, grantHash, "B1-GRANTS-V1," + today);
        LocalDate start = LocalDate.of(2026,11,23), end = LocalDate.of(2026,12,22);
        require(!today.isBefore(start) && !today.isAfter(end));
        var ids = new TreeSet<Long>();
        var grantIds = new HashSet<Long>();
        var rows = new ArrayList<IssuedGrant>();
        for (int i=1; i<=30; i++) {
            long user = id(roster[i]);
            require(ids.isEmpty() || user > ids.last());
            ids.add(user);
            String[] fields = snapshot[i].split(",", -1);
            require(fields.length == 7 && id(fields[0]) == user);
            long grant = id(fields[1]), plan = id(fields[2]);
            require(grantIds.add(grant) && (rows.isEmpty() || plan == rows.get(0).planId()));
            require(fields[3].equals(start.toString()) && fields[4].equals(end.toString())
                    && fields[5].equals("5") && fields[6].matches("[0-5]"));
            rows.add(new IssuedGrant(user, grant, plan, start, end, 5, Long.parseLong(fields[6])));
        }
        return new Inputs(Set.copyOf(ids), List.copyOf(rows), today);
    }

    private static void claim(Path directory) throws Exception {
        require(directory.isAbsolute() && directory.toRealPath().equals(directory)
                && Files.isDirectory(directory, LinkOption.NOFOLLOW_LINKS));
        try (var file = FileChannel.open(directory.resolve("b2-pilot.claim"),
                StandardOpenOption.CREATE_NEW, StandardOpenOption.WRITE, LinkOption.NOFOLLOW_LINKS)) {
            file.force(true);
        }
        if (FileSystems.getDefault().supportedFileAttributeViews().contains("posix")) {
            try (var parent = FileChannel.open(directory, StandardOpenOption.READ)) {
                parent.force(true);
            }
        }
    }

    private static void verify(JdbcTemplate db, B2TrialWorkGate gate, Inputs inputs) {
        gate.verifyStartup();
        var ledger = gate.authority().read();
        require(ledger.pilotSealed() && !ledger.closed() && ledger.withdrawn().isEmpty()
                && ledger.chain().size() == 2 && ledger.head().equals(db.queryForObject(
                "select erasure_head from b2_trial_control where id=1 and closed_at is null", String.class)));
        var from = inputs.day().atStartOfDay(PilotAccess.SEOUL).withZoneSameInstant(ZoneId.systemDefault()).toLocalDateTime();
        var to = inputs.day().plusDays(1).atStartOfDay(PilotAccess.SEOUL).withZoneSameInstant(ZoneId.systemDefault()).toLocalDateTime();
        var actual = db.query("""
                select user_id, pilot_grant_id, pilot_plan_id, pilot_started_at, pilot_expires_at,
                       pilot_quota, accepted_at, terms_version, privacy_version, trial_key, source,
                       (select count(*) from track_downloads d where d.user_id=m.user_id
                        and downloaded_at>=? and downloaded_at<?)
                from b2_trial_members m order by user_id
                """, (rs, i) -> {
            require(i < 30 && rs.getObject(7) == null && rs.getObject(8) == null && rs.getObject(9) == null
                    && "PILOT".equals(rs.getString(11)));
            gate.requireFresh(UUID.fromString(rs.getString(10)));
            return new IssuedGrant(rs.getLong(1), rs.getLong(2), rs.getLong(3), rs.getObject(4,LocalDate.class),
                    rs.getObject(5,LocalDate.class), rs.getInt(6), rs.getLong(12));
        }, from, to);
        require(actual.equals(inputs.grants()));
    }

    /** The caller supplies an exclusive maintenance context and two authenticated input digests. */
    public static Outcome runOnce(B2PilotEnrollment enrollment, B2TrialService trial, B2TrialWorkGate gate,
            JdbcTemplate db, PlatformTransactionManager manager, Path directory,
            byte[] original, String rosterHash, byte[] current, String grantHash) {
        try {
            require(B2TestRelease.packaged() && !TransactionSynchronizationManager.isActualTransactionActive());
            Inputs inputs = parse(original, rosterHash, current, grantHash, trial.today());
            claim(directory);
            return gate.exclusive(() -> {
                try {
                    gate.requireReadyForClosure();
                    var transaction = new TransactionTemplate(manager);
                    transaction.executeWithoutResult(status -> {
                        require(status.isNewTransaction() && TransactionSynchronizationManager.isActualTransactionActive()
                                && TransactionSynchronizationManager.hasResource(db.getDataSource()));
                        trial.lockOpen();
                        require(gate.authority().read().head().equals(B2TrialExclusions.EMPTY)
                                && db.queryForObject("select count(*) from b2_trial_members", Long.class) == 0);
                        enrollment.enroll(inputs.ids(), inputs.grants(), inputs.day());
                        require(!status.isRollbackOnly());
                    });
                    require(!TransactionSynchronizationManager.isActualTransactionActive());
                    verify(db, gate, inputs);
                    require(inputs.day().equals(trial.today()));
                    return Outcome.VERIFIED_30;
                } catch (RuntimeException problem) {
                    gate.pause();
                    return Outcome.HOLD;
                }
            });
        } catch (Exception problem) {
            return Outcome.HOLD;
        }
    }
}
