package com.atstudio.atstudio.repository;

import com.atstudio.atstudio.entity.PaymentSettlement;
import com.atstudio.atstudio.entity.enums.PaymentSettlementSource;
import com.atstudio.atstudio.entity.enums.PaymentSettlementStatus;
import jakarta.persistence.LockModeType;
import org.springframework.data.domain.Page;
import org.springframework.data.domain.Pageable;
import org.springframework.data.jpa.repository.EntityGraph;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Lock;
import org.springframework.data.jpa.repository.Query;
import org.springframework.data.repository.query.Param;

import java.time.LocalDate;
import java.util.Optional;

public interface PaymentSettlementRepository extends JpaRepository<PaymentSettlement, Long> {

    boolean existsByDeduplicationKey(String deduplicationKey);

    Optional<PaymentSettlement> findByDeduplicationKey(String deduplicationKey);

    @Query("""
            select count(s) > 0 from PaymentSettlement s
            where s.source <> :systemSource
              and (s.orderId = :orderId or (s.subscriptionPayment.id = :paymentId and s.status = :matched))
            """)
    boolean existsProviderEvidence(@Param("orderId") String orderId,
                                   @Param("paymentId") Long paymentId,
                                   @Param("systemSource") PaymentSettlementSource systemSource,
                                   @Param("matched") PaymentSettlementStatus matched);

    @EntityGraph(attributePaths = {"user", "paymentOrder", "subscriptionPayment", "ignoredBy"})
    Optional<PaymentSettlement> findWithGraphById(Long id);

    @Lock(LockModeType.PESSIMISTIC_WRITE)
    @Query("select settlement from PaymentSettlement settlement where settlement.id = :id")
    Optional<PaymentSettlement> findByIdForUpdate(@Param("id") Long id);

    @EntityGraph(attributePaths = {"user", "paymentOrder", "subscriptionPayment", "ignoredBy"})
    @Query("""
            select s from PaymentSettlement s
            where (:status is null or s.status = :status)
              and (:source is null or s.source = :source)
              and (:baseDateFrom is null or s.settlementBaseDate >= :baseDateFrom)
              and (:baseDateTo is null or s.settlementBaseDate <= :baseDateTo)
            order by s.createdAt desc
            """)
    Page<PaymentSettlement> search(
            @Param("status") PaymentSettlementStatus status,
            @Param("source") PaymentSettlementSource source,
            @Param("baseDateFrom") LocalDate baseDateFrom,
            @Param("baseDateTo") LocalDate baseDateTo,
            Pageable pageable);
}
