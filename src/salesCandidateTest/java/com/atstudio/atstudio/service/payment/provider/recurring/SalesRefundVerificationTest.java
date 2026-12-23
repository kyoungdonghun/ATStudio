package com.atstudio.atstudio.service.payment.provider.recurring;

import com.atstudio.atstudio.config.PaymentProperties;
import com.atstudio.atstudio.service.payment.provider.refund.PaymentRefundProviderCommand;
import com.fasterxml.jackson.databind.ObjectMapper;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.CsvSource;

import java.net.http.*;
import java.math.BigDecimal;
import static org.junit.jupiter.api.Assertions.*;
import static org.mockito.Mockito.*;

class SalesRefundVerificationTest {
    private static final String JSON = """
            {"paymentKey":"pay","orderId":"order","lastTransactionKey":"tx","status":"PARTIAL_CANCELED",
             "totalAmount":1000,"balanceAmount":600,"currency":"KRW",
             "cancels":[{"cancelAmount":100,"cancelStatus":"DONE","transactionKey":"old","cancelReason":"prior"},
             {"cancelAmount":300,"cancelStatus":"DONE","transactionKey":"tx","cancelReason":"case-1"}]}
            """;

    private PaymentRefundProviderCommand command(boolean lookup) {
        return new PaymentRefundProviderCommand("pay","order",BigDecimal.valueOf(300),"case-1","idem",
                new PaymentRefundProviderCommand.Verification(BigDecimal.valueOf(1000),BigDecimal.valueOf(600),lookup,
                        java.util.Map.of("old", BigDecimal.valueOf(100))));
    }

    @ParameterizedTest
    @CsvSource({"pay,other","order,bad","DONE,FAILED","300,301","600,601","case-1,case-2",
            "PARTIAL_CANCELED,CANCELED","old,tx","lastTransactionKey,missing","1000,900",
            "KRW,USD","old,replaced"})
    void rejectsAmbiguity(String field, String bad) throws Exception {
        assertFalse(RefundVerification.matches(command(false),
                new ObjectMapper().readTree(JSON.replace(field,bad))));
    }

    @Test void rejectsBalancedSubstitutionOfPriorTransactions() throws Exception {
        var tree = new ObjectMapper().readTree(JSON);
        var prior = (com.fasterxml.jackson.databind.node.ObjectNode) tree.path("cancels").get(0);
        prior.put("transactionKey", "tx").put("cancelReason", "case-1").put("cancelAmount", 300);
        var last = (com.fasterxml.jackson.databind.node.ObjectNode) tree.path("cancels").get(1);
        last.put("transactionKey", "replaced").put("cancelReason", "other").put("cancelAmount", 100);
        assertFalse(RefundVerification.matches(command(true), tree));
        last.put("transactionKey", "old");
        assertTrue(RefundVerification.matches(command(true), tree));
    }

    @Test void providerUsesOnlyGetForRecovery() throws Exception {
        var config = new PaymentProperties();
        config.getToss().setSecretKey("synthetic");
        HttpClient http = mock(HttpClient.class);
        var provider = new TossBillingProvider(config) {
            @Override protected HttpClient httpClient() { return http; }
        };
        @SuppressWarnings("unchecked")
        HttpResponse<String> response = mock(HttpResponse.class);
        when(response.statusCode()).thenReturn(200);
        when(response.body()).thenReturn(JSON, JSON.replace("case-1","other"),
                JSON.replace("\"currency\"", "\"currency\":\"USD\",\"currency\""), JSON + "{}");
        when(http.send(any(), org.mockito.ArgumentMatchers.<HttpResponse.BodyHandler<String>>any())).thenReturn(response);
        assertTrue(provider.cancelPayment(command(true)).success());
        assertTrue(provider.cancelPayment(command(true)).pendingConfirmation());
        assertTrue(provider.cancelPayment(command(true)).pendingConfirmation());
        assertTrue(provider.cancelPayment(command(true)).pendingConfirmation());
        verify(http,times(4)).send(argThat(r -> r.method().equals("GET")), any());
    }
}
