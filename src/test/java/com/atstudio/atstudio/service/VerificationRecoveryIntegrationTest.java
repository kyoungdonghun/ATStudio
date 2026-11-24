package com.atstudio.atstudio.service;

import com.atstudio.atstudio.common.exception.BusinessException;
import com.atstudio.atstudio.config.JpaConfig;
import com.atstudio.atstudio.entity.EmailVerificationToken;
import com.atstudio.atstudio.entity.User;
import com.atstudio.atstudio.repository.EmailVerificationTokenRepository;
import com.atstudio.atstudio.repository.UserRepository;
import com.atstudio.atstudio.service.auth.PasswordLoginPolicy;
import com.atstudio.atstudio.service.mail.NcpMailTransport;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.data.jpa.test.autoconfigure.DataJpaTest;
import org.springframework.context.annotation.Import;
import org.springframework.mail.javamail.JavaMailSender;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.test.context.bean.override.mockito.MockitoBean;
import org.springframework.transaction.annotation.Propagation;
import org.springframework.transaction.annotation.Transactional;

import java.time.LocalDateTime;
import java.util.concurrent.CyclicBarrier;
import java.util.concurrent.Executors;
import java.util.concurrent.TimeUnit;

import static org.assertj.core.api.Assertions.*;
import static org.mockito.ArgumentMatchers.*;
import static org.mockito.Mockito.*;

@DataJpaTest
@Import({JpaConfig.class, EmailService.class})
@Transactional(propagation = Propagation.NOT_SUPPORTED)
class VerificationRecoveryIntegrationTest {
    @Autowired EmailService service;
    @Autowired UserRepository users;
    @Autowired EmailVerificationTokenRepository tokens;
    @MockitoBean JavaMailSender smtp;
    @MockitoBean NcpMailTransport ncp;
    @MockitoBean PasswordEncoder encoder;
    @MockitoBean PasswordLoginPolicy login;

    @Test
    void concurrentExplicitRequestsReplaceExpiredTokenOnceAndVerifiedAccountGetsNoMail() throws Exception {
        User user = users.saveAndFlush(User.builder().nickname("recovery").email("recovery@example.invalid").build());
        tokens.saveAndFlush(EmailVerificationToken.builder().user(user).token("expired")
                .createdAt(LocalDateTime.now().minusDays(2)).expiresAt(LocalDateTime.now().minusDays(1)).build());
        when(ncp.isEnabled()).thenReturn(true);
        CyclicBarrier barrier = new CyclicBarrier(2);
        var executor = Executors.newFixedThreadPool(2);
        try {
            var action = (java.util.concurrent.Callable<Void>) () -> {
                barrier.await(10, TimeUnit.SECONDS);
                service.resendVerification(user.getEmail());
                return null;
            };
            var a = executor.submit(action);
            var b = executor.submit(action);
            a.get(20, TimeUnit.SECONDS);
            b.get(20, TimeUnit.SECONDS);
        } finally {
            executor.shutdownNow();
        }
        var replacement = tokens.findFirstByUserOrderByCreatedAtDesc(user).orElseThrow();
        assertThat(tokens.findByToken("expired")).isEmpty();
        assertThatThrownBy(() -> service.verifyEmail("expired")).isInstanceOf(BusinessException.class);
        service.verifyEmail(replacement.getToken());
        assertThat(users.findById(user.getId()).orElseThrow().isVerified()).isTrue();
        assertThatThrownBy(() -> service.verifyEmail(replacement.getToken())).isInstanceOf(BusinessException.class);
        service.resendVerification(user.getEmail());
        service.resendVerification("absent@example.invalid");
        verify(ncp, times(1)).submit(anyString(), eq(user.getEmail()), anyString(), anyString());
        verifyNoInteractions(smtp);
    }
}
