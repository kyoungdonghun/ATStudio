package com.atstudio.atstudio.service.campaign;

import jakarta.persistence.*;
import lombok.AccessLevel;
import lombok.Getter;
import lombok.NoArgsConstructor;

import java.time.LocalDateTime;

@Entity
@Table(name = "campaign_recipients", uniqueConstraints = @UniqueConstraint(columnNames = {"campaign_id", "user_id"}),
        indexes = @Index(name = "idx_campaign_recipient_pending", columnList = "status,id"))
@Getter
@NoArgsConstructor(access = AccessLevel.PROTECTED)
public class CampaignRecipient {
    public enum Status { PENDING, CLAIMED, ACCEPTED, UNKNOWN, SUPPRESSED }
    @Id @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;
    @Column(name = "campaign_id", nullable = false)
    private Long campaignId;
    @Column(name = "user_id", nullable = false)
    private Long userId;
    @Enumerated(EnumType.STRING) @Column(nullable = false)
    private Status status;
    @Column(unique = true, length = 64)
    private String tokenHash;
    @Column(nullable = false)
    private LocalDateTime updatedAt;
    void claim(String tokenDigest, LocalDateTime now) {
        tokenHash = tokenDigest;
        finish(Status.CLAIMED, now);
    }
    void finish(Status outcome, LocalDateTime now) {
        status = outcome;
        updatedAt = now;
    }
}
