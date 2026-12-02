package com.atstudio.atstudio.service.campaign;

import org.springframework.data.jpa.repository.JpaRepository;

import java.util.Optional;

interface MarketingChoiceRepository extends JpaRepository<MarketingChoice, Long> {
    Optional<MarketingChoice> findFirstByUserIdOrderByIdDesc(long userId);
}
