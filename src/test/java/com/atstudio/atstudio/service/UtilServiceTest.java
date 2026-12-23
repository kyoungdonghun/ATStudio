package com.atstudio.atstudio.service;

import com.atstudio.atstudio.common.exception.BUSINESS_ERROR;
import com.atstudio.atstudio.common.exception.BusinessException;
import com.atstudio.atstudio.bootstrap.TestUserBootstrapProperties;
import com.atstudio.atstudio.dto.util.DownloadCountResponse;
import com.atstudio.atstudio.dto.util.PublicCapabilitiesResponse;
import com.atstudio.atstudio.dto.util.SubscriptionChangePreviewResponse;
import com.atstudio.atstudio.entity.Subscription;
import com.atstudio.atstudio.entity.User;
import com.atstudio.atstudio.entity.UserSubscription;
import com.atstudio.atstudio.entity.enums.BillingCycle;
import com.atstudio.atstudio.entity.enums.UserRole;
import com.atstudio.atstudio.entity.enums.UserType;
import com.atstudio.atstudio.repository.SubscriptionRepository;
import com.atstudio.atstudio.repository.TrackDownloadRepository;
import com.atstudio.atstudio.repository.UserRepository;
import com.atstudio.atstudio.repository.UserSubscriptionRepository;
import com.atstudio.atstudio.security.CustomUserDetails;
import com.atstudio.atstudio.service.auth.PasswordLoginPolicy;
import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import com.atstudio.atstudio.config.ConsentPolicyProperties;
import org.mockito.InjectMocks;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;
import org.springframework.test.util.ReflectionTestUtils;

import java.math.BigDecimal;
import java.time.LocalDate;
import java.util.Optional;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.ArgumentMatchers.eq;
import static org.mockito.BDDMockito.given;
import static org.mockito.Mockito.never;
import static org.mockito.Mockito.verify;

@ExtendWith(MockitoExtension.class)
@DisplayName("UtilService 단위 테스트")
class UtilServiceTest {

    @Mock UserRepository userRepository;
    @Mock UserSubscriptionRepository userSubscriptionRepository;
    @Mock SubscriptionRepository subscriptionRepository;
    @Mock TrackDownloadRepository trackDownloadRepository;
    @Mock TestUserBootstrapProperties testUserBootstrapProperties;
    @Mock PasswordLoginPolicy passwordLoginPolicy;

    @Mock ConsentPolicyProperties consentPolicies;

    @InjectMocks UtilService utilService;

    // ── getDownloadCount() ────────────────────────────────────────────────────

    @Test
    @DisplayName("getDownloadCount() 구독 있음(유한) - 잔여 다운로드 계산")
    void getDownloadCount_withFiniteSubscription() {
        User user = buildUser(1L);
        UserSubscription userSubscription = buildUserSubscription(user, 10);
        given(userRepository.findById(1L)).willReturn(Optional.of(user));
        given(userSubscriptionRepository.findActiveByUser(any(), any(LocalDate.class)))
                .willReturn(Optional.of(userSubscription));
        given(trackDownloadRepository.countByUserAndDownloadedAtBetween(any(), any(), any()))
                .willReturn(3L);

        DownloadCountResponse result = utilService.getDownloadCount(buildUserDetails(1L));

        assertThat(result.todayDownloads()).isEqualTo(3L);
        assertThat(result.dailyLimit()).isEqualTo(10);
        assertThat(result.remaining()).isEqualTo(7);
        assertThat(result.nextResetAt()).isEqualTo(LocalDate.now().plusDays(1).atStartOfDay());
    }

    @Test
    @DisplayName("getDownloadCount() 무제한 플랜 - remaining=-1 반환")
    void getDownloadCount_unlimitedSubscription() {
        User user = buildUser(1L);
        UserSubscription userSubscription = buildUserSubscription(user, -1);
        given(userRepository.findById(1L)).willReturn(Optional.of(user));
        given(userSubscriptionRepository.findActiveByUser(any(), any(LocalDate.class)))
                .willReturn(Optional.of(userSubscription));
        given(trackDownloadRepository.countByUserAndDownloadedAtBetween(any(), any(), any()))
                .willReturn(5L);

        DownloadCountResponse result = utilService.getDownloadCount(buildUserDetails(1L));

        assertThat(result.dailyLimit()).isEqualTo(-1);
        assertThat(result.remaining()).isEqualTo(-1);
        assertThat(result.nextResetAt()).isEqualTo(LocalDate.now().plusDays(1).atStartOfDay());
    }

    @Test
    @DisplayName("getDownloadCount() 구독 없음 - limit=0, remaining=0 반환")
    void getDownloadCount_noSubscription() {
        User user = buildUser(1L);
        given(userRepository.findById(1L)).willReturn(Optional.of(user));
        given(userSubscriptionRepository.findActiveByUser(any(), any(LocalDate.class)))
                .willReturn(Optional.empty());
        given(trackDownloadRepository.countByUserAndDownloadedAtBetween(any(), any(), any()))
                .willReturn(0L);

        DownloadCountResponse result = utilService.getDownloadCount(buildUserDetails(1L));

        assertThat(result.dailyLimit()).isEqualTo(0);
        assertThat(result.remaining()).isEqualTo(0);
        assertThat(result.nextResetAt()).isEqualTo(LocalDate.now().plusDays(1).atStartOfDay());
    }

    @Test
    void externalRelayDistinguishesRealDeliveryFromLocalCapture() {
        ReflectionTestUtils.setField(utilService, "mailHost", "127.0.0.1");
        assertThat(utilService.getPublicCapabilities().passwordReset().deliveryMode()).isEqualTo("LOCAL_SMTP");
        ReflectionTestUtils.setField(utilService, "smtpExternalDelivery", true);
        assertThat(utilService.getPublicCapabilities().passwordReset().deliveryMode()).isEqualTo("REMOTE_SMTP");
        ReflectionTestUtils.setField(utilService, "mailHost", "");
        assertThat(utilService.getPublicCapabilities().passwordReset().deliveryMode()).isEqualTo("UNCONFIGURED");
    }

    @Test
    void ncpCapabilitiesAreIndependentOfSmtpHost() {
        given(passwordLoginPolicy.isEnabled()).willReturn(true);
        ReflectionTestUtils.setField(utilService, "mailTransport", "ncp");
        ReflectionTestUtils.setField(utilService, "mailHost", "localhost");
        var capabilities = utilService.getPublicCapabilities();
        assertThat(capabilities.emailVerification().enabled()).isTrue();
        assertThat(capabilities.emailVerification().deliveryMode()).isEqualTo("NCP_MAIL");
        assertThat(capabilities.passwordReset()).isEqualTo(capabilities.emailVerification());
    }

    @Test
    void listeningCapabilitiesNeverPublishSellingSignupPolicies() {
        ReflectionTestUtils.setField(utilService, "listening", true);
        assertThat(utilService.getPublicCapabilities().signupPolicies()).isNull();
        verify(consentPolicies, never()).getSignupPolicies();
    }

    // ── getPublicCapabilities() ──────────────────────────────────────────────

    @Test
    @DisplayName("getPublicCapabilities() 설정된 OAuth/원격 SMTP 기준 capability 반환")
    void getPublicCapabilities_withConfiguredProviders() {
        given(testUserBootstrapProperties.isEnabled()).willReturn(true);
        given(passwordLoginPolicy.isEnabled()).willReturn(true);
        configureCapabilities(
                "smtp.atstudio.com",
                "google-client", "google-secret", "https://app.atstudio.com/social-login/google",
                "", "", "",
                "naver-client", "naver-secret", "https://app.atstudio.com/social-login/naver"
        );

        PublicCapabilitiesResponse result = utilService.getPublicCapabilities();

        assertThat(result.passwordLoginEnabled()).isTrue();
        assertThat(result.emailVerification().enabled()).isTrue();
        assertThat(result.emailVerification().deliveryMode()).isEqualTo("REMOTE_SMTP");
        assertThat(result.passwordReset().enabled()).isTrue();
        assertThat(result.passwordReset().deliveryMode()).isEqualTo("REMOTE_SMTP");
        assertThat(result.socialLogin().google().enabled()).isTrue();
        assertThat(result.socialLogin().google().clientId()).isEqualTo("google-client");
        assertThat(result.socialLogin().google().redirectUri())
                .isEqualTo("https://app.atstudio.com/social-login/google");
        assertThat(result.socialLogin().kakao().enabled()).isFalse();
        assertThat(result.socialLogin().kakao().clientId()).isNull();
        assertThat(result.socialLogin().naver().enabled()).isTrue();
        assertThat(result.testUsersEnabled()).isTrue();
    }

    @Test
    @DisplayName("getPublicCapabilities() 메일 host 미설정 시 password reset 비활성화")
    void getPublicCapabilities_withoutMailHost() {
        given(testUserBootstrapProperties.isEnabled()).willReturn(false);
        given(passwordLoginPolicy.isEnabled()).willReturn(true);
        configureCapabilities(
                " ",
                "", "", "",
                "", "", "",
                "", "", ""
        );

        PublicCapabilitiesResponse result = utilService.getPublicCapabilities();

        assertThat(result.emailVerification().enabled()).isFalse();
        assertThat(result.emailVerification().deliveryMode()).isEqualTo("UNCONFIGURED");
        assertThat(result.passwordReset().enabled()).isFalse();
        assertThat(result.passwordReset().deliveryMode()).isEqualTo("UNCONFIGURED");
        assertThat(result.socialLogin().google().enabled()).isFalse();
        assertThat(result.socialLogin().kakao().enabled()).isFalse();
        assertThat(result.socialLogin().naver().enabled()).isFalse();
        assertThat(result.testUsersEnabled()).isFalse();
    }

    @Test
    @DisplayName("getPublicCapabilities() 이메일 로그인 비활성화 시 password/login mail capability 모두 false")
    void getPublicCapabilities_passwordLoginDisabled() {
        given(testUserBootstrapProperties.isEnabled()).willReturn(true);
        given(passwordLoginPolicy.isEnabled()).willReturn(false);
        configureCapabilities(
                "smtp.atstudio.com",
                "google-client", "google-secret", "https://app.atstudio.com/social-login/google",
                "", "", "",
                "", "", ""
        );

        PublicCapabilitiesResponse result = utilService.getPublicCapabilities();

        assertThat(result.passwordLoginEnabled()).isFalse();
        assertThat(result.emailVerification().enabled()).isFalse();
        assertThat(result.passwordReset().enabled()).isFalse();
        assertThat(result.emailVerification().deliveryMode()).isEqualTo("REMOTE_SMTP");
        assertThat(result.socialLogin().google().enabled()).isTrue();
        assertThat(result.testUsersEnabled()).isTrue();
    }

    // ── previewSubscriptionChange() ────────────────────────────────────────────

    @Test
    void salesChangePreviewUsesOneSeoulDayAndRejectsInactivePlans() {
        User user = buildUser(1L);
        var day = LocalDate.of(2026, 12, 23);
        var from = Subscription.builder().id(1L).userType(UserType.INDIVIDUAL)
                .priceMonthly(BigDecimal.valueOf(9900)).build();
        var target = Subscription.builder().id(2L).userType(UserType.INDIVIDUAL)
                .priceMonthly(BigDecimal.valueOf(18900)).priceYearly(BigDecimal.valueOf(189000)).build();
        var current = UserSubscription.builder().user(user).subscription(from).billingCycle(BillingCycle.MONTHLY)
                .startedAt(day.minusDays(1)).expiresAt(day.plusDays(29)).build();
        given(userRepository.findById(1L)).willReturn(Optional.of(user));
        given(userSubscriptionRepository.findActiveByUser(user, day)).willReturn(Optional.of(current));
        given(subscriptionRepository.findById(2L)).willReturn(Optional.of(target));
        ReflectionTestUtils.setField(utilService, "evidence", org.mockito.Mockito.mock(LicenseEvidence.class));
        var outsideSeoul = day.minusDays(1);
        try (var calendar = org.mockito.Mockito.mockStatic(LocalDate.class,org.mockito.Mockito.CALLS_REAL_METHODS)) {
            calendar.when(LocalDate::now).thenReturn(outsideSeoul);
            calendar.when(() -> LocalDate.now(PilotAccess.SEOUL)).thenReturn(day);
            var preview = utilService.previewSubscriptionChange(buildUserDetails(1L), 2L, "YEARLY");
            assertThat(preview.effectiveDate()).isEqualTo(day);
            assertThat(preview.proratedAmount()).isEqualByComparingTo("8700");
            assertThat(preview.nextBillingAmount()).isEqualByComparingTo("189000");
            ReflectionTestUtils.setField(target, "isActive", false);
            assertThatThrownBy(() -> utilService.previewSubscriptionChange(buildUserDetails(1L), 2L, "YEARLY"))
                    .isInstanceOf(BusinessException.class);
        }
    }

    @Test
    @DisplayName("previewSubscriptionChange() UPGRADE - 비싼 플랜 변경 시 proratedAmount > 0, effectiveDate = today")
    void previewSubscriptionChange_upgrade() {
        User user = buildUser(1L);
        Subscription currentPlan = Subscription.builder()
                .name("Basic").userType(UserType.INDIVIDUAL)
                .downloadPerDay(5).maxWhitelistChannels(3)
                .priceMonthly(BigDecimal.valueOf(10000)).priceYearly(BigDecimal.valueOf(100000))
                .build();
        ReflectionTestUtils.setField(currentPlan, "id", 1L);

        UserSubscription currentSub = UserSubscription.builder()
                .user(user).subscription(currentPlan)
                .billingCycle(BillingCycle.MONTHLY)
                .startedAt(LocalDate.now().minusDays(15)).expiresAt(LocalDate.now().plusDays(15))
                .build();

        Subscription newPlan = Subscription.builder()
                .name("Pro").userType(UserType.INDIVIDUAL)
                .downloadPerDay(20).maxWhitelistChannels(10)
                .priceMonthly(BigDecimal.valueOf(30000)).priceYearly(BigDecimal.valueOf(300000))
                .build();
        ReflectionTestUtils.setField(newPlan, "id", 2L);

        given(userRepository.findById(1L)).willReturn(Optional.of(user));
        given(userSubscriptionRepository.findActiveByUser(eq(user), any(LocalDate.class)))
                .willReturn(Optional.of(currentSub));
        given(subscriptionRepository.findById(2L)).willReturn(Optional.of(newPlan));

        SubscriptionChangePreviewResponse result = utilService.previewSubscriptionChange(
                buildUserDetails(1L), 2L, "MONTHLY");

        assertThat(result.changeType()).isEqualTo("UPGRADE");
        assertThat(result.proratedAmount()).isEqualByComparingTo(BigDecimal.valueOf(10000));
        assertThat(result.effectiveDate()).isEqualTo(LocalDate.now());
        assertThat(result.nextBillingDate()).isEqualTo(currentSub.getExpiresAt());
        assertThat(result.nextBillingAmount()).isEqualByComparingTo(BigDecimal.valueOf(30000));
        assertThat(result.newPlanName()).isEqualTo("Pro");
        assertThat(result.newBillingCycle()).isEqualTo("MONTHLY");
    }

    @Test
    @DisplayName("previewSubscriptionChange() UPGRADE - annual current cycle charges annual difference and previews monthly renewal")
    void previewSubscriptionChange_upgradeAnnualToMonthly() {
        User user = buildUser(1L);
        Subscription currentPlan = Subscription.builder()
                .name("Standard").userType(UserType.INDIVIDUAL)
                .downloadPerDay(5).maxWhitelistChannels(3)
                .priceMonthly(BigDecimal.valueOf(9900)).priceYearly(BigDecimal.valueOf(99000))
                .build();
        ReflectionTestUtils.setField(currentPlan, "id", 1L);

        UserSubscription currentSub = UserSubscription.builder()
                .user(user).subscription(currentPlan)
                .billingCycle(BillingCycle.YEARLY)
                .startedAt(LocalDate.now()).expiresAt(LocalDate.now().plusYears(1))
                .build();

        Subscription newPlan = Subscription.builder()
                .name("Premium").userType(UserType.INDIVIDUAL)
                .downloadPerDay(20).maxWhitelistChannels(10)
                .priceMonthly(BigDecimal.valueOf(29900)).priceYearly(BigDecimal.valueOf(299000))
                .build();
        ReflectionTestUtils.setField(newPlan, "id", 2L);

        given(userRepository.findById(1L)).willReturn(Optional.of(user));
        given(userSubscriptionRepository.findActiveByUser(eq(user), any(LocalDate.class)))
                .willReturn(Optional.of(currentSub));
        given(subscriptionRepository.findById(2L)).willReturn(Optional.of(newPlan));

        SubscriptionChangePreviewResponse result = utilService.previewSubscriptionChange(
                buildUserDetails(1L), 2L, "MONTHLY");

        assertThat(result.changeType()).isEqualTo("UPGRADE");
        assertThat(result.proratedAmount()).isEqualByComparingTo(BigDecimal.valueOf(200000));
        assertThat(result.effectiveDate()).isEqualTo(LocalDate.now());
        assertThat(result.nextBillingDate()).isEqualTo(currentSub.getExpiresAt());
        assertThat(result.nextBillingAmount()).isEqualByComparingTo(BigDecimal.valueOf(29900));
        assertThat(result.newPlanName()).isEqualTo("Premium");
        assertThat(result.newBillingCycle()).isEqualTo("MONTHLY");
    }

    @Test
    @DisplayName("previewSubscriptionChange() UPGRADE - 차액은 정수 원으로 반올림")
    void previewSubscriptionChange_upgradeRoundsProratedAmountToWholeWon() {
        User user = buildUser(1L);
        Subscription currentPlan = Subscription.builder()
                .name("Basic").userType(UserType.INDIVIDUAL)
                .downloadPerDay(5).maxWhitelistChannels(3)
                .priceMonthly(BigDecimal.valueOf(10000)).priceYearly(BigDecimal.valueOf(100000))
                .build();
        ReflectionTestUtils.setField(currentPlan, "id", 1L);

        UserSubscription currentSub = UserSubscription.builder()
                .user(user).subscription(currentPlan)
                .billingCycle(BillingCycle.MONTHLY)
                .startedAt(LocalDate.now().minusDays(20)).expiresAt(LocalDate.now().plusDays(10))
                .build();

        Subscription newPlan = Subscription.builder()
                .name("Pro").userType(UserType.INDIVIDUAL)
                .downloadPerDay(20).maxWhitelistChannels(10)
                .priceMonthly(BigDecimal.valueOf(20000)).priceYearly(BigDecimal.valueOf(200000))
                .build();
        ReflectionTestUtils.setField(newPlan, "id", 2L);

        given(userRepository.findById(1L)).willReturn(Optional.of(user));
        given(userSubscriptionRepository.findActiveByUser(eq(user), any(LocalDate.class)))
                .willReturn(Optional.of(currentSub));
        given(subscriptionRepository.findById(2L)).willReturn(Optional.of(newPlan));

        SubscriptionChangePreviewResponse result = utilService.previewSubscriptionChange(
                buildUserDetails(1L), 2L, "MONTHLY");

        assertThat(result.proratedAmount()).isEqualByComparingTo(BigDecimal.valueOf(3333));
        assertThat(result.nextBillingDate()).isEqualTo(currentSub.getExpiresAt());
        assertThat(result.nextBillingAmount()).isEqualByComparingTo(BigDecimal.valueOf(20000));
    }

    @Test
    @DisplayName("previewSubscriptionChange() SCHEDULED_CHANGE - 저렴한 플랜 변경 시 proratedAmount = 0, effectiveDate = expiresAt")
    void previewSubscriptionChange_downgrade() {
        User user = buildUser(1L);
        Subscription currentPlan = Subscription.builder()
                .name("Pro").userType(UserType.INDIVIDUAL)
                .downloadPerDay(20).maxWhitelistChannels(10)
                .priceMonthly(BigDecimal.valueOf(30000)).priceYearly(BigDecimal.valueOf(300000))
                .build();
        ReflectionTestUtils.setField(currentPlan, "id", 2L);

        LocalDate expiresAt = LocalDate.now().plusDays(15);
        UserSubscription currentSub = UserSubscription.builder()
                .user(user).subscription(currentPlan)
                .billingCycle(BillingCycle.MONTHLY)
                .startedAt(LocalDate.now().minusDays(15)).expiresAt(expiresAt)
                .build();

        Subscription newPlan = Subscription.builder()
                .name("Basic").userType(UserType.INDIVIDUAL)
                .downloadPerDay(5).maxWhitelistChannels(3)
                .priceMonthly(BigDecimal.valueOf(10000)).priceYearly(BigDecimal.valueOf(100000))
                .build();
        ReflectionTestUtils.setField(newPlan, "id", 1L);

        given(userRepository.findById(1L)).willReturn(Optional.of(user));
        given(userSubscriptionRepository.findActiveByUser(eq(user), any(LocalDate.class)))
                .willReturn(Optional.of(currentSub));
        given(subscriptionRepository.findById(1L)).willReturn(Optional.of(newPlan));

        SubscriptionChangePreviewResponse result = utilService.previewSubscriptionChange(
                buildUserDetails(1L), 1L, "MONTHLY");

        assertThat(result.changeType()).isEqualTo("SCHEDULED_CHANGE");
        assertThat(result.proratedAmount()).isEqualByComparingTo(BigDecimal.ZERO);
        assertThat(result.effectiveDate()).isEqualTo(expiresAt);
        assertThat(result.nextBillingDate()).isEqualTo(expiresAt);
        assertThat(result.nextBillingAmount()).isEqualByComparingTo(BigDecimal.valueOf(10000));
        assertThat(result.newPlanName()).isEqualTo("Basic");
        assertThat(result.newBillingCycle()).isEqualTo("MONTHLY");
    }

    @Test
    @DisplayName("previewSubscriptionChange() NO_CHANGE - 현재 플랜과 현재 주기 선택 시 pending 해제 미리보기")
    void previewSubscriptionChange_noChange() {
        User user = buildUser(1L);
        Subscription currentPlan = Subscription.builder()
                .name("Pro").userType(UserType.INDIVIDUAL)
                .downloadPerDay(20).maxWhitelistChannels(10)
                .priceMonthly(BigDecimal.valueOf(30000)).priceYearly(BigDecimal.valueOf(300000))
                .build();
        ReflectionTestUtils.setField(currentPlan, "id", 2L);

        UserSubscription currentSub = UserSubscription.builder()
                .user(user).subscription(currentPlan)
                .billingCycle(BillingCycle.YEARLY)
                .startedAt(LocalDate.now()).expiresAt(LocalDate.now().plusYears(1))
                .build();
        currentSub.schedulePendingChange(currentPlan, BillingCycle.MONTHLY);

        given(userRepository.findById(1L)).willReturn(Optional.of(user));
        given(userSubscriptionRepository.findActiveByUser(eq(user), any(LocalDate.class)))
                .willReturn(Optional.of(currentSub));
        given(subscriptionRepository.findById(2L)).willReturn(Optional.of(currentPlan));

        SubscriptionChangePreviewResponse result = utilService.previewSubscriptionChange(
                buildUserDetails(1L), 2L, "YEARLY");

        assertThat(result.changeType()).isEqualTo("NO_CHANGE");
        assertThat(result.proratedAmount()).isEqualByComparingTo(BigDecimal.ZERO);
        assertThat(result.nextBillingDate()).isEqualTo(currentSub.getExpiresAt());
        assertThat(result.nextBillingAmount()).isEqualByComparingTo(BigDecimal.valueOf(300000));
        assertThat(result.newPlanName()).isEqualTo("Pro");
        assertThat(result.newBillingCycle()).isEqualTo("YEARLY");
    }

    @Test
    @DisplayName("previewSubscriptionChange() 활성 구독 없음 - BusinessException 발생")
    void previewSubscriptionChange_noSubscription() {
        User user = buildUser(1L);
        given(userRepository.findById(1L)).willReturn(Optional.of(user));
        given(userSubscriptionRepository.findActiveByUser(any(), any(LocalDate.class)))
                .willReturn(Optional.empty());

        assertThatThrownBy(() -> utilService.previewSubscriptionChange(
                buildUserDetails(1L), 1L, "MONTHLY"))
                .isInstanceOf(BusinessException.class)
                .extracting("errorCode")
                .isEqualTo(BUSINESS_ERROR.NO_ACTIVE_SUBSCRIPTION);
    }

    @Test
    @DisplayName("previewSubscriptionChange() 잘못된 billingCycle - BusinessException 발생")
    void previewSubscriptionChange_invalidBillingCycle() {
        assertThatThrownBy(() -> utilService.previewSubscriptionChange(
                buildUserDetails(1L), 1L, "INVALID"))
                .isInstanceOf(BusinessException.class)
                .extracting("errorCode")
                .isEqualTo(BUSINESS_ERROR.INVALID_ARGUMENT);

        verify(userRepository, never()).findById(any());
    }

    // ── helper ────────────────────────────────────────────────────────────────

    private User buildUser(Long id) {
        User user = User.builder()
                .email("test@test.com").nickname("nick").password("pw")
                .userType(UserType.INDIVIDUAL).role(UserRole.USER).build();
        ReflectionTestUtils.setField(user, "id", id);
        return user;
    }

    private UserSubscription buildUserSubscription(User user, int downloadPerDay) {
        Subscription plan = Subscription.builder()
                .name("Pro").userType(UserType.INDIVIDUAL)
                .downloadPerDay(downloadPerDay).maxWhitelistChannels(5)
                .priceMonthly(BigDecimal.TEN).priceYearly(BigDecimal.valueOf(100))
                .build();
        return UserSubscription.builder()
                .user(user).subscription(plan)
                .billingCycle(BillingCycle.MONTHLY)
                .startedAt(LocalDate.now()).expiresAt(LocalDate.now().plusMonths(1))
                .build();
    }

    private CustomUserDetails buildUserDetails(Long id) {
        return CustomUserDetails.builder()
                .id(id).email("test@test.com").password("pw")
                .role(UserRole.USER).isDeleted(false).isProfileComplete(true)
                .build();
    }

    private void configureCapabilities(
            String mailHost,
            String googleClientId,
            String googleClientSecret,
            String googleRedirectUri,
            String kakaoClientId,
            String kakaoClientSecret,
            String kakaoRedirectUri,
            String naverClientId,
            String naverClientSecret,
            String naverRedirectUri
    ) {
        ReflectionTestUtils.setField(utilService, "mailHost", mailHost);
        ReflectionTestUtils.setField(utilService, "googleClientId", googleClientId);
        ReflectionTestUtils.setField(utilService, "googleClientSecret", googleClientSecret);
        ReflectionTestUtils.setField(utilService, "googleRedirectUri", googleRedirectUri);
        ReflectionTestUtils.setField(utilService, "kakaoClientId", kakaoClientId);
        ReflectionTestUtils.setField(utilService, "kakaoClientSecret", kakaoClientSecret);
        ReflectionTestUtils.setField(utilService, "kakaoRedirectUri", kakaoRedirectUri);
        ReflectionTestUtils.setField(utilService, "naverClientId", naverClientId);
        ReflectionTestUtils.setField(utilService, "naverClientSecret", naverClientSecret);
        ReflectionTestUtils.setField(utilService, "naverRedirectUri", naverRedirectUri);
    }
}
