package com.atstudio.atstudio.service.storage;

import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.boot.context.event.ApplicationReadyEvent;
import org.springframework.context.event.EventListener;
import org.springframework.scheduling.annotation.Scheduled;
import org.springframework.stereotype.Service;

import java.time.LocalDateTime;
import java.util.List;

@Slf4j
@Service
@RequiredArgsConstructor
public class StorageMutationRecoveryService {

    private final StorageMutationJournalService journalService;
    private final StorageCleanupService cleanupService;
    private final StorageReferenceChecker referenceChecker;
    private final StorageService storage;

    @Value("${app.background-tasks.enabled:true}")
    private boolean backgroundTasksEnabled = true;

    @Value("${app.background-tasks.audio-only:false}")
    private boolean audioOnly;

    @Value("${app.storage.recovery.batch-size:50}")
    private int batchSize;

    @Value("${app.storage.recovery.max-attempts:8}")
    private int maxAttempts;

    @Value("${app.storage.recovery.stale-seconds:300}")
    private long staleSeconds;

    @Value("${app.storage.recovery.claim-seconds:120}")
    private long claimSeconds;

    @EventListener(ApplicationReadyEvent.class)
    public void recoverOnStartup() {
        if (!backgroundTasksEnabled || audioOnly) {
            return;
        }
        recoverBatch();
    }

    @Scheduled(fixedDelayString = "${app.storage.recovery.interval-ms:60000}")
    public RecoveryResult recoverBatch() {
        try (var ignored = journalService.enterRecovery()) {
            return recoverAdmittedBatch();
        } catch (StorageContinuityGuard.AdmissionClosedException exception) {
            return new RecoveryResult(0, 0, 0, 0);
        }
    }

    private RecoveryResult recoverAdmittedBatch() {
        LocalDateTime now = LocalDateTime.now();
        List<StorageMutationSnapshot> claimed = journalService.claimBatch(
                now,
                now.minusSeconds(staleSeconds),
                now.plusSeconds(claimSeconds),
                batchSize,
                maxAttempts);

        int completed = 0;
        int retained = 0;
        int retried = 0;
        for (StorageMutationSnapshot mutation : claimed) {
            RecoveryOutcome outcome = recover(mutation, now);
            switch (outcome) {
                case COMPLETED -> completed++;
                case RETAINED -> retained++;
                case RETRIED -> retried++;
            }
        }

        if (!claimed.isEmpty()) {
            log.info(
                    "Storage recovery processed. claimed={}, completed={}, retained={}, retried={}",
                    claimed.size(),
                    completed,
                    retained,
                    retried);
        }
        return new RecoveryResult(claimed.size(), completed, retained, retried);
    }

    private RecoveryOutcome recover(StorageMutationSnapshot mutation, LocalDateTime now) {
        try {
            boolean newReferenced = mutation.newKey() != null && referenceChecker.isReferenced(mutation.domain(), mutation.newKey());
            boolean oldReferenced = mutation.oldKey() != null && referenceChecker.isReferenced(mutation.domain(), mutation.oldKey());
            // A committed pointer with unavailable bytes is not proof that the other copy is disposable.
            if ((newReferenced && !storage.exists(mutation.storageRoot(), mutation.newKey()))
                    || (oldReferenced && !storage.exists(mutation.storageRoot(), mutation.oldKey()))) {
                scheduleRetry(mutation, "REFERENCED_MEDIA_UNAVAILABLE", now);
                return RecoveryOutcome.RETRIED;
            }
            return switch (mutation.mutationType()) {
                case CREATE -> {
                    if (!newReferenced) yield cleanupNew(mutation, now);
                    complete(mutation, "RECOVERED_CREATE_COMMIT");
                    yield RecoveryOutcome.COMPLETED;
                }
                case REPLACE -> newReferenced ? cleanupOld(mutation, now) : cleanupNew(mutation, now);
                case DELETE -> {
                    if (!oldReferenced) yield cleanupOld(mutation, now);
                    complete(mutation, "RECOVERED_DELETE_ROLLBACK");
                    yield RecoveryOutcome.RETAINED;
                }
            };
        } catch (RuntimeException exception) {
            scheduleRetry(mutation, "RECOVERY_EXCEPTION", now);
            return RecoveryOutcome.RETRIED;
        }
    }

    private RecoveryOutcome cleanupNew(StorageMutationSnapshot mutation, LocalDateTime now) {
        StorageCleanupService.CleanupOutcome outcome = cleanupService.cleanupNew(
                mutation.storageRoot(),
                mutation.operationId(),
                mutation.newKey());
        if (outcome == StorageCleanupService.CleanupOutcome.DONE) {
            complete(mutation, "RECOVERED_NEW_DELETE");
            return RecoveryOutcome.COMPLETED;
        }
        if (outcome == StorageCleanupService.CleanupOutcome.DEFERRED) {
            journalService.deferPreserved(mutation.id(), true);
            return RecoveryOutcome.RETAINED;
        }
        scheduleRetry(mutation, "RECOVERY_NEW_DELETE_FAILED", now);
        return RecoveryOutcome.RETRIED;
    }

    private RecoveryOutcome cleanupOld(StorageMutationSnapshot mutation, LocalDateTime now) {
        StorageCleanupService.CleanupOutcome outcome = cleanupService.cleanupOld(
                mutation.domain(),
                mutation.storageRoot(),
                mutation.oldKey());
        return switch (outcome) {
            case DONE -> {
                complete(mutation, "RECOVERED_OLD_DELETE");
                yield RecoveryOutcome.COMPLETED;
            }
            case SHARED_REFERENCE -> {
                complete(mutation, "SHARED_REFERENCE_RETAINED");
                yield RecoveryOutcome.RETAINED;
            }
            case FAILED -> {
                scheduleRetry(mutation, "RECOVERY_OLD_DELETE_FAILED", now);
                yield RecoveryOutcome.RETRIED;
            }
            case REFERENCED_MEDIA_UNAVAILABLE -> {
                scheduleRetry(mutation, "REFERENCED_MEDIA_UNAVAILABLE", now);
                yield RecoveryOutcome.RETRIED;
            }
            case DEFERRED -> {
                journalService.deferPreserved(mutation.id(), true);
                yield RecoveryOutcome.RETAINED;
            }
        };
    }

    private void complete(StorageMutationSnapshot mutation, String reasonCode) {
        journalService.transition(mutation.id(), StorageMutationState.DONE, reasonCode);
    }

    private void scheduleRetry(
            StorageMutationSnapshot mutation,
            String reasonCode,
            LocalDateTime now) {
        journalService.retryClaimed(
                mutation.id(),
                reasonCode,
                now.plusSeconds(backoffSeconds(mutation.attemptCount())),
                maxAttempts);
    }

    private long backoffSeconds(int attemptCount) {
        int exponent = Math.max(0, Math.min(10, attemptCount - 1));
        return Math.min(21_600L, 30L * (1L << exponent));
    }

    private enum RecoveryOutcome {
        COMPLETED,
        RETAINED,
        RETRIED
    }

    public record RecoveryResult(int claimed, int completed, int retained, int retried) {
    }
}
