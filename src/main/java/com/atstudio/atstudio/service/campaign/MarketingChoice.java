package com.atstudio.atstudio.service.campaign;

import jakarta.persistence.*;
import lombok.AccessLevel;
import lombok.Getter;
import lombok.NoArgsConstructor;
import org.hibernate.annotations.Immutable;

import java.time.LocalDateTime;

@Entity @Immutable
@Table(name = "marketing_choices", indexes = @Index(name = "idx_marketing_history", columnList = "user_id,id"))
@Getter @NoArgsConstructor(access = AccessLevel.PROTECTED)
class MarketingChoice {
    enum Source { PROFILE, EMAIL_LINK }
    @Id @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;
    @Column(name = "user_id", nullable = false)
    private Long userId;
    @Column(nullable = false)
    private boolean allowed;
    @Column(length = 100)
    private String policyVersion;
    @Enumerated(EnumType.STRING) @Column(nullable = false)
    private Source source;
    @Column(nullable = false)
    private LocalDateTime decidedAt;
    private LocalDateTime expiresAt;

    MarketingChoice(long userId, boolean allowed, String version, Source source, LocalDateTime decidedAt,
                    LocalDateTime expiresAt) {
        this.userId = userId;
        this.allowed = allowed;
        this.policyVersion = version;
        this.source = source;
        this.decidedAt = decidedAt;
        this.expiresAt = expiresAt;
    }
}
