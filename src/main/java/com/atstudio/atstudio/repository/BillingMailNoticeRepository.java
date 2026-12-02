package com.atstudio.atstudio.repository;

import com.atstudio.atstudio.entity.BillingMailNotice;
import jakarta.persistence.LockModeType;
import org.springframework.data.domain.Pageable;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Lock;
import org.springframework.data.jpa.repository.Query;
import java.util.List;
import java.util.Optional;

public interface BillingMailNoticeRepository extends JpaRepository<BillingMailNotice, Long> {
    @Query("select n.id from BillingMailNotice n where n.status = :status order by n.id")
    List<Long> findPendingIds(BillingMailNotice.Status status, Pageable page);

    @Lock(LockModeType.PESSIMISTIC_WRITE)
    @Query("select n from BillingMailNotice n where n.id = :id")
    Optional<BillingMailNotice> lockById(long id);
}
