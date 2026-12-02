package com.atstudio.atstudio.repository;

import com.atstudio.atstudio.entity.SubscriptionPriceChange;
import org.springframework.data.jpa.repository.JpaRepository;
import java.time.LocalDate;
import java.util.List;

public interface SubscriptionPriceChangeRepository extends JpaRepository<SubscriptionPriceChange, Long> {
    List<SubscriptionPriceChange> findByEffectiveOnBetween(LocalDate first, LocalDate last);
}
