package com.atstudio.atstudio.service;

import com.atstudio.atstudio.config.PaymentProperties;
import com.atstudio.atstudio.entity.*;
import com.atstudio.atstudio.entity.enums.*;
import com.atstudio.atstudio.repository.BillingAgreementRepository;
import com.atstudio.atstudio.service.mail.BillingMailEvent;
import java.io.*;
import java.lang.reflect.Proxy;
import java.math.BigDecimal;
import java.nio.charset.StandardCharsets;
import java.time.LocalDate;
import java.time.ZoneId;
import java.util.*;

/** Offline sales fixtures using the candidate's actual event factories and member mail renderer. */
public final class BillingNoticeFixture {
    public static void main(String[] args) throws IOException {
        String contact = new BufferedReader(new InputStreamReader(System.in, StandardCharsets.UTF_8)).readLine();
        if (contact == null || !contact.matches("[A-Za-z0-9._%+-]{1,64}@gmail\\.com")) {
            throw new IllegalArgumentException("Invalid contact");
        }
        LocalDate date = LocalDate.now(ZoneId.of("Asia/Seoul"));
        LocalDate due = date.plusDays(3);
        User user = User.builder().id(92009L).build();
        BigDecimal price = BigDecimal.valueOf(9900);
        Subscription plan = Subscription.builder().id(92010L).name("시험용 이용권 (실제 청구 없음)")
                .priceMonthly(price).priceYearly(BigDecimal.valueOf(99000)).build();
        var current = UserSubscription.builder().id(92011L).user(user).subscription(plan)
                .billingCycle(BillingCycle.MONTHLY).startedAt(due.minusMonths(1)).expiresAt(due).build();
        var agreement = BillingAgreement.builder().id(92012L).user(user).nextBillingAt(due)
                .status(BillingAgreementStatus.ACTIVE).build();
        var order = PaymentOrder.builder().id(92013L).orderId("AT-MAIL-TEST-SYNTHETIC")
                .purpose(PaymentPurpose.SUBSCRIBE).user(user).subscription(plan)
                .billingCycle(BillingCycle.MONTHLY).amount(price).build();
        var refund = PaymentRefund.builder().id(92014L).user(user).paymentOrder(order).amount(price).build();
        var events = new ArrayList<BillingMailEvent>();
        events.add(BillingNotices.payment(order, current, agreement, false, false));
        events.add(BillingNotices.change(current, agreement, "synthetic-change", "다음 갱신 이용권 변경 예약"));
        var repository = (BillingAgreementRepository) Proxy.newProxyInstance(
                BillingAgreementRepository.class.getClassLoader(), new Class<?>[]{BillingAgreementRepository.class},
                (proxy, method, params) -> {
                    if (method.getName().equals("findReminderSubscription") && due.equals(params[0])
                            && agreement.getId().equals(params[1])) return Optional.of(current);
                    throw new IllegalStateException("Unexpected fixture operation");
                });
        new RenewalNoticeService(repository, new PaymentProperties(), e -> events.add((BillingMailEvent)e))
                .capture(agreement.getId(), due);
        events.add(BillingNotices.renewalFailure(order, due.plusDays(3), due.plusDays(1), false));
        events.add(BillingNotices.renewalFailure(order, due.plusDays(3), null, true));
        events.add(BillingNotices.refund(refund));
        events.add(BillingNotices.cancellation(user.getId(), current));
        var encoder = Base64.getEncoder();
        for (var e : events) {
            String[] fields = {e.kind().name(), e.kind().subject(), e.kind().html(e.details(), contact), e.fingerprint()};
            System.out.println(String.join(" ", Arrays.stream(fields)
                    .map(s -> encoder.encodeToString(s.getBytes(StandardCharsets.UTF_8))).toList()));
        }
    }
}
