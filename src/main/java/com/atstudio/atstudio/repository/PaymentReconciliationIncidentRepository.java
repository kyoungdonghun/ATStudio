package com.atstudio.atstudio.repository;

import com.atstudio.atstudio.entity.PaymentReconciliationIncident;
import com.atstudio.atstudio.entity.enums.PaymentReconciliationIncidentStatus;
import jakarta.persistence.LockModeType;
import org.springframework.data.domain.Page;
import org.springframework.data.domain.Pageable;
import org.springframework.data.jpa.repository.EntityGraph;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Lock;
import org.springframework.data.jpa.repository.Query;
import org.springframework.data.repository.query.Param;

import java.util.Optional;

public interface PaymentReconciliationIncidentRepository extends JpaRepository<PaymentReconciliationIncident, Long> {

    Optional<PaymentReconciliationIncident> findByDedupeKey(String dedupeKey);

    @Lock(LockModeType.PESSIMISTIC_WRITE)
    @Query("select incident from PaymentReconciliationIncident incident where incident.id = :id")
    Optional<PaymentReconciliationIncident> findByIdForUpdate(@Param("id") Long id);

    @EntityGraph(attributePaths = {"user", "paymentOrder", "billingAgreement"})
    Page<PaymentReconciliationIncident> findAllByOrderByLastDetectedAtDesc(Pageable pageable);

    @EntityGraph(attributePaths = {"user", "paymentOrder", "billingAgreement"})
    Page<PaymentReconciliationIncident> findByStatusOrderByLastDetectedAtDesc(
            PaymentReconciliationIncidentStatus status,
            Pageable pageable);
}
