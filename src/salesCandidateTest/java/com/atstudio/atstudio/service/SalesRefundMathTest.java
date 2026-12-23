package com.atstudio.atstudio.service;

import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.CsvSource;
import java.math.BigDecimal;
import java.time.LocalDate;
import static org.assertj.core.api.Assertions.assertThat;

class SalesRefundMathTest {
    @ParameterizedTest
    @CsvSource({"02-27,0,0,999000","02-28,0,0,899100","03-30,0,0,899100","03-31,0,0,799200",
            "05-04,20000,100000,579300","10-31,0,0,99900","11-30,0,0,0","12-31,0,0,0"})
    void originalMonthBoundaries(String end, long extras, long returned, String expected) {
        var quote = SalesRefundPolicy.calculate(LocalDate.of(2027,1,31), LocalDate.parse("2027-"+end),
                BigDecimal.valueOf(999000),BigDecimal.valueOf(99900),BigDecimal.valueOf(extras),BigDecimal.valueOf(returned));
        assertThat(quote.amount()).isEqualByComparingTo(expected);
    }

    @ParameterizedTest
    @CsvSource({"2024-01-31,2024-02-28,0,0,0,99000", "2024-01-31,2024-02-29,1,0,0,89100",
            "2024-02-29,2024-03-28,0,0,0,99000", "2024-02-29,2024-03-29,1,0,0,89100",
            "2024-02-29,2024-05-30,3,500,1200,67600", "2024-02-29,2025-02-28,12,0,0,0"})
    void leapYear(String start, String end, int months, long extras, long returned, String expected) {
        var quote = SalesRefundPolicy.calculate(LocalDate.parse(start),LocalDate.parse(end),
                BigDecimal.valueOf(99000),BigDecimal.valueOf(9900),BigDecimal.valueOf(extras),BigDecimal.valueOf(returned));
        assertThat(quote.months()).isEqualTo(months);
        assertThat(quote.amount()).isEqualByComparingTo(expected);
    }
}
