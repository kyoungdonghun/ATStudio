import { storefront, release } from '@/config/storefront';
import { pcContext, pcMember, pcTest } from '@/salesRelease/pcTest';
import { isB2TestMode, isIntegratedSales } from '@/config/appMode';
import { matchesIntegrated } from '@/salesRelease/hold';
import client from '@/api/client';
import type { ApiResponse, UserJob, UserRole, UserType } from '@/types';
import { normalizeNickname } from '@/utils/validation';

/* ── Request Types ── */

export interface LoginRequest {
  email: string;
  password: string;
}

export interface RegisterRequest {
  nickname: string;
  email: string;
  password: string;
  phonePersonal: string;
  phoneCompany: string | null;
  job: string | null;
  companyName?: string;
  userType: 'INDIVIDUAL' | 'BUSINESS';
  termsVersion?: string;
  privacyVersion?: string;
  marketingVersion?: string;
  ageConfirmed?: boolean;
  adultConfirmed?: boolean;
  termsAgreed: boolean;
  privacyAgreed: boolean;
  marketingAgreed: boolean;
}

export interface PasswordResetRequest {
  email: string;
}

/* ── Response Types ── */

export interface LoginResponse {
  accessToken: string;
  refreshToken: string;
  tokenType: string;
  expiresIn: number;
}

export interface RegisterResponse {
  id: number;
  nickname: string;
  email: string;
  job: string;
  userType: string;
  isVerified: boolean;
  createdAt: string;
}

export interface MeResponse {
  id: number;
  trialConsentRequired?: boolean;
  nickname: string;
  email: string;
  phonePersonal: string | null;
  phoneCompany: string | null;
  job: UserJob | null;
  companyName: string | null;
  userType: UserType;
  role: Exclude<UserRole, 'GUEST'>;
  isVerified: boolean;
  createdAt: string;
}

export interface CheckAvailabilityResponse {
  available: boolean;
}

export type LogoutSessionOutcome = 'confirmed' | 'unconfirmed';

export interface OAuthProviderCapability {
  enabled: boolean;
  clientId: string | null;
  redirectUri: string | null;
}

export interface SignupPolicy {
  version: string;
  text: string;
}

export interface PublicCapabilitiesResponse {
  signupPolicies?: { terms: SignupPolicy; privacy: SignupPolicy; marketing: SignupPolicy };
  passwordLoginEnabled: boolean;
  emailVerification: {
    enabled: boolean;
    deliveryMode: 'UNCONFIGURED' | 'LOCAL_SMTP' | 'REMOTE_SMTP' | 'NCP_MAIL';
  };
  passwordReset: {
    enabled: boolean;
    deliveryMode: 'UNCONFIGURED' | 'LOCAL_SMTP' | 'REMOTE_SMTP' | 'NCP_MAIL';
  };
  socialLogin: {
    google: OAuthProviderCapability;
    kakao: OAuthProviderCapability;
    naver: OAuthProviderCapability;
  };
  testUsersEnabled: boolean;
}

/* ── API Functions ── */

export async function login(req: LoginRequest): Promise<LoginResponse> {
  const { data } = await client.post<ApiResponse<LoginResponse>>('/auth/login', req);
  return data.data;
}

function postWithMail<T = void>(
  path: '/users' | '/auth/resend-verification' | '/auth/forgot-password',
  body: object,
) {
  // 가오픈은 SMTP 응답을 기다린다. 자동 재호출로 발급된 링크가 교체되지 않도록 한다.
  if (isB2TestMode() && !pcTest) {
    return client.post<T>(path, body, { timeout: 75_000, skipAuthReplay: true });
  }
  return client.post<T>(path, body);
}

export async function register(request: RegisterRequest): Promise<RegisterResponse> {
  const res = await postWithMail<ApiResponse<RegisterResponse>>('/users', {
    ...request,
    nickname: normalizeNickname(request.nickname),
  });
  return res.data.data;
}

export async function fetchMe(accessToken?: string): Promise<MeResponse> {
  const { data } = await client.get<ApiResponse<MeResponse>>('/users/me', {
    headers: accessToken ? { Authorization: `Bearer ${accessToken}` } : undefined,
    ...(accessToken && { skipAuthReplay: true }),
  });
  if (pcTest && !pcMember(data.data)) throw Error('시험 참여 계정을 확인할 수 없습니다.');
  return data.data;
}

export interface TrialConsentRequest {
  ageConfirmed: boolean;
  termsAgreed: boolean;
  privacyAgreed: boolean;
  marketingAgreed: boolean;
  termsVersion: string;
  privacyVersion: string;
  marketingVersion?: string;
}

export async function acceptTrialConsent(request: TrialConsentRequest): Promise<MeResponse> {
  const { data } = await client.post<ApiResponse<MeResponse>>('/users/me/trial-consent', request, {
    skipAuthReplay: true,
  });
  return data.data;
}

export async function withdrawTrial(password: string): Promise<void> {
  await client.delete('/users/me', { data: { password }, skipAuthReplay: true });
}

export async function checkEmailAvailability(email: string): Promise<CheckAvailabilityResponse> {
  const { data } = await client.get<ApiResponse<CheckAvailabilityResponse>>('/utils/check-email', {
    params: { email },
  });
  return data.data;
}

export async function checkNicknameAvailability(
  nickname: string,
): Promise<CheckAvailabilityResponse> {
  const { data } = await client.get<ApiResponse<CheckAvailabilityResponse>>(
    '/utils/check-nickname',
    {
      params: { nickname: normalizeNickname(nickname) },
    },
  );
  return data.data;
}

/** POST /api/auth/social/{provider} -- social login with PKCE */
export async function socialLogin(
  provider: string,
  authorizationCode: string,
  codeVerifier?: string | null,
): Promise<LoginResponse & { isProfileComplete: boolean }> {
  const body: Record<string, string> = { authorizationCode };
  if (codeVerifier) body.codeVerifier = codeVerifier;
  const { data } = await client.post<ApiResponse<LoginResponse & { isProfileComplete: boolean }>>(
    `/auth/social/${provider}`,
    body,
  );
  return data.data;
}

/** GET /api/utils/check-phone -- phone availability check */
export async function checkPhoneAvailability(phone: string): Promise<CheckAvailabilityResponse> {
  const { data } = await client.get<ApiResponse<CheckAvailabilityResponse>>('/utils/check-phone', {
    params: { phone },
  });
  return data.data;
}

/** POST /api/auth/forgot-password */
export async function requestPasswordReset(req: PasswordResetRequest): Promise<void> {
  await postWithMail('/auth/forgot-password', req);
}

/** POST /api/auth/reset-password */
export async function resetPassword(token: string, newPassword: string): Promise<void> {
  await client.post('/auth/reset-password', { token, newPassword });
}

/** POST /api/auth/logout -- only the documented 204 response confirms revocation. */
export async function logoutSession(): Promise<LogoutSessionOutcome> {
  try {
    const response = await client.post('/auth/logout');
    return response.status === 204 ? 'confirmed' : 'unconfirmed';
  } catch {
    return 'unconfirmed';
  }
}

export async function resendVerification(email: string): Promise<void> {
  await postWithMail('/auth/resend-verification', { email });
}

/** GET /api/auth/verify-email?token=... */
export async function verifyEmail(token: string): Promise<void> {
  await client.get('/auth/verify-email', { params: { token } });
}

declare const __SALES_RELEASE_ID__: string;

/** GET /api/utils/public-capabilities -- public auth/runtime capability hints */
export async function fetchPublicCapabilities(): Promise<PublicCapabilitiesResponse> {
  if (pcTest) return pcContext().capabilities;
  const { data } = await client.get<ApiResponse<PublicCapabilitiesResponse>>(
    '/utils/public-capabilities',
  );
  if (isIntegratedSales()) {
    const policies = storefront
      ? (await import('../salesRelease/journey')).checkPolicy(
          data,
          release === 'ats-local-15r-20261220' ? undefined : release,
        )
      : undefined;
    if (!storefront && !matchesIntegrated(data, __SALES_RELEASE_ID__)) {
      throw new Error('판매 시험 환경이 변경되었습니다. 페이지를 다시 열어 주세요.');
    }
    const disabled = { enabled: false, clientId: null, redirectUri: null };
    return {
      passwordLoginEnabled: data.data.passwordLoginEnabled === true,
      testUsersEnabled: false,
      signupPolicies: policies,
      emailVerification: {
        enabled: storefront,
        deliveryMode: storefront ? 'LOCAL_SMTP' : 'UNCONFIGURED',
      },
      passwordReset: { enabled: false, deliveryMode: 'UNCONFIGURED' },
      socialLogin: { google: disabled, kakao: disabled, naver: disabled },
    };
  }
  return data.data;
}
