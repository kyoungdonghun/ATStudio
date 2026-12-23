package com.atstudio.atstudio.service;

import com.atstudio.atstudio.entity.PaymentOrder;
import com.atstudio.atstudio.entity.UserSubscription;
import java.time.LocalDate;

/** Optional candidate hooks, participating in the enclosing payment transaction. */
public interface PeriodGrant {
    void check(UserSubscription period);
    void bind(PaymentOrder order, UserSubscription period, LocalDate effectiveOn, LocalDate endsOn);
}
