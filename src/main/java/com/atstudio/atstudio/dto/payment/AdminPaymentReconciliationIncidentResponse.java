package com.atstudio.atstudio.dto.payment;

import com.atstudio.atstudio.service.payment.ProviderSupportReference;

import com.atstudio.atstudio.entity.PaymentReconciliationIncident;
import com.atstudio.atstudio.entity.enums.PaymentProviderType;
import com.atstudio.atstudio.entity.enums.PaymentPurpose;
import com.atstudio.atstudio.entity.enums.PaymentReconciliationIncidentSeverity;
import com.atstudio.atstudio.entity.enums.PaymentReconciliationIncidentStatus;
import com.atstudio.atstudio.entity.enums.PaymentReconciliationIssueType;

import java.math.BigDecimal;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.time.LocalDateTime;
import java.util.HexFormat;

public record AdminPaymentReconciliationIncidentResponse(
        Long id,
        String dedupeKey,
        PaymentReconciliationIssueType issueType,
        PaymentReconciliationIncidentStatus status,
        PaymentReconciliationIncidentSeverity severity,
        Long paymentOrderId,
        Long billingAgreementId,
        Long userId,
        String userNickname,
        String orderId,
        PaymentProviderType provider,
        PaymentPurpose purpose,
        String localStatus,
        String providerStatus,
        BigDecimal localAmount,
        BigDecimal providerAmount,
        String providerReference,
        String failureCode,
        String failureMessage,
        int occurrenceCount,
        LocalDateTime firstDetectedAt,
        LocalDateTime lastDetectedAt,
        LocalDateTime notifiedAt,
        LocalDateTime resolvedAt,
        String resolutionNote,
        LocalDateTime createdAt,
        String revision
) {

    public static AdminPaymentReconciliationIncidentResponse from(PaymentReconciliationIncident incident) {
        return new AdminPaymentReconciliationIncidentResponse(
                incident.getId(),
                incident.getDedupeKey(),
                incident.getIssueType(),
                incident.getStatus(),
                incident.getSeverity(),
                incident.getPaymentOrder() == null ? null : incident.getPaymentOrder().getId(),
                incident.getBillingAgreement() == null ? null : incident.getBillingAgreement().getId(),
                incident.getUser() == null ? null : incident.getUser().getId(),
                incident.getUser() == null ? null : incident.getUser().getNickname(),
                incident.getOrderId(),
                incident.getProvider(),
                incident.getPurpose(),
                incident.getLocalStatus(),
                incident.getProviderStatus(),
                incident.getLocalAmount(),
                incident.getProviderAmount(),
                ProviderSupportReference.from(incident.getProviderTransactionId()),
                incident.getFailureCode(),
                ProviderSupportReference.sanitizeFreeText(incident.getFailureMessage()),
                incident.getOccurrenceCount(),
                incident.getFirstDetectedAt(),
                incident.getLastDetectedAt(),
                incident.getNotifiedAt(),
                incident.getResolvedAt(),
                ProviderSupportReference.sanitizeFreeText(incident.getResolutionNote()),
                incident.getCreatedAt(),
                revisionOf(incident)
        );
    }

    // DATETIME can have second precision. Include the editable values and detection count
    // so a second operator cannot overwrite a same-second note or a new detection.
    public static String revisionOf(PaymentReconciliationIncident incident) {
        String note = incident.getResolutionNote();
        String snapshot = incident.getId() + "|" + incident.getUpdatedAt() + "|" + incident.getStatus()
                + "|" + incident.getOccurrenceCount() + "|" + (note == null ? -1 : note.length()) + "|" + note;
        try {
            byte[] digest = MessageDigest.getInstance("SHA-256").digest(snapshot.getBytes(StandardCharsets.UTF_8));
            return HexFormat.of().formatHex(digest);
        } catch (NoSuchAlgorithmException exception) {
            throw new IllegalStateException("SHA-256 is unavailable.", exception);
        }
    }
}
