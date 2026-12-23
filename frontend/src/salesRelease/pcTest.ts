import type { PublicCapabilitiesResponse } from '@/api/auth';
import type { RestrictedTestScope } from './restrictedTestConfirmation';
import type { User } from '@/types';

declare const __SALES_RELEASE_ID__: string;

export const pcTest = import.meta.env.MODE === 'sales-pc-test';
export const pcOrigin = 'http://127.0.0.1:19413';
export const pcRelease = 'ats-pc-15-20261220';
export const pcMarker = 'PC-TEST ' + pcRelease;
export const pcCheckout =
  '/subscriptions/checkout?planId=1&userType=INDIVIDUAL&billingCycle=MONTHLY&purpose=SUBSCRIBE';
export const pcNotice =
  '지정 성인 1명의 TEST입니다. 실제 청구·자동 갱신·음원 제공은 없습니다. 대조가 끝나면 시험 계정과 연락처, 인증 자료를 정리하고 익명 결과만 남깁니다.';

type Capabilities = Pick<
  PublicCapabilitiesResponse,
  'signupPolicies' | 'testUsersEnabled' | 'passwordLoginEnabled' | 'emailVerification'
> & {
  sales: RestrictedTestScope & {
    environment: string;
    phase: string;
    releaseId: string;
    contractVersion: number;
    downloadsEnabled: boolean;
  };
};

let current:
  | { scope: Readonly<RestrictedTestScope>; capabilities: PublicCapabilitiesResponse }
  | undefined;

function checkOrigin() {
  if (
    !pcTest ||
    import.meta.env.VITE_APP_MODE !== 'sales-pc-test' ||
    __SALES_RELEASE_ID__ !== pcRelease ||
    window.location.origin !== pcOrigin ||
    window.top !== window.self
  )
    throw Error();
}

export async function bootstrapPc() {
  current = undefined;
  checkOrigin();
  const response = await fetch('/api/utils/public-capabilities', {
    headers: { 'X-ATStudio-App-Mode': pcMarker },
    redirect: 'error',
    mode: 'same-origin',
    referrerPolicy: 'no-referrer',
    cache: 'no-store',
    credentials: 'omit',
    signal: AbortSignal.timeout(5000),
  });
  if (
    response.status !== 200 ||
    response.headers.get('X-ATStudio-Sales-Mode') !== pcMarker ||
    response.headers.get('content-type')?.split(';')[0] !== 'application/json'
  )
    throw Error();
  const data: Capabilities = (await response.json()).data;
  const { sales, signupPolicies } = data;
  if (
    data.passwordLoginEnabled !== true ||
    data.testUsersEnabled !== false ||
    data.emailVerification?.enabled !== true ||
    data.emailVerification.deliveryMode !== 'REMOTE_SMTP' ||
    !signupPolicies ||
    sales.releaseId !== pcRelease ||
    sales.environment !== 'TEST' ||
    sales.phase !== 'RESTRICTED' ||
    sales.contractVersion !== 1 ||
    sales.downloadsEnabled !== false ||
    sales.planId !== 1 ||
    !Number.isSafeInteger(sales.ownerId) ||
    sales.ownerId <= 0 ||
    typeof sales.clientKey !== 'string' ||
    !/^test_ck_[A-Za-z0-9_-]+$/.test(sales.clientKey) ||
    sales.clientKey === 'test_ck_local_inert'
  )
    throw Error();
  await Promise.all(
    [signupPolicies.terms, signupPolicies.privacy, signupPolicies.marketing].map(async (doc) => {
      if (
        typeof doc?.text !== 'string' ||
        !doc.text.trim() ||
        doc.text.trim() === 'Local rehearsal only' ||
        !/^pc15-20261220@[a-f0-9]{64}$/.test(doc.version)
      )
        throw Error();
      const raw = await crypto.subtle.digest('SHA-256', new TextEncoder().encode(doc.text));
      const hash = Array.from(new Uint8Array(raw), (byte) =>
        byte.toString(16).padStart(2, '0'),
      ).join('');
      if (!doc.version.endsWith('@' + hash)) throw Error();
      Object.freeze(doc);
    }),
  );
  const disabled = { enabled: false, clientId: null, redirectUri: null };
  checkOrigin();
  current = {
    scope: Object.freeze({
      origin: pcOrigin,
      ownerId: sales.ownerId,
      planId: 1,
      clientKey: sales.clientKey,
    }),
    capabilities: {
      signupPolicies: Object.freeze(signupPolicies),
      passwordLoginEnabled: true,
      testUsersEnabled: false,
      emailVerification: { enabled: true, deliveryMode: 'REMOTE_SMTP' },
      passwordReset: { enabled: false, deliveryMode: 'UNCONFIGURED' },
      socialLogin: { google: disabled, kakao: disabled, naver: disabled },
    },
  };
}

export function pcContext() {
  checkOrigin();
  if (!current) throw Error('시험 환경을 확인할 수 없습니다.');
  return current;
}

// The PC server restricts /users/me to its independently designated adult.
export function pcMember(user: User | null) {
  return (
    !!user &&
    user.id === pcContext().scope.ownerId &&
    user.role === 'USER' &&
    user.userType === 'INDIVIDUAL' &&
    user.isVerified === true &&
    !user.trialConsentRequired
  );
}

export function pcRequestAllowed(method: string, path: string) {
  pcContext();
  if (method === 'get')
    return (
      [
        '/auth/verify-email',
        '/users/me',
        '/subscriptions',
        '/user-subscriptions/me',
        '/payments/billing-agreements/me',
      ].includes(path) || /^\/payments\/orders\/ATS-BILL-\d{8}-[A-F0-9]{8}\/outcome$/.test(path)
    );
  return (
    method === 'post' &&
    [
      '/auth/login',
      '/users',
      '/payments/billing-agreements/prepare',
      '/payments/billing-agreements/consent',
      '/payments/billing-agreements/confirm',
    ].includes(path)
  );
}

export function pcReturn(query: URLSearchParams, success: boolean) {
  const allowed = [
    'orderId',
    'amount',
    'purchase',
    ...(success ? ['authKey', 'customerKey'] : ['code', 'message']),
  ];
  const keys = [...query.keys()];
  if (
    keys.some((k) => !allowed.includes(k) || query.getAll(k).length !== 1) ||
    !/^ATS-BILL-\d{8}-[A-F0-9]{8}$/.test(query.get('orderId') ?? '') ||
    query.get('amount') !== '9900' ||
    query.get('purchase') !== '1'
  )
    return false;
  if (!success || (!query.has('authKey') && !query.has('customerKey'))) return true;
  return (
    !!query.get('authKey')?.trim() &&
    /^ats_billing_[A-Za-z0-9_-]{32}$/.test(query.get('customerKey') ?? '')
  );
}
