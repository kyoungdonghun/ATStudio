package com.atstudio.atstudio.service;

import com.atstudio.atstudio.config.B2TestRelease;
import com.atstudio.atstudio.common.exception.BusinessException;
import com.atstudio.atstudio.common.exception.BUSINESS_ERROR;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.transaction.PlatformTransactionManager;
import org.springframework.transaction.support.TransactionOperations;
import org.springframework.transaction.support.TransactionTemplate;

import java.util.function.Supplier;

/** The B2 marker is immutable. A missing trial dependency cannot fall back to ordinary execution. */
public abstract class B2TrialWorker {
    private final boolean trial = B2TestRelease.packaged();
    private B2TrialWorkGate gate;
    private B2TrialService members;
    private JdbcTemplate jdbc;

    // Ordinary unit tests and partial non-B2 application contexts do not include trial beans.
    @Autowired(required = false)
    void bindTrial(B2TrialWorkGate gate, B2TrialService members, JdbcTemplate jdbc) {
        this.gate = gate;
        this.members = members;
        this.jdbc = jdbc;
    }

    protected final boolean currentMember(Long id) {
        return !trial || (id != null && members.current(id));
    }

    protected final void whileOpen(Runnable job) {
        if (trial) gate.run(job);
        else job.run();
    }

    protected final <T> T forAgreement(long id, Supplier<T> job, T denied) {
        if (!trial) return job.get();
        return gate.runIfOpen(() -> {
            Long owner = ownerOf("SELECT user_id FROM billing_agreements WHERE id=?", id);
            if (!currentMember(owner)) return denied;
            try {
                members.requireBilling(owner);
            } catch (BusinessException deniedGrant) {
                if (deniedGrant.getErrorCode() == BUSINESS_ERROR.TRIAL_GRANT_PROTECTED) return denied;
                throw deniedGrant;
            }
            return job.get();
        }, denied);
    }

    protected final <T> T forOrder(long id, Supplier<T> job) {
        if (!trial) return job.get();
        return gate.runIfOpen(() -> currentMember(ownerOf(
                "SELECT user_id FROM payment_orders WHERE id=?", id)) ? job.get() : null, null);
    }

    private Long ownerOf(String sql, long id) {
        return jdbc.query(sql, result -> result.next() ? result.getLong(1) : null, id);
    }

    /** Acquire the trial barrier before beginning a write transaction and retain it through commit. */
    public abstract static class TransactionalWorker extends B2TrialWorker {
        private TransactionOperations writes = TransactionOperations.withoutTransaction();

        @Autowired
        void bindTransactions(PlatformTransactionManager manager) {
            writes = new TransactionTemplate(manager);
        }

        protected final void writeWhileOpen(Runnable job) {
            whileOpen(() -> writes.executeWithoutResult(status -> job.run()));
        }
    }
}
