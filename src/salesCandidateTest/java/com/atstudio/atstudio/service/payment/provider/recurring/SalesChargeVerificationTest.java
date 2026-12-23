package com.atstudio.atstudio.service.payment.provider.recurring;

import com.atstudio.atstudio.config.PaymentProperties;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.ValueSource;

import java.math.BigDecimal;
import java.net.http.HttpClient;
import java.net.http.HttpResponse;

import static org.assertj.core.api.Assertions.*;
import static org.mockito.Mockito.*;

class SalesChargeVerificationTest {
    private static final String ISSUED = """
            {"customerKey":"customer","billingKey":"fixture","method":"CARD"}
            """;
    private final BillingAgreementConfirmCommand issue =
            new BillingAgreementConfirmCommand("fixture-auth","customer");
    private final BillingAgreementCancelCommand remove = new BillingAgreementCancelCommand("fixture");
    private static final String EXACT = """
            {"orderId":"original","paymentKey":"transaction","currency":"KRW","status":"DONE","method":"CARD",
             "approvedAt":"2025-01-31T08:11:00+09:00","totalAmount":1000}
            """;
    private final BillingChargeCommand command = new BillingChargeCommand(
            "synthetic","customer","original","test",BigDecimal.valueOf(1000),null,null,"synthetic");
    private final HttpClient client = mock(HttpClient.class);
    private TossBillingProvider provider;

    @BeforeEach void setup() {
        var config = new PaymentProperties();
        config.getToss().setSecretKey("synthetic");
        provider = new TossBillingProvider(config) {
            @Override protected HttpClient httpClient() { return client; }
            @Override boolean salesCandidate() { return true; }
        };
    }

    private void respond(int status, String json) throws Exception {
        @SuppressWarnings("unchecked")
        HttpResponse<String> response = mock(HttpResponse.class);
        when(response.statusCode()).thenReturn(status);
        when(response.body()).thenReturn(json);
        when(client.send(any(),org.mockito.ArgumentMatchers.<HttpResponse.BodyHandler<String>>any()))
                .thenReturn(response);
    }

    @ParameterizedTest
    @ValueSource(ints={201,202,204,299,500})
    void unexpectedDeleteStatusCannotClearTheKey(int status) throws Exception {
        respond(status,"");
        assertThatThrownBy(() -> provider.cancelAgreement(remove))
                .isInstanceOf(PaymentProviderOutcomeUnknownException.class);
    }

    @Test void deletionRequiresEmpty200OrUnambiguousAlreadyRemoved() throws Exception {
        String removed = "{\"code\":\"ALREADY_REMOVED_BILLING_KEY\",\"message\":\"removed\"}";
        respond(200,"");
        assertThat(provider.cancelAgreement(remove).success()).isTrue();
        respond(400,removed);
        assertThat(provider.cancelAgreement(remove).failureCode()).isEqualTo("ALREADY_REMOVED_BILLING_KEY");
        for (String payload : new String[]{" ", "{}", removed, "{\"code\":\"ERROR\"}"}) {
            respond(200,payload);
            assertThatThrownBy(() -> provider.cancelAgreement(remove))
                    .isInstanceOf(PaymentProviderOutcomeUnknownException.class);
        }
        for (String payload : new String[]{removed.replace("}",",\"billingKey\":\"fixture\"}"),
                removed.replace("{","{\"code\":\"ERROR\","), removed+" {}"}) {
            respond(400,payload);
            assertThatThrownBy(() -> provider.cancelAgreement(remove))
                    .isInstanceOf(PaymentProviderOutcomeUnknownException.class);
        }
    }

    @ParameterizedTest
    @ValueSource(strings={"customerKey:missing", "\"customer\":\"another\"", "billingKey:missing",
            "\"fixture\":false","fixture: ", "fixture: with-padding ", "CARD:TRANSFER", "method:missing",
            "}:,\"customerKey\":\"customer\"}", "}:,\"code\":\"ERROR\"}", "}:} {}"})
    void keyIssueRequiresUnambiguousCustomerAndCard(String swap) throws Exception {
        var pair = swap.split(":",2);
        respond(200,ISSUED.replace(pair[0],pair[1]));
        assertThatThrownBy(() -> provider.confirmAgreement(issue))
                .isInstanceOf(PaymentProviderOutcomeUnknownException.class);
    }

    @Test void acceptsOnlyMatchedKeyIssuanceAndRejectsContradictoryEvidence() throws Exception {
        respond(200,ISSUED);
        assertThat(provider.confirmAgreement(issue).billingKey()).isEqualTo("fixture");
        respond(202,ISSUED);
        assertThatThrownBy(() -> provider.confirmAgreement(issue))
                .isInstanceOf(PaymentProviderOutcomeUnknownException.class);
        respond(400,"{\"code\":\"INVALID_CARD_NUMBER\",\"billingKey\":\"fixture\"}");
        assertThatThrownBy(() -> provider.confirmAgreement(issue))
                .isInstanceOf(PaymentProviderOutcomeUnknownException.class);
        respond(400,"{\"code\":\"INVALID_CARD_NUMBER\"}");
        assertThat(provider.confirmAgreement(issue).success()).isFalse();
        respond(200,EXACT.replace("\"CARD\"","\"카드\""));
        assertThat(provider.charge(command).success()).isTrue();
        respond(200,EXACT.replace("}",",\"customerKey\":\"different\"}"));
        assertThatThrownBy(() -> provider.charge(command))
                .isInstanceOf(PaymentProviderOutcomeUnknownException.class);
    }

    @ParameterizedTest
    @ValueSource(strings={"original:other", "orderId:missing", "transaction: ", "paymentKey:missing",
            "KRW:USD", "currency:missing", "DONE:READY", "DONE:CANCELED", "DONE:UNKNOWN", "status:missing",
            "1000:1000.9", "1000:\"1000\"", "approvedAt:missing", "2025:2099", "2025:bad-date",
            "method:missing","CARD:TRANSFER",
            "1000:1000,\"status\":\"DONE\"", "1000:1000,\"code\":\"error\""})
    void incompleteApprovalCannotBecomeSuccessOnSubmitOrLookup(String swap) throws Exception {
        var pair = swap.split(":",2);
        respond(200,EXACT.replace(pair[0],pair[1]));
        assertThatThrownBy(() -> provider.charge(command)).isInstanceOf(PaymentProviderOutcomeUnknownException.class);
        assertThat(provider.findPaymentByOrderId("original").lookupFailure()).isTrue();
    }

    @ParameterizedTest
    @ValueSource(strings={"ALREADY_PROCESSED_PAYMENT", "DUPLICATED_ORDER_ID", "UNKNOWN", ""})
    void ambiguousClientErrorsDoNotAuthorizeRetry(String code) throws Exception {
        respond(400,"{\"code\":\""+code+"\"}");
        assertThatThrownBy(() -> provider.charge(command)).isInstanceOf(PaymentProviderOutcomeUnknownException.class);
    }

    @Test void definiteDeclineAndApprovedOrderRemainDistinct() throws Exception {
        respond(400,"{\"code\":\"REJECT_CARD_PAYMENT\"}");
        assertThat(provider.charge(command).failureCode()).isEqualTo("REJECT_CARD_PAYMENT");
        respond(409,"{\"code\":\"REJECT_CARD_PAYMENT\"}");
        assertThatThrownBy(() -> provider.charge(command)).isInstanceOf(PaymentProviderOutcomeUnknownException.class);
        respond(200,EXACT);
        assertThat(provider.charge(command).transactionId()).isEqualTo("transaction");
        assertThat(provider.findPaymentByOrderId("original").providerDone()).isTrue();
        verify(client,times(1)).send(argThat(r -> r.method().equals("GET")),any());
    }
}
