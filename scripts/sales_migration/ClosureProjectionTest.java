package com.atstudio.atstudio.service;

import com.atstudio.atstudio.common.exception.BUSINESS_ERROR;
import com.atstudio.atstudio.common.exception.BusinessException;
import com.atstudio.atstudio.service.storage.LocalStorageService;
import org.junit.jupiter.api.Test;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.jdbc.datasource.DataSourceTransactionManager;
import org.springframework.jdbc.datasource.DriverManagerDataSource;
import org.springframework.mock.env.MockEnvironment;
import org.springframework.test.util.ReflectionTestUtils;

import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.StandardOpenOption;
import java.util.List;

import static org.junit.jupiter.api.Assertions.*;

class ClosureProjectionTest {
    @Test
    void closeGeneratedRoster() throws Exception {
        Path root = Path.of("").toRealPath();
        assertTrue(root.getFileName().toString().matches("ats11b-[a-z0-9_]+"));
        Path input = root.resolve("fixture-input");
        var args = Files.readAllLines(input);
        Files.delete(input);
        int port = Integer.parseInt(args.get(0));
        assertTrue(port > 1024 && port < 65536);
        var ds = new DriverManagerDataSource("jdbc:mysql://127.0.0.1:" + port
                + "/ats11b_closed?useSSL=false&allowPublicKeyRetrieval=true", "close_fixture", args.get(1));
        var db = new JdbcTemplate(ds);
        assertEquals(root.resolve("data"), Path.of(db.queryForObject("SELECT @@datadir", String.class)).toRealPath());

        Path pub = root.resolve("source/public"), priv = root.resolve("source/private");
        Path ledger = root.resolve("independent.log");
        assertEquals(B2TrialExclusions.HEADER, Files.readString(ledger));
        var storage = new LocalStorageService(pub.toString(), priv.toString(), true, new MockEnvironment());
        ReflectionTestUtils.invokeMethod(storage, "init");
        var gate = new B2TrialWorkGate(db, true);
        gate.attach(new B2TrialExclusions(ledger, pub, priv));
        gate.verifyStartup();
        var billing = new WithdrawalBillingCleanupService(null, null, null) {
            @Override public CleanupOutcome cleanup(Long id) {
                throw new AssertionError("Unexpected billing work");
            }
        };
        var service = new B2TrialErasureService(db, new DataSourceTransactionManager(ds), gate, storage, billing);
        assertEquals(List.of("7:SIGNUP:1", "41:SIGNUP:0"), db.queryForList("""
                SELECT CONCAT(m.user_id,':',m.source,':',u.is_verified)
                FROM b2_trial_members m JOIN users u ON u.id=m.user_id
                WHERE u.role='USER' AND NOT u.is_deleted AND m.closing_at IS NULL ORDER BY m.user_id
                """, String.class));
        assertEquals(B2TrialExclusions.HEADER, Files.readString(ledger));
        var expected = B2TrialExclusions.hash("B2:close:" + B2TrialExclusions.EMPTY);
        for (var pair : db.queryForList(
                "SELECT CONCAT(user_id,':',trial_key) FROM b2_trial_members ORDER BY user_id", String.class)) {
            expected = B2TrialExclusions.hash(expected + ":" + pair);
        }
        var plan = service.preview();
        assertEquals(2, plan.members());
        assertTrue(expected.equals(plan.digest()));
        var stale = new B2TrialErasureService.Plan(plan.members(), B2TrialExclusions.EMPTY);
        assertEquals(BUSINESS_ERROR.RESOURCE_NOT_ACCESS,
                assertThrows(BusinessException.class, () -> service.closeTrial(stale)).getErrorCode());
        assertEquals(B2TrialExclusions.HEADER, Files.readString(ledger));
        assertEquals(plan, service.preview());
        // Repeat the frozen fixture's reconciliation after Gradle startup,
        // immediately before the valid close would append to the ledger.
        assertEquals(0L, db.queryForObject(Files.readString(root.resolve("preclose.sql")), Long.class));
        var result = service.closeTrial(plan);
        assertTrue(result.complete());
        assertEquals(2, result.erased());
        var snapshot = gate.authority().read();
        assertTrue(snapshot.closed());
        assertEquals(B2TrialExclusions.hash(B2TrialExclusions.EMPTY + ":CLOSE"), snapshot.head());
        assertEquals(B2TrialExclusions.HEADER + "CLOSE " + snapshot.head() + "\n", Files.readString(ledger));
        assertEquals(snapshot.head(), db.queryForObject(
                "SELECT erasure_head FROM b2_trial_control WHERE id=1 AND closed_at IS NOT NULL", String.class));
        assertEquals(BUSINESS_ERROR.RESOURCE_NOT_ACCESS,
                assertThrows(BusinessException.class, () -> service.closeTrial(plan)).getErrorCode());
        assertEquals(snapshot, gate.authority().read());
        assertThrows(IllegalStateException.class, gate::verifyStartup);
        Files.writeString(root.resolve("verified-head"), snapshot.head(), StandardOpenOption.CREATE_NEW);
    }
}

