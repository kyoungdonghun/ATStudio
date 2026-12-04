package com.atstudio.atstudio.entity.enums;

import java.time.LocalDate;

public enum BillingCycle {
    MONTHLY, YEARLY;

    public LocalDate nextBillingDate(LocalDate periodStart) {
        return switch (this) {
            case MONTHLY -> periodStart.plusMonths(1);
            case YEARLY -> periodStart.plusYears(1);
        };
    }
}
