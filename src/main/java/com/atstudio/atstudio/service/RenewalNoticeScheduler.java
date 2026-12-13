package com.atstudio.atstudio.service;

import com.atstudio.atstudio.repository.BillingAgreementRepository;
import lombok.RequiredArgsConstructor;
import org.springframework.boot.autoconfigure.condition.ConditionalOnProperty;
import org.springframework.data.domain.PageRequest;
import org.springframework.scheduling.annotation.Scheduled;
import org.springframework.stereotype.Component;

import java.time.LocalDate;
import java.util.List;

@Component
@RequiredArgsConstructor
@ConditionalOnProperty(name = "app.mail.billing.enabled", havingValue = "true")
class RenewalNoticeScheduler extends B2TrialWorker {
    private final BillingAgreementRepository agreements;
    private final RenewalNoticeService notices;

    @Scheduled(cron = "0 5 * * * *", zone = "${app.payment.scheduler-zone:Asia/Seoul}")
    public void captureUpcoming() {
        LocalDate due = notices.reminderDueDate();
        long cursor = 0;
        List<Long> page;
        do {
            page = agreements.findReminderIds(due, cursor, PageRequest.of(0, 100));
            for (long id : page) {
                forAgreement(id, () -> { notices.capture(id, due); return null; }, null);
                cursor = id;
            }
        } while (page.size() == 100);
    }
}
