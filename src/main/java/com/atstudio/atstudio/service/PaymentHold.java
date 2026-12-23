package com.atstudio.atstudio.service;

import com.atstudio.atstudio.entity.UserSubscription;

public interface PaymentHold {
    void check(UserSubscription period);
}
