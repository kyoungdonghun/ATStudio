package com.atstudio.atstudio.service.campaign;

import com.atstudio.atstudio.repository.UserRepository;
import com.atstudio.atstudio.service.mail.OperationalMailSender;
import com.atstudio.atstudio.service.B2TrialWorker;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Isolation;
import org.springframework.transaction.annotation.Propagation;
import org.springframework.transaction.annotation.Transactional;

import java.security.SecureRandom;
import java.util.Base64;
import java.util.Optional;

@Service
class CampaignDelivery extends B2TrialWorker {
    private final CampaignRecipientRepository recipients;
    private final MailCampaignRepository campaigns;
    private final CampaignAudience audience;
    private final UserRepository users;
    private final String contact;
    private final SecureRandom random = new SecureRandom();
    CampaignDelivery(CampaignRecipientRepository recipients, MailCampaignRepository campaigns, CampaignAudience audience,
                     UserRepository users, @Value("${app.mail.billing.contact-email:}") String contact) {
        this.recipients = recipients;
        this.campaigns = campaigns;
        this.audience = audience;
        this.users = users;
        this.contact = contact;
    }

    record Attempt(long id, String unsubscribeToken) {
        @Override public String toString() { return "Campaign mail attempt " + id; }
    }

    @Transactional(propagation = Propagation.REQUIRES_NEW, isolation = Isolation.READ_COMMITTED)
    public Optional<Attempt> claim(long id) {
        var row = recipients.lock(id).orElse(null);
        if (row == null) return Optional.empty();
        if (row.getStatus() != CampaignRecipient.Status.PENDING) return Optional.empty();
        var c = campaigns.findById(row.getCampaignId()).orElseThrow();
        if (CampaignService.blockedInTrial(c.getKind())) return Optional.empty();
        var now = CampaignService.now();
        if (now.toLocalDate().isBefore(c.getSendOn())) return Optional.empty();
        if (!currentMember(row.getUserId()) || now.toLocalDate().isAfter(c.lastSendDate())
                || !audience.stillEligible(c, row.getUserId(), now)) {
            row.finish(CampaignRecipient.Status.SUPPRESSED, now);
            return Optional.empty();
        }
        String token = null;
        if (c.getKind() == MailCampaign.Kind.MARKETING) {
            var bytes = new byte[32];
            random.nextBytes(bytes);
            token = Base64.getUrlEncoder().withoutPadding().encodeToString(bytes);
        }
        row.claim(token == null ? null : MarketingPreferenceService.digest(token), now);
        return Optional.of(new Attempt(row.getId(), token));
    }

    // The durable claim exists before I/O. Serialize this one recipient with account and consent changes.
    @Transactional(propagation = Propagation.REQUIRES_NEW, isolation = Isolation.READ_COMMITTED)
    public void deliver(Attempt attempt, OperationalMailSender sender) {
        var row = recipients.lock(attempt.id()).orElseThrow();
        if (row.getStatus() != CampaignRecipient.Status.CLAIMED) return;
        var campaign = campaigns.findById(row.getCampaignId()).orElseThrow();
        if (CampaignService.blockedInTrial(campaign.getKind())) return;
        var user = users.findByIdForUpdate(row.getUserId()).orElseThrow();
        var now = CampaignService.now();
        if (!currentMember(user.getId()) || now.toLocalDate().isAfter(campaign.lastSendDate())
                || !audience.stillEligible(campaign, user.getId(), now)) {
            row.finish(CampaignRecipient.Status.SUPPRESSED, now);
            return;
        }
        String kind = campaign.getKind().name();
        String html = CampaignMailContent.html(kind, campaign.getDetails(), campaign.getNoticeId(), attempt.unsubscribeToken(), contact);
        String fingerprint = MarketingPreferenceService.digest("mail-campaign/" + campaign.getId() + "/member/" + user.getId());
        try {
            sender.send(user.getEmail(), fingerprint, CampaignMailContent.subject(kind), html);
            row.finish(CampaignRecipient.Status.ACCEPTED, CampaignService.now());
        } catch (RuntimeException ambiguous) {
            row.finish(CampaignRecipient.Status.UNKNOWN, CampaignService.now());
        }
    }
}
