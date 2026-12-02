package com.atstudio.atstudio.service.campaign;

import jakarta.persistence.*;
import lombok.AccessLevel;
import lombok.Getter;
import lombok.NoArgsConstructor;

import java.time.LocalDate;
import java.time.LocalDateTime;

@Entity
@Table(name = "mail_campaigns", uniqueConstraints = @UniqueConstraint(columnNames = {"kind", "revision"}))
@Getter
@NoArgsConstructor(access = AccessLevel.PROTECTED)
public class MailCampaign {
    public enum Kind { TERMS, ADVERSE_TERMS, PRIVACY, MARKETING }
    public enum Audience { MEMBERS, SUBSCRIBERS, PLAN }
    public enum State { DRAFT, PUBLISHED }

    @Id @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;
    @Enumerated(EnumType.STRING) @Column(nullable = false)
    private Kind kind;
    @Enumerated(EnumType.STRING) @Column(nullable = false)
    private Audience audience;
    private Long planId;
    @Column(nullable = false, length = 80)
    private String revision;
    @Column(nullable = false, length = 120)
    private String title;
    @Column(nullable = false, length = 3200)
    private String details;
    @Column(nullable = false)
    private LocalDate sendOn;
    @Column(nullable = false)
    private LocalDate effectiveOn;
    @Enumerated(EnumType.STRING) @Column(nullable = false)
    private State state;
    @Column(nullable = false)
    private Long createdBy;
    @Column(nullable = false)
    private LocalDateTime createdAt;
    private Long publishedBy;
    private LocalDateTime publishedAt;
    private LocalDateTime audienceFixedAt;
    @Column(unique = true)
    private Long noticeId;

    MailCampaign(CampaignService.Draft draft, String message, long author, LocalDateTime now) {
        kind = draft.kind();
        audience = draft.audience();
        planId = draft.planId();
        revision = draft.revision();
        title = draft.title().strip();
        details = message;
        sendOn = draft.sendOn();
        effectiveOn = draft.effectiveOn();
        state = State.DRAFT;
        createdBy = author;
        createdAt = now;
    }

    void publish(long author, LocalDateTime now, Long article) {
        state = State.PUBLISHED;
        publishedBy = author;
        publishedAt = now;
        noticeId = article;
    }

    void markAudienceFixed(LocalDateTime now) { audienceFixedAt = now; }

    LocalDate lastSendDate() {
        return switch (kind) {
            case ADVERSE_TERMS -> effectiveOn.minusDays(30);
            case TERMS, PRIVACY -> effectiveOn.minusDays(1);
            case MARKETING -> effectiveOn;
        };
    }
}
