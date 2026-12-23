package com.atstudio.atstudio.controller;

import com.atstudio.atstudio.common.dto.ResponseDTO;
import com.atstudio.atstudio.security.CustomUserDetails;
import com.atstudio.atstudio.service.SalesOrderEvidence;
import com.fasterxml.jackson.annotation.JsonCreator;
import com.fasterxml.jackson.annotation.JsonProperty;
import jakarta.validation.Valid;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.NotNull;
import jakarta.validation.constraints.Size;
import lombok.RequiredArgsConstructor;
import org.springframework.http.ResponseEntity;
import org.springframework.security.core.annotation.AuthenticationPrincipal;
import org.springframework.web.bind.annotation.*;

import java.util.List;

@RestController
@RequiredArgsConstructor
@org.springframework.context.annotation.Conditional(com.atstudio.atstudio.config.SalesDomain.class)
public class PurchaseConsentController {
    private final SalesOrderEvidence evidence;

    public record Request(@NotBlank @Size(max = 100) String orderId, @NotBlank @Size(max = 36) String quoteId,
                          @NotNull @Size(min = 5, max = 5) List<Boolean> confirmations, boolean renewalAccepted) {
        // Keep Jackson from coercing a nonzero number or a string into affirmative consent.
        @JsonCreator
        static Request fromJson(@JsonProperty("orderId") String orderId, @JsonProperty("quoteId") String quoteId,
                                @JsonProperty("confirmations") List<?> confirmations,
                                @JsonProperty("renewalAccepted") Object renewalAccepted) {
            return new Request(orderId, quoteId,
                    confirmations == null ? null : confirmations.stream().map(Boolean.TRUE::equals).toList(),
                    Boolean.TRUE.equals(renewalAccepted));
        }
    }

    @PostMapping("/api/payments/billing-agreements/consent")
    public ResponseEntity<ResponseDTO<String>> accept(@AuthenticationPrincipal CustomUserDetails principal,
                                                     @Valid @RequestBody Request request) {
        evidence.accept(principal.getId(), request.orderId(), request.quoteId(),
                request.confirmations(), request.renewalAccepted());
        return ResponseEntity.ok(ResponseDTO.<String>withSingleData()
                .message("Purchase terms accepted").data(request.quoteId()).build());
    }
}
