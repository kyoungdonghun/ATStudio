package com.atstudio.atstudio.entity;

import com.atstudio.atstudio.service.mail.BillingMailEvent;
import jakarta.persistence.*;
import lombok.AccessLevel;
import lombok.Getter;
import lombok.NoArgsConstructor;
import java.time.LocalDateTime;

@Entity
@Table(name = "billing_mail_notices", indexes = @Index(name = "idx_billing_mail_pending", columnList = "status,id"))
@Getter
@NoArgsConstructor(access = AccessLevel.PROTECTED)
public class BillingMailNotice {
    public enum Status { PENDING, CLAIMED, ACCEPTED, UNKNOWN, SUPPRESSED }

    @Id @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;
    @Column(nullable = false, unique = true, length = 64)
    private String fingerprint;
    @ManyToOne(fetch = FetchType.LAZY)
    @JoinColumn(name = "user_id")
    private User owner;
    @Column(name = "event_key", nullable = false, length = 240)
    private String eventKey;
    @Enumerated(EnumType.STRING) @Column(nullable = false, length = 32)
    private BillingMailEvent.Kind kind;
    @Column(nullable = false, length = 1500)
    private String details;
    @Enumerated(EnumType.STRING) @Column(nullable = false, length = 16)
    private Status status;
    @Column(name = "created_at", nullable = false)
    private LocalDateTime createdAt;
    @Column(name = "updated_at", nullable = false)
    private LocalDateTime updatedAt;

    public BillingMailEvent event() {
        return new BillingMailEvent(owner == null ? 0 : owner.getId(), kind, eventKey, details);
    }

    public void refreshReminder(BillingMailEvent current) {
        if (status != Status.PENDING || kind != BillingMailEvent.Kind.RENEWAL_REMINDER
                || !fingerprint.equals(current.fingerprint())) {
            throw new IllegalStateException("Only the same pending reminder can be refreshed");
        }
        details = current.details();
    }

    public void changeStatus(Status status) {
        this.status = status;
        updatedAt = LocalDateTime.now();
    }
}
