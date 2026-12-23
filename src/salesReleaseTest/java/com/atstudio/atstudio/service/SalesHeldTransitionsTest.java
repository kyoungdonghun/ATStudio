package com.atstudio.atstudio.service;

import com.atstudio.atstudio.common.exception.BUSINESS_ERROR;
import com.atstudio.atstudio.common.exception.BusinessException;
import com.atstudio.atstudio.dto.payment.AdminPaymentRefundApproveRequest;
import com.atstudio.atstudio.entity.*;
import com.atstudio.atstudio.entity.enums.PaymentOperationAuditAction;
import com.atstudio.atstudio.entity.enums.PaymentRefundStatus;
import com.atstudio.atstudio.entity.enums.UserRole;
import com.atstudio.atstudio.entity.enums.UserType;
import com.atstudio.atstudio.repository.*;
import com.atstudio.atstudio.security.CustomUserDetails;
import com.atstudio.atstudio.service.auth.PasswordLoginPolicy;
import com.atstudio.atstudio.service.image.CanonicalImageService;
import com.atstudio.atstudio.service.mail.NcpMailTransport;
import com.atstudio.atstudio.service.payment.provider.refund.PaymentRefundProvider;
import com.atstudio.atstudio.service.storage.StorageMutationCoordinator;
import com.atstudio.atstudio.service.storage.StorageService;
import java.time.LocalDateTime;
import java.util.List;
import java.util.Optional;
import org.junit.jupiter.api.Test;
import org.springframework.mail.javamail.JavaMailSender;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.test.util.ReflectionTestUtils;

import static org.junit.jupiter.api.Assertions.*;
import static org.mockito.Mockito.*;

class SalesHeldTransitionsTest {
    @Test void individualCannotApplyOrResubmitCompanyDocumentsEvenWithUserRole() {
        var users = mock(UserRepository.class);
        var certifications = mock(CompanyCertificationRepository.class);
        var documents = mock(CompanyCertificationDocumentRepository.class);
        var audit = mock(CompanyCertificationAuditLogRepository.class);
        var storage = mock(StorageService.class);
        var mutations = mock(StorageMutationCoordinator.class);
        var images = mock(CanonicalImageService.class);
        var service = new CompanyCertificationService(certifications, documents, audit,
                users, storage, mutations, images);
        var actor = mock(CustomUserDetails.class);
        when(actor.getId()).thenReturn(8L);
        when(actor.getRole()).thenReturn(UserRole.USER);
        var individual = User.builder().role(UserRole.USER).userType(UserType.INDIVIDUAL).build();
        when(users.findByIdForUpdate(8L)).thenReturn(Optional.of(individual));

        assertEquals(BUSINESS_ERROR.RESOURCE_NOT_ACCESS,
                assertThrows(BusinessException.class, () -> service.apply(actor, List.of())).getErrorCode());
        assertEquals(BUSINESS_ERROR.RESOURCE_NOT_ACCESS,
                assertThrows(BusinessException.class, () -> service.resubmit(actor, List.of())).getErrorCode());
        verify(users, times(2)).findByIdForUpdate(8L);
        verifyNoInteractions(certifications, documents, audit, storage, mutations, images);
    }

    @Test void refundApprovalRechecksTheAdministratorAndOnlyAuditsOneTransition() {
        var users = mock(UserRepository.class);
        var refunds = mock(PaymentRefundRepository.class);
        var audit = mock(PaymentOperationAuditLogService.class);
        var provider = mock(PaymentRefundProvider.class);
        var transactions = mock(PaymentRefundTransactionService.class);
        var service = new AdminPaymentRefundService(mock(SubscriptionPaymentRepository.class),
                refunds, users, audit, transactions, List.of(provider));
        // Select the sales branch. Approval only uses the static RefundPolicy.requireAdmin check.
        ReflectionTestUtils.setField(service, "refundPolicy", mock(RefundPolicy.class));
        var actor = mock(CustomUserDetails.class);
        when(actor.getId()).thenReturn(9L);
        when(actor.getRole()).thenReturn(UserRole.ADMIN);
        when(actor.isEnabled()).thenReturn(true);
        var admin = User.builder().role(UserRole.ADMIN).build();
        var buyer = User.builder().role(UserRole.USER).build();
        var refund = PaymentRefund.builder().id(42L).user(buyer).subscriptionPayment(mock(SubscriptionPayment.class))
                .paymentOrder(mock(PaymentOrder.class)).build();
        when(refunds.findByIdForUpdate(42L)).thenReturn(Optional.of(refund));
        when(users.findByIdForUpdate(9L)).thenReturn(Optional.of(buyer));
        var request = new AdminPaymentRefundApproveRequest("fixture");
        assertEquals(BUSINESS_ERROR.ADMIN_ROLE_REQUIRED,
                assertThrows(BusinessException.class, () -> service.approveRefund(42L, actor, request)).getErrorCode());
        assertEquals(PaymentRefundStatus.REQUESTED, refund.getStatus());
        verifyNoInteractions(refunds, audit);

        when(users.findByIdForUpdate(9L)).thenReturn(Optional.of(admin));
        var result = service.approveRefund(42L, actor, request).getData();
        assertEquals(PaymentRefundStatus.APPROVED, result.status());
        assertSame(admin, refund.getApprovedBy());
        assertEquals(BUSINESS_ERROR.INVALID_STATE_TRANSITION,
                assertThrows(BusinessException.class, () -> service.approveRefund(42L, actor, request)).getErrorCode());
        assertEquals(PaymentRefundStatus.APPROVED, refund.getStatus());
        verify(audit).recordPaymentRefundEvent(actor, refund, PaymentOperationAuditAction.PAYMENT_REFUND_APPROVED,
                PaymentRefundStatus.REQUESTED, PaymentRefundStatus.APPROVED, "fixture");
        verifyNoMoreInteractions(audit);
        verifyNoInteractions(provider, transactions);
    }

    @Test void resendSkipsUnknownAndRecentRequestsAndReplacesAnOlderLinkOnce() throws Exception {
        var users = mock(UserRepository.class);
        var tokens = mock(EmailVerificationTokenRepository.class);
        var transport = mock(NcpMailTransport.class);
        var smtp = mock(JavaMailSender.class);
        var service = new EmailService(smtp, transport, tokens, mock(PasswordResetTokenRepository.class),
                users, mock(PasswordEncoder.class), mock(PasswordLoginPolicy.class));
        var email = "buyer@example.invalid";
        var user = User.builder().email(email).nickname("fixture").build();
        when(transport.isEnabled()).thenReturn(true);
        service.resendVerification(email);
        verifyNoInteractions(tokens, transport, smtp);
        var previous = mock(EmailVerificationToken.class);
        when(users.findUnverifiedByEmailForUpdate(email)).thenReturn(Optional.of(user));
        when(tokens.findFirstByUserOrderByCreatedAtDesc(user)).thenReturn(Optional.of(previous));
        when(previous.getCreatedAt()).thenReturn(LocalDateTime.now(), LocalDateTime.now().minusMinutes(2));
        service.resendVerification(email);
        verify(tokens, never()).deleteAllByUser(any());
        verify(tokens, never()).save(any());
        verifyNoInteractions(transport, smtp);
        service.resendVerification(email);
        verify(tokens).deleteAllByUser(user);
        verify(tokens).save(argThat(token -> token.getUser() == user && token.getToken() != null));
        verify(transport).submit(any(), eq(email), anyString(), anyString());
        verifyNoInteractions(smtp);
    }
}
