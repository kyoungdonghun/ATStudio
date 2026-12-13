package com.atstudio.atstudio.service;

import java.io.IOException;
import java.nio.ByteBuffer;
import java.nio.channels.FileChannel;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.LinkOption;
import java.nio.file.Path;
import java.nio.file.StandardOpenOption;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.util.HashSet;
import java.util.HexFormat;
import java.util.Set;
import java.util.UUID;

/**
 * Restore authority supplied separately from every database/media restore.
 * Entries contain only digests of random per-enrollment keys, never email or account IDs.
 * The lock protects a single append. A database head behind the file requires offline replay.
 */
final class B2TrialExclusions {
    static final String HEADER = "ATSTUDIO-B2-EXCLUSIONS-V1\n";
    static final String EMPTY = "0".repeat(64);
    private static final int MAX_BYTES = 32 * 1024 * 1024;
    private final Path file;

    B2TrialExclusions(Path file, Path publicRoot, Path privateRoot) {
        this.file = file;
        if (!file.isAbsolute() || !file.normalize().equals(file)) throw unavailable();
        for (Path root : new Path[]{publicRoot, privateRoot}) {
            if (file.startsWith(root.toAbsolutePath().normalize())) throw unavailable();
        }
        validateFile();
    }

    private void validateFile() {
        try {
            if (!Files.isRegularFile(file, LinkOption.NOFOLLOW_LINKS) || !file.toRealPath().equals(file)) {
                throw unavailable();
            }
        } catch (IOException e) {
            throw unavailable();
        }
    }

    record Snapshot(String head, boolean closed, boolean pilotSealed, Set<String> withdrawn, Set<String> chain) {
        boolean excludes(UUID key) {
            return closed || withdrawn.contains(fingerprint(key));
        }
    }

    Snapshot read() {
        return access(null, null);
    }

    Snapshot exclude(String currentHead, UUID key) {
        return access(currentHead, key == null ? "CLOSE" : fingerprint(key));
    }

    Snapshot sealPilot() {
        return access(EMPTY, "PILOT:" + hash("pilot-batch:" + UUID.randomUUID()));
    }

    private synchronized Snapshot access(String expected, String event) {
        validateFile();
        try (FileChannel channel = FileChannel.open(file, StandardOpenOption.READ, StandardOpenOption.WRITE,
                LinkOption.NOFOLLOW_LINKS); var lock = channel.tryLock()) {
            if (lock == null || channel.size() > MAX_BYTES) throw unavailable();
            ByteBuffer data = ByteBuffer.allocate((int) channel.size());
            while (data.hasRemaining()) if (channel.read(data) <= 0) throw unavailable();
            String contents = new String(data.array(), StandardCharsets.US_ASCII);
            if (!contents.startsWith(HEADER) || !contents.endsWith("\n")) throw unavailable();
            String head = EMPTY;
            boolean closed = false;
            boolean pilot = false;
            Set<String> keys = new HashSet<>();
            Set<String> chain = new HashSet<>();
            chain.add(head);
            for (String line : contents.substring(HEADER.length()).lines().toList()) {
                String[] pair = line.split(" ", -1);
                if (closed || pair.length != 2 || !hash(head + ":" + pair[0]).equals(pair[1])) throw unavailable();
                if (head.equals(EMPTY) && pair[0].matches("PILOT:[a-f0-9]{64}")) pilot = true;
                else if (pair[0].equals("CLOSE")) closed = true;
                else if (!pair[0].matches("[a-f0-9]{64}") || !keys.add(pair[0])) throw unavailable();
                head = pair[1];
                chain.add(head);
            }
            if (event != null) {
                if (!head.equals(expected)) throw unavailable();
                if (!closed && !keys.contains(event)) {
                    head = hash(head + ":" + event);
                    ByteBuffer bytes = StandardCharsets.US_ASCII.encode(event + " " + head + "\n");
                    if (channel.size() + bytes.remaining() > MAX_BYTES) throw unavailable();
                    while (bytes.hasRemaining()) if (channel.write(bytes) <= 0) throw unavailable();
                    channel.force(true);
                    chain.add(head);
                    if (event.startsWith("PILOT:")) pilot = true;
                    else if ("CLOSE".equals(event)) closed = true;
                    else keys.add(event);
                }
            }
            return new Snapshot(head, closed, pilot, Set.copyOf(keys), Set.copyOf(chain));
        } catch (IOException | java.nio.channels.OverlappingFileLockException e) {
            throw unavailable();
        }
    }

    static String fingerprint(UUID key) {
        return hash("trial-key:" + key);
    }

    static String hash(String input) {
        try {
            return HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256")
                    .digest(input.getBytes(StandardCharsets.US_ASCII)));
        } catch (NoSuchAlgorithmException e) {
            throw unavailable();
        }
    }

    static IllegalStateException unavailable() {
        return new IllegalStateException("B2 restore exclusion authority unavailable or stale");
    }
}
