package com.atstudio.atstudio.service.campaign;

import jakarta.persistence.LockModeType;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Lock;
import org.springframework.data.jpa.repository.Query;

import java.util.Optional;

interface MailCampaignRepository extends JpaRepository<MailCampaign, Long> {
    @Lock(LockModeType.PESSIMISTIC_WRITE)
    @Query("select c from MailCampaign c where c.id=:id")
    Optional<MailCampaign> lock(long id);
    boolean existsByKindAndRevision(MailCampaign.Kind kind, String revision);
}
