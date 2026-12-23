package com.atstudio.atstudio.controller;

import com.atstudio.atstudio.dto.payment.AdminPaymentRefundCreateRequest;
import com.atstudio.atstudio.service.SalesRefundPolicy;
import com.atstudio.atstudio.common.dto.ResponseDTO;
import lombok.RequiredArgsConstructor;
import org.springframework.security.access.prepost.PreAuthorize;
import org.springframework.web.bind.annotation.*;

@RestController
@RequiredArgsConstructor
@org.springframework.context.annotation.Conditional(com.atstudio.atstudio.config.SalesDomain.class)
public class SalesRefundController {
    private final SalesRefundPolicy policy;

    @PostMapping("/api/admin/payments/refund-preview/{paymentId}/annual")
    @PreAuthorize("hasRole('ADMIN')")
    public ResponseDTO<SalesRefundPolicy.Quote> annual(@PathVariable long paymentId,
                                          @RequestBody AdminPaymentRefundCreateRequest.Review review) {
        return ResponseDTO.<SalesRefundPolicy.Quote>withSingleData().data(policy.preview(paymentId, review)).build();
    }
}
