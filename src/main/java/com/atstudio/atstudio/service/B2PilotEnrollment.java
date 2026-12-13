package com.atstudio.atstudio.service;

import com.atstudio.atstudio.common.exception.BUSINESS_ERROR;
import com.atstudio.atstudio.common.exception.BusinessException;
import com.atstudio.atstudio.entity.enums.BillingCycle;
import com.atstudio.atstudio.entity.enums.SubscriptionStatus;
import com.atstudio.atstudio.entity.enums.UserRole;
import com.atstudio.atstudio.entity.enums.UserType;
import com.atstudio.atstudio.repository.*;
import lombok.RequiredArgsConstructor;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.transaction.support.TransactionSynchronization;
import org.springframework.transaction.support.TransactionSynchronizationManager;

import java.time.LocalDate;
import java.util.Comparator;
import java.util.List;
import java.util.Set;

/** Internal cutover operation only. No controller, implicit discovery, administrator form or startup mutation. */
@Service
@RequiredArgsConstructor
public class B2PilotEnrollment {
    private static final LocalDate START = LocalDate.of(2026, 11, 23);
    private static final LocalDate END = LocalDate.of(2026, 12, 22);
    private final B2TrialService trial;
    private final B2TrialWorkGate gate;
    private final JdbcTemplate jdbc;
    private final UserRepository users;
    private final UserSubscriptionRepository subscriptions;
    private final PaymentOrderRepository orders;
    private final BillingAgreementRepository agreements;
    private final SubscriptionPaymentRepository payments;
    private final TrackDownloadRepository downloads;

    public record IssuedGrant(long userId, long grantId, long planId, LocalDate start, LocalDate end,
                              int dailyLimit, long downloadsToday) {}

    /** The caller supplies a separately reconciled issuance inventory and a current, verified grant snapshot. */
    @Transactional
    public void enroll(Set<Long> issuedUserIds, List<IssuedGrant> snapshot, LocalDate snapshotDay) {
        trial.lockOpen();
        // A pre-enrollment restore can have an empty roster even after past erasures.
        // Never mint replacement trial identities once the exclusion history has begun.
        if (!B2TrialExclusions.EMPTY.equals(jdbc.queryForObject(
                "select erasure_head from b2_trial_control where id=1", String.class))
                || issuedUserIds.size() != 30 || snapshot.size() != 30 || !trial.today().equals(snapshotDay)
                || snapshotDay.isAfter(END)
                || snapshotDay.isBefore(START)
                || snapshot.stream().map(IssuedGrant::userId).distinct().count() != 30
                || snapshot.stream().map(IssuedGrant::grantId).distinct().count() != 30
                || snapshot.stream().map(IssuedGrant::planId).distinct().count() != 1
                || !issuedUserIds.containsAll(snapshot.stream().map(IssuedGrant::userId).toList())
                || jdbc.queryForObject("select count(*) from b2_trial_members where source='PILOT'", Long.class) != 0)
            throw drift();
        for (var expected : snapshot.stream().sorted(Comparator.comparingLong(IssuedGrant::userId)).toList()) {
            var user = users.findByIdForUpdate(expected.userId()).orElseThrow(B2PilotEnrollment::drift);
            var grant = subscriptions.findByUserIDForUpdate(expected.userId()).orElseThrow(B2PilotEnrollment::drift);
            var plan = grant.getSubscription();
            if (user.getRole() != UserRole.USER || !user.isVerified() || user.isDeleted() || user.getPassword() == null
                    || user.getUserType() != UserType.INDIVIDUAL || plan.getUserType() != UserType.INDIVIDUAL
                    || grant.getStatus() != SubscriptionStatus.CANCELLED || grant.hasPending()
                    || grant.getBillingCycle() != BillingCycle.MONTHLY || grant.getId() != expected.grantId()
                    || !START.equals(expected.start()) || !END.equals(expected.end())
                    || !START.equals(grant.getStartedAt()) || !END.equals(grant.getExpiresAt())
                    || !plan.isActive() || plan.getId() != expected.planId()
                    || expected.dailyLimit() != 5 || expected.dailyLimit() != plan.getDownloadPerDay()
                    || expected.downloadsToday() != PilotAccess.dayCount(downloads, user, snapshotDay)
                    || orders.existsByUser_Id(user.getId()) || agreements.existsByUser_Id(user.getId())
                    || payments.existsByUser(user) || trial.enrolled(user.getId())) throw drift();
            jdbc.update("""
                    insert into b2_trial_members(user_id,trial_key,source,pilot_grant_id,pilot_plan_id,
                           pilot_started_at,pilot_expires_at,pilot_quota)
                    values (?,?,'PILOT',?,?,?,?,?)
                    """, user.getId(), trial.newKey().toString(), grant.getId(), plan.getId(), START, END,
                    plan.getDownloadPerDay());
        }
        if (!trial.today().equals(snapshotDay)) throw drift();
        TransactionSynchronizationManager.registerSynchronization(new TransactionSynchronization() {
            @Override public void afterCompletion(int status) {
                if (status != STATUS_COMMITTED) gate.pause();
            }
        });
        try {
            var batch = gate.authority().sealPilot();
            if (!batch.pilotSealed() || jdbc.update("""
                    update b2_trial_control set erasure_head=? where id=1 and closed_at is null and erasure_head=?
                    """, batch.head(), B2TrialExclusions.EMPTY) != 1) throw drift();
        } catch (RuntimeException failure) {
            gate.pause();
            throw drift();
        }
    }

    private static BusinessException drift() {
        return new BusinessException(BUSINESS_ERROR.INVALID_STATE_TRANSITION);
    }
}
