package com.atstudio.atstudio.service;

import com.atstudio.atstudio.common.exception.BusinessException;
import com.atstudio.atstudio.config.B2TestRelease;
import com.atstudio.atstudio.config.ConsentPolicyProperties;
import com.atstudio.atstudio.config.JpaConfig;
import com.atstudio.atstudio.controller.AuthController;
import com.atstudio.atstudio.dto.user.RegisterRequest;
import com.atstudio.atstudio.entity.EmailVerificationToken;
import com.atstudio.atstudio.entity.PasswordResetToken;
import com.atstudio.atstudio.entity.User;
import com.atstudio.atstudio.entity.enums.UserJob;
import com.atstudio.atstudio.entity.enums.UserType;
import com.atstudio.atstudio.repository.EmailVerificationTokenRepository;
import com.atstudio.atstudio.repository.PasswordResetTokenRepository;
import com.atstudio.atstudio.repository.UserRepository;
import com.atstudio.atstudio.service.auth.AuthService;
import com.atstudio.atstudio.service.auth.PasswordLoginPolicy;
import com.atstudio.atstudio.service.mail.AuthenticatedBillingRelay;
import com.atstudio.atstudio.service.mail.NcpMailTransport;
import jakarta.mail.Multipart;
import jakarta.mail.Part;
import jakarta.mail.Session;
import jakarta.mail.internet.MimeMessage;
import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.ValueSource;
import org.mockito.ArgumentCaptor;
import org.mockito.MockedStatic;
import org.springframework.beans.factory.ObjectProvider;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.data.jpa.test.autoconfigure.DataJpaTest;
import org.springframework.context.annotation.Import;
import org.springframework.http.MediaType;
import org.springframework.mail.MailSendException;
import org.springframework.mail.javamail.JavaMailSender;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.test.context.bean.override.mockito.MockitoBean;
import org.springframework.test.web.servlet.MockMvc;
import org.springframework.test.web.servlet.setup.MockMvcBuilders;
import org.springframework.transaction.annotation.Propagation;
import org.springframework.transaction.annotation.Transactional;

import java.net.SocketTimeoutException;
import java.nio.charset.StandardCharsets;
import java.time.LocalDateTime;
import java.util.Properties;
import java.util.UUID;
import java.util.concurrent.Callable;
import java.util.concurrent.CyclicBarrier;
import java.util.concurrent.Executors;
import java.util.concurrent.TimeUnit;
import java.util.regex.Pattern;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;
import static org.mockito.Mockito.*;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

@DataJpaTest(showSql = false, properties = {
        "spring.datasource.url=jdbc:h2:mem:b2Mail;MODE=MySQL",
        "app.background-tasks.enabled=false", "app.bootstrap.test-users.enabled=false",
        "app.audio.worker-enabled=false"
})
@Import({JpaConfig.class, EmailService.class, UserService.class, ConsentPolicyProperties.class})
@Transactional(propagation = Propagation.NOT_SUPPORTED)
class B2AccountMailIntegrationTest {
    @Autowired EmailService service;
    @Autowired UserService signup;
    @Autowired UserRepository users;
    @Autowired EmailVerificationTokenRepository verification;
    @Autowired PasswordResetTokenRepository resets;
    @Autowired ObjectProvider<AuthenticatedBillingRelay> relays;
    @MockitoBean AuthenticatedBillingRelay relay;
    @MockitoBean B2TrialService trial;
    @MockitoBean JavaMailSender smtp;
    @MockitoBean NcpMailTransport ncp;
    @MockitoBean PasswordEncoder encoder;
    @MockitoBean PasswordLoginPolicy login;
    @MockitoBean ListeningCatalogService catalog;
    @MockitoBean AdminOperationAuditService audit;
    @MockitoBean AdminOperationRejectionAuditService rejections;

    private MockedStatic<B2TestRelease> marker;
    private MockMvc mvc;

    @BeforeEach
    void configureB2() {
        marker = mockStatic(B2TestRelease.class);
        marker.when(B2TestRelease::packaged).thenReturn(true);
        service.configureRehearsal(relays);
        when(trial.accountAction(any())).thenReturn(true);
        when(smtp.createMimeMessage()).thenAnswer(inv -> new MimeMessage(Session.getInstance(new Properties())));
        mvc = MockMvcBuilders.standaloneSetup(new AuthController(mock(AuthService.class), service)).build();
    }

    @AfterEach
    void noFallback() {
        marker.close();
        verifyNoInteractions(ncp);
        verify(smtp, never()).send(any(MimeMessage.class));
    }

    @ParameterizedTest
    @ValueSource(strings = {"limit", "duplicate", "timeout"})
    void unconfirmedResendPreservesExpiryAndCooldown(String cause) throws Exception {
        User user = account(false);
        var prior = oldVerification(user);
        refuse(cause);
        assertThat(resend("unknown@example.invalid")).isEmpty();
        verifyNoInteractions(relay);
        assertThat(resend(user.getEmail())).isEmpty();
        assertThat(resend(user.getEmail())).isEmpty();
        String failed = submittedToken();
        assertThat(verification.findByToken(prior.getToken())).isPresent();
        assertThat(verification.findByToken(failed)).isEmpty();
        assertThat(verification.findByToken(prior.getToken()).orElseThrow().getExpiresAt())
                .isEqualTo(prior.getExpiresAt());
        assertThatThrownBy(() -> service.verifyEmail(failed)).isInstanceOf(BusinessException.class);
        service.verifyEmail(prior.getToken());
        assertThatThrownBy(() -> service.verifyEmail(prior.getToken())).isInstanceOf(BusinessException.class);
        assertThat(users.findById(user.getId()).orElseThrow().isVerified()).isTrue();
    }

    @Test
    void acceptedResendReplacesOnlyTheOldLink() throws Exception {
        User user = account(false);
        var old = oldVerification(user);
        assertThat(resend(user.getEmail())).isEmpty();
        assertThat(resend(user.getEmail())).isEmpty();
        String accepted = submittedToken();
        assertThat(verification.findByToken(old.getToken())).isEmpty();
        service.verifyEmail(accepted);
        assertThatThrownBy(() -> service.verifyEmail(accepted)).isInstanceOf(BusinessException.class);
    }

    @Test
    void twoConcurrentUnconfirmedResendsMakeOneAttempt() throws Exception {
        User user = account(false);
        var old = oldVerification(user);
        refuse("timeout");
        var start = new CyclicBarrier(2);
        var pool = Executors.newFixedThreadPool(2);
        try {
            Callable<Void> demand = () -> {
                try (var b2 = mockStatic(B2TestRelease.class)) {
                    b2.when(B2TestRelease::packaged).thenReturn(true);
                    start.await(10, TimeUnit.SECONDS);
                    service.resendVerification(user.getEmail());
                }
                return null;
            };
            var first = pool.submit(demand);
            var second = pool.submit(demand);
            first.get(20, TimeUnit.SECONDS);
            second.get(20, TimeUnit.SECONDS);
        } finally {
            pool.shutdownNow();
            assertThat(pool.awaitTermination(10, TimeUnit.SECONDS)).isTrue();
        }
        assertThat(verification.findByToken(submittedToken())).isEmpty();
        service.verifyEmail(old.getToken());
    }

    @Test
    void failedResendCannotReviveAnExpiredLink() throws Exception {
        User user = account(false);
        var start = LocalDateTime.now().minusDays(2);
        var expired = verification.saveAndFlush(EmailVerificationToken.builder().user(user)
                .token(UUID.randomUUID().toString()).createdAt(start).updatedAt(start)
                .expiresAt(start.plusHours(24)).build());
        refuse("limit");
        assertThat(resend(user.getEmail())).isEmpty();
        assertThat(verification.findByToken(submittedToken())).isEmpty();
        assertThatThrownBy(() -> service.verifyEmail(expired.getToken())).isInstanceOf(BusinessException.class);
        assertThat(users.findById(user.getId()).orElseThrow().isVerified()).isFalse();
    }

    @ParameterizedTest
    @ValueSource(strings = {"limit", "duplicate", "timeout"})
    void unconfirmedResetPreservesOnlyTheExistingLink(String cause) throws Exception {
        User user = account(true);
        var old = resets.saveAndFlush(PasswordResetToken.builder().user(user)
                .token(UUID.randomUUID().toString()).expiresAt(LocalDateTime.now().plusMinutes(10)).build());
        refuse(cause);
        String unknown = forgot("unknown@example.invalid");
        verifyNoInteractions(relay);
        assertThat(forgot(user.getEmail())).isEqualTo(unknown);
        String failed = submittedToken();
        assertThat(resets.findByToken(old.getToken())).isPresent();
        assertThat(resets.findByToken(failed)).isEmpty();
        assertThatThrownBy(() -> service.resetPassword(failed, "unused")).isInstanceOf(BusinessException.class);
        when(encoder.encode("changed")).thenReturn("encoded-test");
        service.resetPassword(old.getToken(), "changed");
        assertThatThrownBy(() -> service.resetPassword(old.getToken(), "second")).isInstanceOf(BusinessException.class);
        assertThat(users.findById(user.getId()).orElseThrow().getPassword()).isEqualTo("encoded-test");
    }

    @Test
    void acceptedResetAndAbsentAccountReturnTheSameAcknowledgement() throws Exception {
        User user = account(true);
        var old = resets.saveAndFlush(PasswordResetToken.builder().user(user)
                .token(UUID.randomUUID().toString()).expiresAt(LocalDateTime.now().plusMinutes(10)).build());
        String unknown = forgot("unknown@example.invalid");
        assertThat(forgot(user.getEmail())).isEqualTo(unknown);
        String accepted = submittedToken();
        assertThat(resets.findByToken(old.getToken())).isEmpty();
        assertThat(resets.findByToken(accepted)).isPresent();
        assertThat(unknown).contains("비밀번호 재설정 요청을 접수했습니다.");
    }

    @Test
    void firstResetWithoutAnAcknowledgementLeavesNoLink() throws Exception {
        User user = account(true);
        refuse("timeout");
        assertThat(forgot(user.getEmail())).isEqualTo(forgot("unknown@example.invalid"));
        assertThat(resets.findByToken(submittedToken())).isEmpty();
    }

    @Test
    void firstSignupWithLostAcknowledgementStaysUnverifiedAndDoesNotAutomaticallyRetry() throws Exception {
        var request = new RegisterRequest();
        request.setEmail("signup@example.invalid");
        request.setNickname("trialmail");
        request.setPassword("synthetic");
        request.setPhonePersonal("010-0000-0001");
        request.setJob(UserJob.EDITOR);
        request.setUserType(UserType.INDIVIDUAL);
        request.setTermsAgreed(true);
        request.setPrivacyAgreed(true);
        request.setAgeConfirmed(true);
        when(encoder.encode(anyString())).thenReturn("encoded-test");
        refuse("timeout");
        var registered = signup.register(request);
        User user = users.findById(registered.id()).orElseThrow();
        assertThat(user.isVerified()).isFalse();
        assertThat(resend(user.getEmail())).isEmpty();
        String first = submittedToken();
        assertThat(verification.findByToken(first)).isPresent();
        service.verifyEmail(first);
        assertThatThrownBy(() -> service.verifyEmail(first)).isInstanceOf(BusinessException.class);
    }

    private User account(boolean verified) {
        String name = "b2" + UUID.randomUUID().toString().substring(0, 8);
        return users.saveAndFlush(User.builder().email(name + "@example.invalid")
                .nickname(name).isVerified(verified).password("old").build());
    }

    private EmailVerificationToken oldVerification(User user) {
        var start = LocalDateTime.now().minusMinutes(2).withNano(0);
        return verification.saveAndFlush(EmailVerificationToken.builder().user(user)
                .token(UUID.randomUUID().toString()).createdAt(start).updatedAt(start)
                .expiresAt(start.plusHours(24)).build());
    }

    private void refuse(String cause) {
        var error = "timeout".equals(cause) ? new MailSendException("synthetic", new SocketTimeoutException())
                : new MailSendException(cause);
        doThrow(error).when(relay).send(any());
    }

    private byte[] resend(String address) throws Exception {
        return mvc.perform(post("/api/auth/resend-verification").contentType(MediaType.APPLICATION_JSON)
                        .content("{\"email\":\"" + address + "\"}"))
                .andExpect(status().isNoContent()).andReturn().getResponse().getContentAsByteArray();
    }

    private String forgot(String address) throws Exception {
        return mvc.perform(post("/api/auth/forgot-password").contentType(MediaType.APPLICATION_JSON)
                        .content("{\"email\":\"" + address + "\"}"))
                .andExpect(status().isOk()).andReturn().getResponse().getContentAsString(StandardCharsets.UTF_8);
    }

    private String submittedToken() throws Exception {
        var sent = ArgumentCaptor.forClass(MimeMessage.class);
        verify(relay, times(1)).send(sent.capture());
        Part part = sent.getValue();
        while (part.getContent() instanceof Multipart multipart) part = multipart.getBodyPart(0);
        var match = Pattern.compile("[?]token=([0-9a-f-]{36})").matcher(part.getContent().toString());
        assertThat(match.find()).isTrue();
        return match.group(1);
    }
}
