package com.atstudio.atstudio.service.campaign;

import jakarta.persistence.LockModeType;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.domain.Pageable;
import org.springframework.data.jpa.repository.Lock;
import org.springframework.data.jpa.repository.Query;

import java.util.List;
import java.util.Optional;

interface CampaignRecipientRepository extends JpaRepository<CampaignRecipient, Long> {
    @Lock(LockModeType.PESSIMISTIC_WRITE)
    @Query("select r from CampaignRecipient r where r.id=:id")
    Optional<CampaignRecipient> lock(long id);
    @Query("select r.userId from CampaignRecipient r where r.tokenHash=:hash")
    Optional<Long> ownerOfToken(String hash);
    interface Total {
        CampaignRecipient.Status getStatus();
        long getTotal();
    }
    @Query("select r.status as status,count(r) as total from CampaignRecipient r where r.campaignId=:id group by r.status")
    List<Total> totals(long id);

    List<CampaignRecipient> findByCampaignIdAndStatusOrderByIdDesc(long campaignId, CampaignRecipient.Status status,
                                                                   Pageable page);
}
