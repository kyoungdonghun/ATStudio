import com.atstudio.atstudio.config.PaymentProperties;
import com.atstudio.atstudio.service.payment.provider.recurring.*;
import com.atstudio.atstudio.service.payment.provider.refund.PaymentRefundProviderCommand;
import com.fasterxml.jackson.databind.ObjectMapper;
import java.io.*;
import java.math.BigDecimal;
import java.net.URI;
import java.net.http.*;
import java.nio.charset.StandardCharsets;
import java.time.*;
import java.util.*;

/** One new merchant TEST fixture. No app bootstrap, checkout, database, email, scheduler or real card. */
public final class TossNoticeTrial {
    private static final BigDecimal AMOUNT = BigDecimal.valueOf(1000);
    private static final String API = "https://api.tosspayments.com/v1/billing/";
    private static final ObjectMapper JSON = new ObjectMapper();

    private static HttpResponse<String> post(String path, String auth, Map<String, Object> body,
                                             boolean forcedRejection) throws Exception {
        var request = HttpRequest.newBuilder(URI.create(API + path)).header("Authorization", auth)
                .header("Content-Type", "application/json").timeout(Duration.ofSeconds(15));
        if (forcedRejection) {
            request.header("TossPayments-Test-Code", "REJECT_CARD_PAYMENT");
            request.header("Idempotency-Key", UUID.randomUUID().toString());
        }
        return HttpClient.newBuilder().connectTimeout(Duration.ofSeconds(8)).followRedirects(HttpClient.Redirect.NEVER)
                .build().send(request.POST(HttpRequest.BodyPublishers.ofString(JSON.writeValueAsString(body))).build(),
                        HttpResponse.BodyHandlers.ofString());
    }

    private static void verified(boolean condition, String stage) {
        if (!condition) throw new IllegalStateException(stage);
        System.out.println("WI009 " + stage);
    }

    public static void main(String[] args) {
        try {
            run();
        } catch (Exception failure) {
            System.exit(1); // Provider exception messages may contain identifiers.
        }
    }

    private static void run() throws Exception {
        var in = new BufferedReader(new InputStreamReader(System.in, StandardCharsets.UTF_8));
        String secret = in.readLine(), order = in.readLine();
        if (secret == null || !secret.matches("test_sk_[A-Za-z0-9_-]+") || order == null
                || !order.matches("ATS-WI009-[a-f0-9]{32}") || in.readLine() != null) throw new IllegalArgumentException();
        String auth = "Basic " + Base64.getEncoder().encodeToString((secret + ":").getBytes(StandardCharsets.UTF_8));
        var config = new PaymentProperties();
        config.getToss().setSecretKey(secret);
        var adapter = new TossBillingProvider(config);
        String customer = UUID.randomUUID().toString();
        // Public synthetic card and identity example from the official billing integration guide.
        var issue = post("authorizations/card", auth, Map.of("cardNumber", "4330123412341234",
                "cardExpirationYear", Integer.toString((Year.now().getValue() + 2) % 100),
                "cardExpirationMonth", "07", "cardPassword", "12", "customerIdentityNumber", "881212",
                "customerKey", customer), false);
        var issued = JSON.readTree(issue.body());
        String key = issued.path("billingKey").asText("");
        verified(issue.statusCode() == 200 && customer.equals(issued.path("customerKey").asText())
                && key.matches("[A-Za-z0-9_=.~-]+"), "BILLING_KEY_ISSUED");
        try {
            exercisePayment(adapter, key, auth, customer, order);
        } finally {
            // Delete only this disposable, freshly issued TEST key. Never repeat a monetary request.
            verified(adapter.cancelAgreement(new BillingAgreementCancelCommand(key)).success(), "BILLING_KEY_DELETED");
        }
    }

    private static void exercisePayment(TossBillingProvider adapter, String key, String auth,
                                        String customer, String order) throws Exception {
        var declined = post(key, auth, Map.of("amount", AMOUNT, "customerKey", customer,
                "orderId", order + "-fail", "orderName", "ATStudio TEST"), true);
        verified(declined.statusCode() == 403 && "REJECT_CARD_PAYMENT".equals(
                JSON.readTree(declined.body()).path("code").asText()), "FORCED_DECLINE");
        var charged = adapter.charge(new BillingChargeCommand(key, customer, order, "ATStudio TEST", AMOUNT,
                null, null, UUID.randomUUID().toString()));
        verified(charged.success(), "CHARGE_SUCCEEDED");
        var found = adapter.findPaymentByOrderId(order);
        verified(found.providerDone() && order.equals(found.orderId()) && AMOUNT.compareTo(found.totalAmount()) == 0
                && "KRW".equals(found.currency()) && charged.transactionId().equals(found.transactionId()), "LOOKUP_DONE");
        var refund = adapter.cancelPayment(new PaymentRefundProviderCommand(found.transactionId(), order, AMOUNT,
                "ATStudio TEST fixture close", UUID.randomUUID().toString()));
        verified(refund.success() && !refund.pendingConfirmation(), "REFUND_SUCCEEDED");
        var finalState = adapter.findPaymentByOrderId(order);
        verified(finalState.found() && "CANCELED".equals(finalState.status()) && order.equals(finalState.orderId())
                && charged.transactionId().equals(finalState.transactionId()), "LOOKUP_CANCELED");
    }
}
