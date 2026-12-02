import com.atstudio.atstudio.config.PaymentProperties;
import com.atstudio.atstudio.service.payment.provider.recurring.*;
import com.atstudio.atstudio.service.payment.provider.refund.PaymentRefundProviderCommand;
import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import java.io.OutputStream;
import java.io.PrintStream;
import java.math.BigDecimal;

/** Single native adapter call. Its private pipe is consumed exclusively by the loopback host. */
public final class HostedTossStep {
    private static final BigDecimal AMOUNT = BigDecimal.valueOf(1000);
    private static final ObjectMapper JSON = new ObjectMapper();

    private static String token(JsonNode fields, String name) {
        String value = fields.path(name).asText("");
        if (!value.matches("[a-zA-Z0-9_=~.\\-]{1,512}")) throw new IllegalArgumentException();
        return value;
    }

    private static String fail(String code) {
        return "ERROR " + (code != null && code.matches("[A-Z_]{2,70}") ? code : "UNKNOWN");
    }

    private static String perform(JsonNode fields) throws Exception {
        String secret = token(fields, "secret");
        String order = token(fields, "order");
        String customer = token(fields, "customer");
        if (!secret.startsWith("test_sk_") || !order.matches("ATS-WI009-H-[a-f0-9]{32}")
                || !customer.matches("ats_wi009_[a-f0-9]{32}")) throw new IllegalArgumentException();
        var config = new PaymentProperties();
        config.getToss().setSecretKey(secret);
        var adapter = new TossBillingProvider(config);
        return switch (fields.path("step").asText()) {
            case "issue" -> {
                var result = adapter.confirmAgreement(new BillingAgreementConfirmCommand(token(fields, "auth"), customer));
                yield result.success() ? "ISSUED " + result.billingKey() : fail(result.failureCode());
            }
            case "charge" -> {
                var result = adapter.charge(new BillingChargeCommand(token(fields, "key"), customer, order,
                        "ATStudio hosted TEST", AMOUNT, null, null, order + "-charge"));
                yield result.success() ? "CHARGED " + result.transactionId() : fail(result.failureCode());
            }
            case "lookup" -> {
                var result = adapter.findPaymentByOrderId(order);
                if (!result.found()) yield fail(result.failureCode());
                JsonNode payload = JSON.readTree(result.providerPayload());
                if (!order.equals(result.orderId()) || !order.equals(payload.path("orderId").asText())
                        || result.totalAmount() == null || AMOUNT.compareTo(result.totalAmount()) != 0
                        || !"KRW".equals(result.currency()) || !("DONE".equals(result.status())
                        || "CANCELED".equals(result.status()))) yield "ERROR LOOKUP_MISMATCH";
                yield result.status() + " " + result.transactionId();
            }
            case "refund" -> {
                String transaction = token(fields, "transaction");
                var result = adapter.cancelPayment(new PaymentRefundProviderCommand(transaction, order, AMOUNT,
                        "ATStudio hosted TEST full refund", order + "-refund"));
                if (!result.success() || result.pendingConfirmation()) yield fail(result.failureCode());
                var payload = JSON.readTree(result.providerPayload());
                yield transaction.equals(payload.path("paymentKey").asText()) && order.equals(payload.path("orderId").asText())
                        && "CANCELED".equals(payload.path("status").asText())
                        && payload.path("totalAmount").asLong(-1) == 1000 && payload.path("balanceAmount").asLong(-1) == 0
                        ? "REFUNDED" : "ERROR REFUND_MISMATCH";
            }
            case "delete" -> {
                var result = adapter.cancelAgreement(new BillingAgreementCancelCommand(token(fields, "key")));
                yield result.success() ? "DELETED" : fail(result.failureCode());
            }
            default -> throw new IllegalArgumentException();
        };
    }

    public static void main(String[] args) {
        PrintStream reply = System.out;
        // The adapter may log provider diagnostics. Keep them out of both parent streams, including startup.
        System.setOut(new PrintStream(OutputStream.nullOutputStream()));
        System.setErr(new PrintStream(OutputStream.nullOutputStream()));
        try {
            String result = perform(JSON.readTree(System.in));
            if (!result.matches("(ISSUED|CHARGED|DONE|CANCELED) [a-zA-Z0-9_=~.\\-]{1,512}|ERROR [A-Z_]{2,70}|REFUNDED|DELETED"))
                throw new IllegalArgumentException();
            reply.println(result);
        } catch (Exception failure) {
            reply.println("ERROR OUTCOME_UNKNOWN");
        }
    }
}
