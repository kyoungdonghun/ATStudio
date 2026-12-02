package com.atstudio.atstudio.service.campaign;

import com.atstudio.atstudio.service.mail.OperationalMailSender;
import lombok.RequiredArgsConstructor;
import org.springframework.boot.autoconfigure.condition.ConditionalOnProperty;
import org.springframework.scheduling.annotation.Scheduled;
import org.springframework.stereotype.Component;

@Component @RequiredArgsConstructor
@org.springframework.boot.autoconfigure.condition.ConditionalOnExpression("!${app.listening.enabled:false}")
@ConditionalOnProperty(prefix = "app.mail.campaigns", name = "dispatch-enabled", havingValue = "true")
public class CampaignDispatcher {
    private final CampaignDelivery delivery;
    private final CampaignAudience audience;
    private final CampaignService campaigns;
    private final OperationalMailSender sender;

    @Scheduled(fixedDelayString = "${app.mail.campaigns.poll-ms:5000}")
    public void dispatch() {
        for (long id : audience.awaitingAudience(CampaignService.now())) {
            campaigns.fixDueAudience(id);
        }
        for (long id : audience.due(CampaignService.now())) {
            delivery.claim(id).ifPresent(attempt -> delivery.deliver(attempt, sender));
        }
    }
}
