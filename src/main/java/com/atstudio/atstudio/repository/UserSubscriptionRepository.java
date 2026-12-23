package com.atstudio.atstudio.repository;

import com.atstudio.atstudio.entity.User;
import com.atstudio.atstudio.entity.UserSubscription;
import jakarta.persistence.LockModeType;
import org.springframework.data.domain.Page;
import org.springframework.data.domain.Pageable;
import org.springframework.data.jpa.repository.EntityGraph;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Lock;
import org.springframework.data.jpa.repository.Query;
import org.springframework.data.repository.query.Param;

import java.time.LocalDate;
import java.util.List;
import java.util.Optional;
import com.atstudio.atstudio.entity.enums.BillingCycle;

public interface UserSubscriptionRepository extends JpaRepository<UserSubscription, Long> {

    @Query("""
            select us.user.id from UserSubscription us left join us.pendingSubscription pending, BillingAgreement ba
            where ba.user = us.user and ba.provider = 'TOSS' and ba.status = 'ACTIVE'
            and us.user.isDeleted = false and us.status = 'ACTIVE' and us.expiresAt >= :today
            and coalesce(pending.id, us.subscription.id) = :planId
            and coalesce(us.pendingBillingCycle, us.billingCycle) = :cycle
            and not exists (select n.id from BillingMailNotice n where n.owner = us.user and n.eventKey = :eventKey
                            and n.kind = 'PRICE_CONSENT_REQUESTED' and n.status <> 'SUPPRESSED')
            and us.user.id > :cursor order by us.user.id
            """)
    List<Long> findPriceNoticeOwners(long planId, BillingCycle cycle, LocalDate today, String eventKey,
                                     long cursor, Pageable pageable);

    Optional<UserSubscription> findByUser(User user);

    @Query("select us.user.id from UserSubscription us where us.id = :id")
    Optional<Long> findOwnerId(@Param("id") Long id);

    @EntityGraph(attributePaths = {"user", "subscription"})
    Optional<UserSubscription> findByUser_Id(Long userId);

    /**
     * ACTIVE 또는 CANCELLED 상태이면서 expiresAt이 아직 지나지 않은 구독을 조회한다.
     * CANCELLED 상태라도 expiresAt까지는 서비스 이용이 가능하다 (BD-1 유예 기간).
     */
    @Query("SELECT us FROM UserSubscription us JOIN FETCH us.subscription " +
           "WHERE us.user = :user AND us.status IN ('ACTIVE', 'CANCELLED') AND us.expiresAt >= :today")
    Optional<UserSubscription> findActiveByUser(
            @Param("user") User user,
            @Param("today") LocalDate today);

    @Lock(LockModeType.PESSIMISTIC_WRITE)
    @Query("SELECT us FROM UserSubscription us JOIN FETCH us.user JOIN FETCH us.subscription "
           + "WHERE us.user = :user AND us.status IN ('ACTIVE', 'CANCELLED') AND us.expiresAt >= :today")
    Optional<UserSubscription> findActiveByUserForUpdate(
            @Param("user") User user,
            @Param("today") LocalDate today);

    @Query("SELECT us FROM UserSubscription us JOIN FETCH us.subscription " +
           "WHERE us.status IN ('ACTIVE', 'CANCELLED') AND us.expiresAt < :today")
    List<UserSubscription> findExpired(@Param("today") LocalDate today);

    @Query("SELECT us.user.id FROM UserSubscription us WHERE us.status IN ('ACTIVE', 'CANCELLED')"
            + " AND us.expiresAt < :today ORDER BY us.user.id")
    List<Long> findExpiredOwnerIds(@Param("today") LocalDate today);

    @Query("SELECT COUNT(us) FROM UserSubscription us WHERE us.status = 'ACTIVE'")
    long countActiveSubscribers();

    @EntityGraph(attributePaths = {"user", "subscription"})
    Page<UserSubscription> findAll(Pageable pageable);

    @EntityGraph(attributePaths = {"user", "subscription"})
    Optional<UserSubscription> findById(Long id);

    @Lock(LockModeType.PESSIMISTIC_WRITE)
    @Query("SELECT us FROM UserSubscription us JOIN FETCH us.user JOIN FETCH us.subscription WHERE us.id = :id")
    Optional<UserSubscription> findByIdForUpdate(@Param("id") Long id);

    @Lock(LockModeType.PESSIMISTIC_WRITE)
    @Query("SELECT us FROM UserSubscription us JOIN FETCH us.subscription WHERE us.user.id = :userID")
    Optional<UserSubscription> findByUserIDForUpdate(@Param("userID") Long userID);

    @Lock(LockModeType.PESSIMISTIC_WRITE)
    @Query("SELECT us FROM UserSubscription us JOIN FETCH us.user JOIN FETCH us.subscription WHERE us.user = :user")
    Optional<UserSubscription> findByUserForUpdate(@Param("user") User user);
}
