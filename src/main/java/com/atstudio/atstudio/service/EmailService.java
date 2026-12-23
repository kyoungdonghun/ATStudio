package com.atstudio.atstudio.service;

import com.atstudio.atstudio.common.exception.BUSINESS_ERROR;
import com.atstudio.atstudio.common.exception.BusinessException;
import com.atstudio.atstudio.config.B2TestRelease;
import com.atstudio.atstudio.entity.EmailVerificationToken;
import com.atstudio.atstudio.entity.PasswordResetToken;
import com.atstudio.atstudio.entity.User;
import com.atstudio.atstudio.repository.EmailVerificationTokenRepository;
import com.atstudio.atstudio.repository.PasswordResetTokenRepository;
import com.atstudio.atstudio.repository.UserRepository;
import com.atstudio.atstudio.service.auth.PasswordLoginPolicy;
import com.atstudio.atstudio.service.mail.AuthenticatedBillingRelay;
import com.atstudio.atstudio.service.mail.NcpMailTransport;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.beans.factory.ObjectProvider;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.mail.javamail.JavaMailSender;
import org.springframework.mail.javamail.MimeMessageHelper;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.transaction.interceptor.TransactionAspectSupport;

import jakarta.mail.MessagingException;
import jakarta.mail.internet.MimeMessage;
import java.time.LocalDateTime;
import java.util.UUID;

@Service
@Slf4j
@RequiredArgsConstructor
public class EmailService {

    private final JavaMailSender mailSender;
    private final NcpMailTransport ncpMailTransport;
    private final EmailVerificationTokenRepository emailTokenRepository;
    private final PasswordResetTokenRepository resetTokenRepository;
    private final UserRepository userRepository;
    private final PasswordEncoder passwordEncoder;
    private final PasswordLoginPolicy passwordLoginPolicy;
    private AuthenticatedBillingRelay rehearsalRelay;
    @Autowired(required = false)
    private B2TrialService trial;

    @Autowired
    void configureRehearsal(ObjectProvider<AuthenticatedBillingRelay> relay) {
        if (B2TestRelease.packaged()) rehearsalRelay = relay.getObject();
    }

    @Value("${app.mail.from:noreply@atstudio.com}")
    private String fromAddress;

    @Value("${app.mail.base-url:http://localhost:5173}")
    private String baseUrl;

    // ── 이메일 인증 ──────────────────────────────────────────────

    @Transactional
    public void sendVerificationEmail(User user) {
        passwordLoginPolicy.ensureEnabled();
        issueVerification(user, null);
    }

    private void issueVerification(User user, EmailVerificationToken b2Predecessor) {
        if (B2TestRelease.packaged() && !trial.accountAction(user)) return;

        // 가오픈 재요청은 중계기 응답을 확인할 때까지 이전 링크를 유지한다.
        if (b2Predecessor == null) emailTokenRepository.deleteAllByUser(user);

        String token = UUID.randomUUID().toString();
        EmailVerificationToken verificationToken = EmailVerificationToken.builder()
                .user(user)
                .token(token)
                .expiresAt(LocalDateTime.now().plusHours(24))
                .build();
        emailTokenRepository.save(verificationToken);

        String verifyUrl = baseUrl + "/email-verify?token=" + token;
        String subject = "[AT.M] 이메일 인증을 완료해주세요";
        String body = buildVerificationEmailBody(user.getNickname(), verifyUrl);

        boolean accepted = sendEmail(user.getEmail(), subject, body);
        if (b2Predecessor != null) {
            if (accepted) {
                emailTokenRepository.deleteAllByUserAndIdNot(user, verificationToken.getId());
            } else {
                emailTokenRepository.delete(verificationToken);
                b2Predecessor.recordResendAttempt(verificationToken.getCreatedAt());
            }
        } else if (!accepted && com.atstudio.atstudio.config.SalesDomain.enabled(EmailService.class.getClassLoader())) {
            // Roll back registration and its token together. A delivered but unacknowledged
            // verification link will then be unusable, and the buyer can start again.
            throw new org.springframework.web.server.ResponseStatusException(
                    org.springframework.http.HttpStatus.SERVICE_UNAVAILABLE, "인증 메일 발송을 확인하지 못했습니다.");
        }
    }

    @Transactional
    public void resendVerification(String email) {
        passwordLoginPolicy.ensureEnabled();
        userRepository.findUnverifiedByEmailForUpdate(email).ifPresent(user -> {
            // 계정 단위 재요청 제한으로 여러 장치에서 연달아 링크가 교체되는 일을 막는다.
            var previous = emailTokenRepository.findFirstByUserOrderByCreatedAtDesc(user);
            var cutoff = LocalDateTime.now().minusMinutes(1);
            boolean b2 = B2TestRelease.packaged();
            if (previous.filter(t -> t.getCreatedAt().isAfter(cutoff)
                    || (b2 && t.getUpdatedAt().isAfter(cutoff))).isPresent()) return;
            issueVerification(user, b2 ? previous.orElse(null) : null);
        });
    }

    @Transactional
    public void verifyEmail(String token) {
        Long userId = emailTokenRepository.findUserIdByToken(token)
                .orElseThrow(() -> new BusinessException(BUSINESS_ERROR.INVALID_TOKEN));
        User user = userRepository.findByIdForUpdate(userId)
                .filter(candidate -> !candidate.isDeleted())
                .filter(candidate -> !candidate.isVerified()
                        || !com.atstudio.atstudio.config.SalesDomain.enabled(EmailService.class.getClassLoader()))
                .filter(candidate -> !B2TestRelease.packaged() || trial.accountAction(candidate))
                .orElseThrow(() -> new BusinessException(BUSINESS_ERROR.INVALID_TOKEN));
        EmailVerificationToken verificationToken = emailTokenRepository.findByTokenForUpdate(token, userId)
                .orElseThrow(() -> new BusinessException(BUSINESS_ERROR.INVALID_TOKEN));

        if (verificationToken.isUsed()) {
            throw new BusinessException(BUSINESS_ERROR.INVALID_TOKEN);
        }
        if (verificationToken.isExpired()) {
            throw new BusinessException(BUSINESS_ERROR.TOKEN_EXPIRED);
        }

        verificationToken.markUsed();

        user.verify();
    }

    // ── 비밀번호 재설정 ──────────────────────────────────────────

    @Transactional
    public void sendPasswordResetEmail(String email) {
        passwordLoginPolicy.ensureEnabled();

        // 존재하지 않는 이메일도 동일 응답 (계정 탐색 방지)
        userRepository.findByEmail(email)
                .flatMap(user -> userRepository.findByIdForUpdate(user.getId()))
                .filter(candidate -> !B2TestRelease.packaged() || trial.accountAction(candidate))
                .ifPresent(user -> {
            resetTokenRepository.deleteAllByUser(user);

            String token = UUID.randomUUID().toString();
            PasswordResetToken resetToken = PasswordResetToken.builder()
                    .user(user)
                    .token(token)
                    .expiresAt(LocalDateTime.now().plusHours(1))
                    .build();
            resetTokenRepository.save(resetToken);

            String resetUrl = baseUrl + "/password-reset?token=" + token;
            String subject = "[AT.M] 비밀번호 재설정 안내";
            String body = buildResetEmailBody(user.getNickname(), resetUrl);

            if (!sendEmail(user.getEmail(), subject, body)
                    && (B2TestRelease.packaged()
                    || com.atstudio.atstudio.config.SalesDomain.enabled(EmailService.class.getClassLoader()))) {
                // Keep the previous link and discard the unconfirmed one without revealing account existence.
                TransactionAspectSupport.currentTransactionStatus().setRollbackOnly();
            }
        });
    }

    public void sendSubscriptionPaymentFailureEmail(
            User user,
            String failureSummary,
            String retryGuide) {
        if (user == null || user.getEmail() == null || user.getEmail().isBlank()) {
            return;
        }

        String subject = "[AT.M] 구독 결제 안내";
        String body = buildSubscriptionPaymentFailureEmailBody(
                user.getNickname(),
                failureSummary,
                retryGuide);
        sendEmail(user.getEmail(), subject, body);
    }

    public void sendPaymentReconciliationIncidentAlert(
            String operatorEmail,
            String summary,
            String details) {
        if (operatorEmail == null || operatorEmail.isBlank()) {
            return;
        }

        String subject = "[AT.M] 결제 점검 이슈";
        String body = buildPaymentReconciliationIncidentEmailBody(summary, details);
        sendEmail(operatorEmail, subject, body);
    }

    @Transactional
    public void resetPassword(String token, String newPassword) {
        passwordLoginPolicy.ensureEnabled();

        // Resolve only the owner ID before locking, avoiding a stale managed token.
        // Issuance and consumption both acquire the user lock before token locks.
        Long userId = resetTokenRepository.findUserIdByToken(token)
                .orElseThrow(() -> new BusinessException(BUSINESS_ERROR.INVALID_TOKEN));
        User user = userRepository.findByIdForUpdate(userId)
                .orElseThrow(() -> new BusinessException(BUSINESS_ERROR.RESOURCE_NOT_FOUND));
        if (B2TestRelease.packaged() && !trial.accountAction(user))
            throw new BusinessException(BUSINESS_ERROR.INVALID_TOKEN);
        PasswordResetToken resetToken = resetTokenRepository.findByTokenForUpdate(token, userId)
                .orElseThrow(() -> new BusinessException(BUSINESS_ERROR.INVALID_TOKEN));

        if (resetToken.isUsed()) {
            throw new BusinessException(BUSINESS_ERROR.INVALID_TOKEN);
        }
        if (resetToken.isExpired()) {
            throw new BusinessException(BUSINESS_ERROR.TOKEN_EXPIRED);
        }

        resetToken.markUsed();
        user.updatePassword(passwordEncoder.encode(newPassword));
        user.clearRefreshToken();
    }

    // ── 이메일 발송 ──────────────────────────────────────────────

    private boolean sendEmail(String to, String subject, String htmlBody) {
        String deliveryId = UUID.randomUUID().toString();

        try {
            if (!B2TestRelease.packaged() && ncpMailTransport.isEnabled()) {
                ncpMailTransport.submit(fromAddress, to, subject, htmlBody);
                log.info("Email submission accepted. deliveryId={}, outcome=ACCEPTED", deliveryId);
                return true;
            }
            MimeMessage message = mailSender.createMimeMessage();
            MimeMessageHelper helper = new MimeMessageHelper(message, true, "UTF-8");
            helper.setFrom(fromAddress);
            helper.setTo(to);
            helper.setSubject(subject);
            helper.setText(htmlBody, true);
            if (B2TestRelease.packaged()) {
                // Require AUTH on the same connection before disclosing a verification/reset link.
                rehearsalRelay.send(message);
            } else {
                mailSender.send(message);
            }
            log.info("Email delivery completed. deliveryId={}, outcome=SUCCESS", deliveryId);
            return true;
        } catch (Exception e) {
            log.warn(
                    "Email delivery failed. deliveryId={}, outcome=FAILURE, exceptionClass={}",
                    deliveryId,
                    e.getClass().getName());
            return false;
        }
    }

    // ── HTML 템플릿 ──────────────────────────────────────────────

    private String buildVerificationEmailBody(String nickname, String verifyUrl) {
        return """
                <div style="max-width:480px;margin:0 auto;font-family:'Apple SD Gothic Neo',sans-serif;">
                  <h2 style="color:#333;">이메일 인증</h2>
                  <p>안녕하세요, <strong>%s</strong>님!</p>
                  <p>아래 버튼을 클릭하여 이메일 인증을 완료해주세요.</p>
                  <a href="%s"
                     style="display:inline-block;padding:12px 24px;background:#6366f1;color:#fff;
                            border-radius:6px;text-decoration:none;font-weight:600;margin:16px 0;">
                    이메일 인증하기
                  </a>
                  <p style="color:#888;font-size:13px;">이 링크는 24시간 후 만료됩니다.</p>
                  <p style="color:#888;font-size:13px;">버튼이 작동하지 않으면 아래 URL을 브라우저에 복사해주세요:<br/>%s</p>
                </div>
                """.formatted(escapeHtml(nickname), verifyUrl, verifyUrl);
    }

    private String buildResetEmailBody(String nickname, String resetUrl) {
        return """
                <div style="max-width:480px;margin:0 auto;font-family:'Apple SD Gothic Neo',sans-serif;">
                  <h2 style="color:#333;">비밀번호 재설정</h2>
                  <p>안녕하세요, <strong>%s</strong>님!</p>
                  <p>아래 버튼을 클릭하여 비밀번호를 재설정해주세요.</p>
                  <a href="%s"
                     style="display:inline-block;padding:12px 24px;background:#6366f1;color:#fff;
                            border-radius:6px;text-decoration:none;font-weight:600;margin:16px 0;">
                    비밀번호 재설정
                  </a>
                  <p style="color:#888;font-size:13px;">이 링크는 1시간 후 만료됩니다.</p>
                  <p style="color:#888;font-size:13px;">본인이 요청하지 않은 경우 이 이메일을 무시해주세요.</p>
                </div>
                """.formatted(escapeHtml(nickname), resetUrl, resetUrl);
    }

    private String buildSubscriptionPaymentFailureEmailBody(
            String nickname,
            String failureSummary,
            String retryGuide) {
        return """
                <div style="max-width:480px;margin:0 auto;font-family:'Apple SD Gothic Neo',sans-serif;">
                  <h2 style="color:#333;">구독 결제 안내</h2>
                  <p>안녕하세요, <strong>%s</strong>님!</p>
                  <p>%s</p>
                  <p>%s</p>
                  <p style="color:#888;font-size:13px;">
                    카드 번호 등 민감한 결제 정보는 이메일로 보내지 마세요.
                  </p>
                </div>
                """.formatted(
                escapeHtml(defaultText(nickname, "회원")),
                escapeHtml(defaultText(
                        failureSummary,
                        "구독 갱신 결제를 완료하지 못했습니다.")),
                escapeHtml(defaultText(
                        retryGuide,
                        "내 구독에서 결제 상태와 등록된 결제 수단을 확인해 주세요.")));
    }

    private String buildPaymentReconciliationIncidentEmailBody(String summary, String details) {
        return """
                <div style="max-width:640px;margin:0 auto;font-family:'Apple SD Gothic Neo',sans-serif;">
                  <h2 style="color:#333;">결제 점검 이슈</h2>
                  <p>%s</p>
                  <pre style="white-space:pre-wrap;background:#f6f8fa;border:1px solid #d0d7de;
                              border-radius:6px;padding:12px;color:#24292f;">%s</pre>
                  <p style="color:#888;font-size:13px;">
                    카드 번호나 결제 인증 정보 등 민감한 정보는 이메일로 공유하지 마세요.
                  </p>
                </div>
                """.formatted(
                escapeHtml(defaultText(summary, "결제 점검 이슈가 감지되었습니다.")),
                escapeHtml(defaultText(details, "-")));
    }

    private String defaultText(String value, String fallback) {
        return value == null || value.isBlank() ? fallback : value;
    }

    private String escapeHtml(String value) {
        if (value == null) {
            return "";
        }
        return value
                .replace("&", "&amp;")
                .replace("<", "&lt;")
                .replace(">", "&gt;")
                .replace("\"", "&quot;")
                .replace("'", "&#39;");
    }
}
