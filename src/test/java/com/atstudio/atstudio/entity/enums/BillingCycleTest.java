package com.atstudio.atstudio.entity.enums;

import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.CsvSource;

import java.time.LocalDate;

import static org.assertj.core.api.Assertions.assertThat;

class BillingCycleTest {

    @ParameterizedTest
    @CsvSource({
            "MONTHLY, 2027-01-31, 2027-02-28",
            "MONTHLY, 2028-01-31, 2028-02-29",
            "MONTHLY, 2026-12-04, 2027-01-04",
            "YEARLY, 2028-02-29, 2029-02-28",
            "YEARLY, 2026-12-04, 2027-12-04"
    })
    void nextBillingDateUsesTheCalendarCycle(BillingCycle cycle, LocalDate start, LocalDate expected) {
        assertThat(cycle.nextBillingDate(start)).isEqualTo(expected);
    }
}
