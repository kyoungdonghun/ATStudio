package com.atstudio.atstudio.service.mail;

import com.atstudio.atstudio.config.B2TestRelease;
import com.atstudio.atstudio.config.PaymentProperties;
import com.atstudio.atstudio.entity.BillingMailNotice.Status;
import com.fasterxml.jackson.databind.DeserializationFeature;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.fasterxml.jackson.databind.ObjectReader;
import lombok.RequiredArgsConstructor;
import org.springframework.context.ApplicationContext;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.scheduling.annotation.ScheduledAnnotationBeanPostProcessor;
import org.springframework.transaction.PlatformTransactionManager;
import org.springframework.transaction.support.TransactionSynchronizationManager;
import org.springframework.transaction.support.TransactionTemplate;

import java.io.IOException;
import java.sql.ResultSet;
import java.sql.SQLException;
import java.time.Instant;
import java.time.LocalDate;
import java.time.LocalDateTime;
import java.time.OffsetDateTime;
import java.time.ZoneId;
import java.time.format.DateTimeParseException;
import java.time.temporal.ChronoUnit;

import static com.atstudio.atstudio.service.mail.BillingMailEvent.Kind.PAYMENT_SUCCEEDED;

/**
 * Deliberately unregistered. A future restricted TEST entry must supply the independently
 * approved adult, order and Gmail address. Never derive the permission from the queue.
 */
@RequiredArgsConstructor
public final class SalesTestReceipt {
    private static final ZoneId KST = ZoneId.of("Asia/Seoul");
    private static final ObjectReader JSON = new ObjectMapper().reader()
            .with(DeserializationFeature.FAIL_ON_READING_DUP_TREE_KEY)
            .with(DeserializationFeature.FAIL_ON_TRAILING_TOKENS);
    private final ApplicationContext context;
    private final PaymentProperties payment;
    private final JdbcTemplate db;
    private final PlatformTransactionManager transactions;
    private final BillingMailOutbox outbox;
    private final BillingMailDispatcher dispatcher;

    public Status dispatch(long adultId, String order, String gmail) {
        var toss = payment.getToss();
        require(!TransactionSynchronizationManager.isActualTransactionActive() && !B2TestRelease.packaged()
                && "false".equals(context.getEnvironment().getProperty("app.background-tasks.enabled"))
                && context.getBeanNamesForType(ScheduledAnnotationBeanPostProcessor.class).length == 0
                && toss != null && toss.getClientKey() != null && toss.getClientKey().matches("test_ck_[A-Za-z0-9_-]+")
                && toss.getSecretKey() != null && toss.getSecretKey().matches("test_sk_[A-Za-z0-9_-]+")
                && adultId > 0 && order != null && order.matches("ATS-BILL-[0-9]{8}-[A-F0-9]{8}")
                && BillingMailOutbox.singleMailbox(gmail) && gmail.matches("[A-Za-z0-9._%+-]{1,64}@gmail\\.com"));
        String details = "[TEST] 시험 결제이며 실제 청구나 자동 갱신은 발생하지 않습니다.\n"
                + "개인 STANDARD 월간 9,900원\n주문번호 " + order;
        String fingerprint = new BillingMailEvent(adultId, PAYMENT_SUCCEEDED, order, details).fingerprint();
        var claimed = new TransactionTemplate(transactions).execute(tx -> {
            long id = lockReceipt(adultId, order, gmail, fingerprint);
            var delivery = outbox.claimInTransaction(id).orElseThrow(SalesTestReceipt::refused);
            require(delivery.kind() == PAYMENT_SUCCEEDED && fingerprint.equals(delivery.fingerprint())
                    && gmail.equals(delivery.recipient()));
            return delivery;
        });
        // Commit the claim first. Use only verified TEST fields, never arbitrary queued text.
        return dispatcher.deliverClaimed(claimed, details);
    }

    private long lockReceipt(long adultId, String order, String gmail, String fingerprint) {
        return db.query("""
                SELECT n.id,n.event_key,n.fingerprint,u.email,o.order_id,o.provider_payload,o.pg_transaction_id,
                       b.pg_transaction_id AS payment_tx,q.order_id AS quote_order,p.order_id AS paid_order,
                       q.quote_id,c.quote_id AS consent_quote,r.quote_id AS period_quote,
                       s.name AS plan,q.plan_name AS quoted_plan,p.plan_name AS paid_plan,
                       o.currency,q.currency AS quoted_currency,p.currency AS paid_currency,
                       q.user_type AS quoted_type,p.user_type AS paid_type,p.purpose,
                       q.billing_cycle AS quoted_cycle,p.billing_cycle AS paid_cycle,
                       p.approved_at,p.starts_on,p.ends_on,p.confirmed_kst,c.accepted_at
                FROM billing_mail_notices n
                JOIN users u ON u.id=n.user_id AND u.is_verified AND NOT u.is_deleted
                     AND u.user_type='INDIVIDUAL' AND u.role='USER'
                JOIN payment_orders o ON o.order_id=n.event_key AND o.user_id=u.id
                JOIN subscriptions s ON s.id=o.subscription_id AND s.name='STANDARD' AND s.user_type=u.user_type
                JOIN subscription_payments b ON b.payment_order_id=o.id AND b.payment_status='DONE'
                     AND b.user_id=u.id AND b.subscription_id=s.id AND b.billing_cycle=o.billing_cycle
                     AND b.amount=o.amount AND b.provider=o.provider AND b.pg_transaction_id=o.pg_transaction_id
                     AND b.user_subscription_id=o.user_subscription_id AND b.billing_agreement_id=o.billing_agreement_id
                JOIN billing_agreements a ON a.id=b.billing_agreement_id AND a.user_id=u.id AND a.provider=o.provider
                JOIN user_subscriptions us ON us.id=b.user_subscription_id AND us.user_id=u.id
                JOIN sales_order_quote q ON q.order_id=o.order_id AND q.user_id=u.id AND q.subscription_id=s.id
                     AND q.plan_name=s.name AND q.user_type=u.user_type AND q.billing_cycle=o.billing_cycle
                     AND q.currency=o.currency AND q.amount=o.amount AND q.monthly_list_price=o.amount
                     AND q.next_amount=o.amount AND q.expires_at=o.expires_at
                JOIN sales_order_consent c ON c.quote_id=q.quote_id AND c.confirmation_mask=31 AND c.renewal_accepted
                     AND q.quoted_at<=c.accepted_at AND c.accepted_at<q.expires_at
                JOIN sales_order_period r ON r.quote_id=q.quote_id AND r.user_subscription_id=b.user_subscription_id
                JOIN sales_payment_period p ON p.order_id=o.order_id AND p.user_id=u.id AND p.subscription_id=s.id
                     AND p.plan_name=s.name AND p.user_type=u.user_type AND p.billing_cycle=o.billing_cycle
                     AND p.amount=o.amount AND p.currency=o.currency AND p.purpose=o.purpose
                     AND p.monthly_list_price=q.monthly_list_price
                     AND p.user_subscription_id=b.user_subscription_id AND p.starts_on=r.starts_on
                     AND p.ends_on=r.ends_on AND p.ends_on=q.next_date
                WHERE n.fingerprint=? AND n.status='PENDING' AND n.kind='PAYMENT_SUCCEEDED'
                  AND u.id=? AND o.order_id=? AND o.status='DONE' AND o.purpose='SUBSCRIBE'
                  AND o.provider='TOSS' AND o.provider_attempt=1 AND o.confirmed_at IS NOT NULL
                  AND o.amount=9900 AND o.currency='KRW' AND o.billing_cycle='MONTHLY'
                FOR UPDATE
                """, rs -> {
            require(rs.next() && fingerprint.equals(rs.getString("fingerprint")) && gmail.equals(rs.getString("email")));
            // MySQL's utf8mb4_unicode_ci joins can match different case, accents or trailing spaces.
            exact(rs, order, "event_key", "order_id", "quote_order", "paid_order");
            exact(rs, rs.getString("quote_id"), "consent_quote", "period_quote");
            exact(rs, rs.getString("pg_transaction_id"), "payment_tx");
            exact(rs, "STANDARD", "plan", "quoted_plan", "paid_plan");
            exact(rs, "KRW", "currency", "quoted_currency", "paid_currency");
            exact(rs, "INDIVIDUAL", "quoted_type", "paid_type");
            exact(rs, "MONTHLY", "quoted_cycle", "paid_cycle");
            exact(rs, "SUBSCRIBE", "purpose");
            long id = rs.getLong("id");
            var approval = approval(rs.getString("provider_payload"), order, rs.getString("pg_transaction_id"));
            var korea = approval.atZoneSameInstant(KST).toLocalDateTime();
            var confirmed = rs.getObject("confirmed_kst", LocalDateTime.class);
            require(approval.toString().equals(rs.getString("approved_at"))
                    && !rs.getObject("accepted_at", LocalDateTime.class).isAfter(korea)
                    && !confirmed.isBefore(korea.truncatedTo(ChronoUnit.MICROS))
                    && !confirmed.isAfter(LocalDateTime.now(KST))
                    && korea.toLocalDate().equals(rs.getObject("starts_on", LocalDate.class))
                    && korea.toLocalDate().plusMonths(1).equals(rs.getObject("ends_on", LocalDate.class))
                    && !rs.next());
            return id;
        }, fingerprint, adultId, order);
    }

    private static void exact(ResultSet row, String expected, String... columns) throws SQLException {
        require(expected != null && !expected.isBlank() && expected.equals(expected.strip()));
        for (String column : columns) require(expected.equals(row.getString(column)));
    }

    private static OffsetDateTime approval(String payload, String order, String transaction) {
        require(payload != null && transaction != null && !transaction.isBlank());
        try {
            var root = JSON.readTree(payload);
            require(root != null && order.equals(root.path("orderId").textValue())
                    && transaction.equals(root.path("paymentKey").textValue())
                    && ("CARD".equals(root.path("method").textValue()) || "카드".equals(root.path("method").textValue()))
                    && (!root.has("currency") || "KRW".equals(root.path("currency").textValue()))
                    && "DONE".equals(root.path("status").textValue()) && !root.hasNonNull("code")
                    && root.path("totalAmount").isIntegralNumber() && root.path("totalAmount").canConvertToInt()
                    && root.path("totalAmount").intValue() == 9900 && root.path("approvedAt").isTextual());
            var approved = OffsetDateTime.parse(root.path("approvedAt").textValue());
            require(!approved.toInstant().isAfter(Instant.now()));
            return approved;
        } catch (IOException | DateTimeParseException invalid) {
            throw refused();
        }
    }

    private static void require(boolean valid) {
        if (!valid) throw refused();
    }

    private static IllegalStateException refused() {
        return new IllegalStateException("Single TEST receipt unavailable or already claimed");
    }
}
