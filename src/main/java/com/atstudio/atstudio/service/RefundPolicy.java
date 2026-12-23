package com.atstudio.atstudio.service;

import com.atstudio.atstudio.dto.payment.AdminPaymentRefundCreateRequest;
import com.atstudio.atstudio.common.exception.BUSINESS_ERROR;
import com.atstudio.atstudio.common.exception.BusinessException;
import com.atstudio.atstudio.entity.PaymentRefund;
import com.atstudio.atstudio.entity.User;
import com.atstudio.atstudio.entity.enums.UserRole;
import com.atstudio.atstudio.repository.UserRepository;
import com.atstudio.atstudio.security.CustomUserDetails;
import com.atstudio.atstudio.service.payment.provider.refund.PaymentRefundProviderCommand;

public interface RefundPolicy {
    final class ManualReview extends RuntimeException {}

    static User requireAdmin(CustomUserDetails actor, UserRepository users) {
        if (actor == null || actor.getId() == null || actor.getRole() != UserRole.ADMIN || !actor.isEnabled()) {
            throw new BusinessException(BUSINESS_ERROR.ADMIN_ROLE_REQUIRED);
        }
        return users.findByIdForUpdate(actor.getId())
                .filter(user -> user.getRole() == UserRole.ADMIN && !user.isDeleted())
                .orElseThrow(() -> new BusinessException(BUSINESS_ERROR.ADMIN_ROLE_REQUIRED));
    }

    void reserve(PaymentRefund refund, AdminPaymentRefundCreateRequest request);
    void lockExecution(Long refundId);
    PaymentRefundProviderCommand command(PaymentRefundTransactionService.RefundExecutionClaim claim);
}
