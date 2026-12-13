package com.atstudio.atstudio.service;

import java.nio.file.Files;
import java.nio.file.Path;
import java.security.KeyPairGenerator;
import java.util.UUID;

/** Disposable WI044 interoperability and independent witness fixture. Never install. */
public class Fixture {
    public static void main(String[] args) throws Exception {
        var dir = Path.of(args[0]).toRealPath();
        var file = dir.resolve("fixture");
        Files.writeString(file, B2TrialExclusions.HEADER);
        var ledger = new B2TrialExclusions(file, dir.resolve("public"), dir.resolve("private"));
        var first = ledger.sealPilot();
        Files.copy(file, dir.resolve("pilot"));
        var withdrawal = ledger.exclude(first.head(), UUID.randomUUID());
        Files.copy(file, dir.resolve("withdrawal"));
        var closed = ledger.exclude(withdrawal.head(), null);
        if (!closed.closed() || !closed.pilotSealed()) throw new IllegalStateException();
        var pair = KeyPairGenerator.getInstance("Ed25519").generateKeyPair();
        System.out.write(pair.getPublic().getEncoded());
        System.out.write(pair.getPrivate().getEncoded());
        System.out.flush();
    }
}
