package com.atstudio.atstudio.repository;

import com.atstudio.atstudio.entity.SubscriptionPriceDecision;
import org.springframework.data.jpa.repository.JpaRepository;
import java.util.Optional;

public interface SubscriptionPriceDecisionRepository extends JpaRepository<SubscriptionPriceDecision, Long> {
    Optional<SubscriptionPriceDecision> findFirstByOwnerIdAndChange_IdOrderByIdDesc(long ownerId, long changeId);
}
