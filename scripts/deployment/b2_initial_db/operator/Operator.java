package com.atstudio.atstudio.config;

import com.atstudio.atstudio.service.Admission;
import com.atstudio.atstudio.service.storage.ReplayStorage;
import org.springframework.jdbc.datasource.DriverManagerDataSource;

import java.io.*;
import java.nio.ByteBuffer;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.sql.Connection;
import java.sql.SQLException;
import java.util.UUID;

/** One owner-controlled anonymous stream. No Spring application, provider access or retry. */
public final class Operator {
    private final DataInputStream in = new DataInputStream(System.in);
    private final PrintStream control = System.out;

    private static void check(boolean ok) {
        if (!ok) throw new IllegalStateException("HOLD");
    }

    private byte[] bytes(int max) throws IOException {
        int n = in.readInt();
        check(n > 0 && n <= max);
        byte[] data = new byte[n];
        in.readFully(data);
        return data;
    }

    private String text(int max) throws IOException {
        return StandardCharsets.UTF_8.newDecoder().decode(ByteBuffer.wrap(bytes(max))).toString();
    }

    private Path path() throws IOException {
        Path p = Path.of(text(4096));
        check(p.isAbsolute() && p.equals(p.toRealPath()));
        return p;
    }

    private synchronized boolean fenced() {
        try {
            control.write('?');
            control.flush();
            return !control.checkError() && in.read() == '!';
        } catch (IOException failure) {
            return false;
        }
    }

    private ConsentPolicyProperties consent() throws IOException {
        var policy = new ConsentPolicyProperties();
        policy.setBindAtSignup(true);
        policy.setTermsOfServiceVersion(text(35));
        policy.setTermsOfServiceText(text(98304));
        policy.setPrivacyCollectionAndUseVersion(text(35));
        policy.setPrivacyCollectionAndUseText(text(98304));
        policy.setMarketingVersion(text(35));
        policy.setMarketingText(text(98304));
        policy.prepareSignupPolicies();
        var bound = policy.getSignupPolicies();
        check(bound.terms().version().equals(text(100)) && bound.privacy().version().equals(text(100))
                && bound.marketing().version().equals(text(100)));
        return policy;
    }

    private void run() throws Exception {
        check(text(32).equals("B2-OWNER-V1") && B2TestRelease.packaged());
        var op = text(6);
        check(op.equals("enroll") || op.equals("replay"));
        var id = UUID.fromString(text(36));
        var port = Integer.parseInt(text(5));
        check(port >= 1024 && port <= 65535 && port != 3306);
        var db = text(63);
        var user = text(32);
        check(db.equals("atstudio_prod") && user.matches("[A-Za-z0-9_]+") && !user.equalsIgnoreCase("root"));
        String url = "jdbc:mysql://127.0.0.1:" + port + "/" + db
                + "?serverTimezone=Asia/Seoul&characterEncoding=UTF-8&zeroDateTimeBehavior=convertToNull";
        var ds = new DriverManagerDataSource(url, user, text(8192)) {
            @Override public Connection getConnection() throws SQLException {
                Connection link = super.getConnection();
                boolean verified = false;
                try {
                    try (var st = link.createStatement();
                         var rs = st.executeQuery("SELECT @@port, @@session.time_zone, SUBSTRING_INDEX(CURRENT_USER(),'@',1)")) {
                        check(rs.next() && rs.getInt(1) == port && rs.getString(2).equals("+00:00")
                                && user.equals(rs.getString(3)) && !rs.next());
                    }
                    verified = true;
                    return link;
                } finally {
                    if (!verified) link.close();
                }
            }
        };
        var ledger = path();
        var pub = path();
        var priv = path();
        var claims = path();
        check(Files.isRegularFile(ledger, LinkOption.NOFOLLOW_LINKS) && Files.isDirectory(pub)
                && Files.isDirectory(priv) && Files.isDirectory(claims));
        var policy = consent();
        if (op.equals("enroll")) {
            var issued = bytes(8192);
            var roster = text(64);
            var grants = bytes(8192);
            var current = text(64);
            var job = new Admission(ds, id, db, policy, ledger, pub, priv, this::fenced);
            check(job.enroll(claims, issued, roster, grants, current));
        } else {
            var head = text(64);
            check(head.matches("[a-f0-9]{64}"));
            var job = new Admission(ds, id, db, policy, ledger, pub, priv, this::fenced);
            var isolated = ReplayStorage.start(pub, priv);
            int erased = job.reconcile(isolated, head);
            check(erased >= 0 && erased <= 30 && job.reconcile(isolated, head) == 0);
        }
        check(fenced());
        control.write('Y');
        control.flush();
    }

    public static void main(String[] args) {
        try {
            var instance = new Operator();
            System.setErr(new PrintStream(OutputStream.nullOutputStream()));
            System.setOut(new PrintStream(OutputStream.nullOutputStream()));
            check(args.length == 0);
            instance.run();
        } catch (Throwable ignored) {
            System.exit(78);
        }
    }
}
