package com.atstudio.atstudio.service.mail;

import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.EnumSource;

import static org.assertj.core.api.Assertions.assertThat;

class B2BillingNoticeTest {
    @ParameterizedTest
    @EnumSource(BillingMailEvent.Kind.class)
    void onlyRehearsalMemberBillingReceiptsExplainThatNoMoneyMoved(BillingMailEvent.Kind kind) {
        var delivery = new BillingMailOutbox.Delivery(1, "fixture", "member@example.invalid", kind, "주문 내역");
        assertThat(BillingMailDispatcher.details(delivery, false)).isEqualTo("주문 내역");
        String displayed = BillingMailDispatcher.details(delivery, true);
        if (kind.operatorOnly() || kind.name().startsWith("INQUIRY_")) {
            assertThat(displayed).isEqualTo("주문 내역");
        } else {
            assertThat(displayed).startsWith("[가오픈 시험 결제]").endsWith("주문 내역");
        }
    }
}
