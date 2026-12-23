import type { PublicCapabilitiesResponse, LoginResponse, MeResponse } from '../api/auth';
import type {
  BillingAgreementPrepareResponse as Order,
  BillingAgreementConfirmResponse,
} from '../api/payments';
import type { SubscriptionPlan } from '../api/subscriptions';
import type { MySubscription } from '../api/userSubscriptions';
import type { LicenseDetail, LicenseListItem } from '../api/licenses';
import { verifyQuote } from './requests';
import { isCalendarDate, isSeoulTimestamp } from '../utils/purchaseReturn';

export const email = 'buyer@example.invalid';
export const identity = 'ats-local-14r-20261220';
const fixtureSha = '81fd3fb74688f7a9d9cd5392d1e4dfa68354ced183bb074c8d263eecb7089128';
const uuid = /^[a-f0-9]{8}-[a-f0-9]{4}-4[a-f0-9]{3}-[89ab][a-f0-9]{3}-[a-f0-9]{12}$/;
type Policies = NonNullable<PublicCapabilitiesResponse['signupPolicies']>;
const mode = 'JOURNEY ' + identity;
function ensure(value: unknown): asserts value {
  if (!value) throw Error();
}
function checkBuyer(profile: MeResponse, verified: boolean) {
  ensure(
    Number.isSafeInteger(profile.id) &&
      profile.id > 2 &&
      profile.email === email &&
      profile.nickname === 'Buyer14' &&
      profile.role === 'USER' &&
      profile.userType === 'INDIVIDUAL' &&
      profile.isVerified === verified &&
      profile.trialConsentRequired == null,
  );
}

function checkSubscription(
  sub: MySubscription | null,
  order: Order,
  buyerId: number,
): asserts sub is MySubscription {
  const today = new Date(Date.now() + 9 * 3600_000).toISOString().slice(0, 10);
  const q = order.purchaseQuote!;
  ensure(
    sub &&
      Number.isSafeInteger(sub.id) &&
      sub.id > 0 &&
      sub.userId === buyerId &&
      sub.userNickname === 'Buyer14' &&
      !sub.pilotGrantProtected &&
      sub.status === 'ACTIVE' &&
      sub.billingCycle === order.billingCycle &&
      sub.startedAt === today &&
      isCalendarDate(sub.expiresAt) &&
      sub.expiresAt > today &&
      sub.expiresAt === order.expectedNextBillingDate &&
      sub.pendingSubscriptionId == null &&
      sub.pendingBillingCycle == null &&
      sub.subscription.id === order.subscriptionId &&
      sub.subscription.isActive === true &&
      sub.subscription.userType === q.userType &&
      sub.subscription.name === q.planName &&
      sub.subscription.priceMonthly === order.amount &&
      sub.subscription.downloadPerDay === q.downloadPerDay &&
      sub.subscription.maxWhitelistChannels === q.maxWhitelistChannels &&
      sub.subscription.maxPlaylists === q.maxPlaylists,
  );
}
export function checkPolicy(
  raw: unknown,
  expectedRelease: typeof identity | 'ats-local-16-20261220' | 'ats-local-18-20261220' = identity,
): Policies {
  const d = (
    raw as {
      data?: {
        sales: Record<string, unknown>;
        signupPolicies: Policies;
        passwordLoginEnabled: boolean;
        testUsersEnabled: boolean;
      };
    }
  )?.data;
  const s = d?.sales;
  ensure(
    d?.passwordLoginEnabled === true &&
      d.testUsersEnabled === false &&
      Object.keys(d).length === 4 &&
      s?.contractVersion === 1 &&
      Object.keys(s).length === 7 &&
      s.releaseId === expectedRelease &&
      s.environment === 'TEST' &&
      s.phase === 'JOURNEY' &&
      s.signupEnabled === true &&
      s.checkoutEnabled === true &&
      s.downloadsEnabled === true,
  );
  for (const key of ['terms', 'privacy', 'marketing'] as const) {
    const p = d.signupPolicies[key];
    ensure(
      typeof p.version === 'string' &&
        p.version.trim() &&
        typeof p.text === 'string' &&
        p.text.trim(),
    );
  }
  return d.signupPolicies;
}
export async function openJourney(id: string) {
  ensure(id === identity && location.origin === 'http://127.0.0.1:18084');
  const mailLink = location.pathname === '/email-verify';
  let verification = '';
  if (mailLink) {
    const { search, hash } = location;
    history.replaceState(null, '', '/sales-journey');
    verification = search.slice('?token='.length);
    ensure(!hash && search.startsWith('?token=') && uuid.test(verification));
  } else {
    ensure(
      ['/', '/sales-journey'].includes(location.pathname) && !location.search && !location.hash,
    );
  }
  let token = '';
  async function send(path: string, body?: unknown, key?: string) {
    const response = await fetch('/api/' + path, {
      method: body ? 'POST' : 'GET',
      mode: 'same-origin',
      redirect: 'error',
      credentials: 'omit',
      cache: 'no-store',
      referrerPolicy: 'no-referrer',
      signal: AbortSignal.timeout(20000),
      headers: {
        ...(token ? { Authorization: 'Bearer ' + token } : {}),
        'X-ATStudio-App-Mode': mode,
        ...(body ? { 'Content-Type': 'application/json' } : {}),
        ...(key ? { 'Idempotency-Key': key } : {}),
      },
      body: body ? JSON.stringify(body) : undefined,
    });
    const status = path === 'auth/logout' ? 204 : path === 'users' || key ? 201 : 200;
    const media = path === 'tracks/1/download' ? 'application/octet-stream' : 'application/json';
    ensure(
      response.status === status &&
        response.headers.get('X-ATStudio-Sales-Mode') === mode &&
        (status === 204 ||
          response.headers.get('content-type')?.split(';')[0].trim().toLowerCase() === media),
    );
    return response;
  }
  const read = async () => checkPolicy(await (await send('utils/public-capabilities')).json());
  const policies = await read();
  async function request<T>(path: string, body?: unknown, key?: string): Promise<T> {
    ensure(JSON.stringify(await read()) === JSON.stringify(policies));
    if (
      path === 'payments/billing-agreements/consent' ||
      path === 'payments/billing-agreements/confirm'
    )
      verifyQuote(order, plan, 'MONTHLY');
    const res = await send(path, body, key);
    return res.json();
  }
  let buyerId: number,
    plan: SubscriptionPlan,
    order: Order,
    subscription: MySubscription,
    license: LicenseDetail | undefined;
  const key = crypto.randomUUID();
  // One pass per fixture. An uncertain write can only be reconciled outside this page.
  const actions = [
    'signup',
    'verify',
    'login',
    'prepare',
    'consent',
    'confirm',
    'receive',
    'receive',
    'logout',
  ];
  let step = mailLink ? 1 : 0,
    pending = false;
  function action<Args extends unknown[], T>(name: string, work: (...args: Args) => Promise<T>) {
    return async (...args: Args) => {
      ensure(!pending && actions[step] === name);
      pending = true;
      try {
        const result = await work(...args);
        step++;
        pending = false;
        return result;
      } catch {
        token = '';
        verification = '';
        throw Error();
      }
    };
  }
  return {
    policies,
    mailLink,
    signup: action('signup', async (password: string, adultConfirmed: boolean) => {
      ensure(adultConfirmed === true);
      const { data } = await request<{ data: MeResponse }>('users', {
        email,
        nickname: 'Buyer14',
        password,
        phonePersonal: '010-0000-0014',
        phoneCompany: null,
        userType: 'INDIVIDUAL',
        job: 'EDITOR',
        termsVersion: policies.terms.version,
        privacyVersion: policies.privacy.version,
        marketingVersion: policies.marketing.version,
        adultConfirmed,
        termsAgreed: true,
        privacyAgreed: true,
        marketingAgreed: false,
      });
      checkBuyer(data, false);
      buyerId = data.id;
    }),
    verify: action('verify', async (value: string) => {
      const candidate = mailLink ? verification : value.trim();
      verification = '';
      ensure(uuid.test(candidate));
      const response = await request<{ message: string }>('auth/verify-email?token=' + candidate);
      ensure(response.message === '이메일 인증이 완료되었습니다.');
    }),
    login: action('login', async (password: string) => {
      const session = await request<{ data: LoginResponse }>('auth/login', { email, password });
      ensure(
        typeof session.data.accessToken === 'string' &&
          session.data.accessToken.trim() &&
          session.data.tokenType === 'Bearer' &&
          Number.isSafeInteger(session.data.expiresIn) &&
          session.data.expiresIn > 0,
      );
      token = session.data.accessToken;
      const { data: me } = await request<{ data: MeResponse }>('users/me');
      checkBuyer(me, true);
      if (mailLink) buyerId = me.id;
      else ensure(me.id === buyerId);
      const plans = await request<{ dataList: SubscriptionPlan[] }>('subscriptions');
      const chosen = plans.dataList.find(
        (p) => p.id === 1 && p.isActive && p.name === 'STANDARD' && p.userType === 'INDIVIDUAL',
      );
      ensure(chosen && chosen.priceMonthly === 9900 && chosen.downloadPerDay === 5);
      plan = chosen;
      return plan;
    }),
    prepare: action('prepare', async () => {
      const result = await request<{ data: Order }>(
        'payments/billing-agreements/prepare',
        { subscriptionId: plan.id, billingCycle: 'MONTHLY', purpose: 'SUBSCRIBE' },
        key,
      );
      const q = verifyQuote(result.data, plan, 'MONTHLY');
      const checkout = result.data.checkout;
      ensure(
        q.nextAmount === result.data.amount &&
          checkout.type === 'TOSS_BILLING_AUTH' &&
          checkout.method === 'CARD' &&
          checkout.clientKey === 'test_ck_local_inert' &&
          typeof checkout.customerKey === 'string' &&
          checkout.customerKey.trim(),
      );
      order = result.data;
      return order;
    }),
    consent: action('consent', async () => {
      const q = verifyQuote(order, plan, 'MONTHLY');
      const { data } = await request<{ data: string }>('payments/billing-agreements/consent', {
        orderId: order.orderId,
        quoteId: q.quoteId,
        confirmations: q.confirmations.map(() => true),
        renewalAccepted: true,
      });
      ensure(data === q.quoteId);
    }),
    confirm: action('confirm', async () => {
      const q = verifyQuote(order, plan, 'MONTHLY');
      ensure(order.checkout.customerKey);
      const { data } = await request<{ data: BillingAgreementConfirmResponse }>(
        'payments/billing-agreements/confirm',
        {
          orderId: order.orderId,
          quoteId: q.quoteId,
          customerKey: order.checkout.customerKey,
          amount: order.amount,
          authKey: 'mock-journey-14',
        },
      );
      ensure(
        data.provider === 'TOSS' &&
          data.orderId === order.orderId &&
          data.orderStatus === 'DONE' &&
          data.agreementStatus === 'ACTIVE' &&
          data.nextBillingAt === order.expectedNextBillingDate,
      );
      checkSubscription(data.subscription, order, buyerId);
      const { data: sub } = await request<{ data: MySubscription }>('user-subscriptions/me');
      checkSubscription(sub, order, buyerId);
      ensure(sub.id === data.subscription.id);
      subscription = sub;
      return sub;
    }),
    receive: action('receive', async () => {
      ensure(JSON.stringify(await read()) === JSON.stringify(policies));
      checkSubscription(subscription, order, buyerId);
      const audio = await (await send('tracks/1/download')).arrayBuffer();
      const sha = Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256', audio)), (n) =>
        n.toString(16).padStart(2, '0'),
      ).join('');
      ensure(sha === fixtureSha);
      const list = await request<{ dataList: LicenseListItem[] }>('licenses/me');
      ensure(Array.isArray(list.dataList) && list.dataList.length === 1);
      const item = list.dataList[0];
      ensure(
        item.track.id === 1 &&
          Number.isSafeInteger(item.id) &&
          item.id > 0 &&
          typeof item.licenseCode === 'string' &&
          uuid.test(item.licenseCode),
      );
      const { data } = await request<{ data: LicenseDetail }>('licenses/' + item.id);
      const q = order.purchaseQuote!;
      ensure(
        data.id === item.id &&
          data.user.id === buyerId &&
          data.user.nickname === 'Buyer14' &&
          data.track.id === 1 &&
          typeof data.track.title === 'string' &&
          data.track.title.trim() &&
          data.track.title === item.track.title &&
          isSeoulTimestamp(data.issuedAt) &&
          data.issuedAt === item.issuedAt &&
          data.licenseCode === item.licenseCode &&
          Array.isArray(data.periods) &&
          data.periods.length === 1,
      );
      const p = data.periods[0];
      ensure(
        p.orderId === order.orderId &&
          p.audioSha256 === sha &&
          p.audioGeneration === 2 &&
          p.title === data.track.title &&
          p.planName === q.planName &&
          p.userType === q.userType &&
          p.rightsScope === q.rightsScope &&
          p.rightsVersion === q.rightsVersion &&
          p.termsVersion === q.termsVersion &&
          p.startsOn === subscription.startedAt &&
          p.endsOn === subscription.expiresAt &&
          p.validUntil === subscription.expiresAt &&
          p.revoked === false &&
          p.supersededAtKst == null &&
          isSeoulTimestamp(p.recordedAt),
      );
      ensure(
        !license ||
          (license.id === data.id &&
            license.licenseCode === data.licenseCode &&
            license.issuedAt === data.issuedAt &&
            license.periods?.[0].recordedAt === p.recordedAt),
      );
      license = data;
      return { license, bytes: audio.byteLength };
    }),
    logout: action('logout', async () => {
      await send('auth/logout', {});
      token = '';
    }),
  };
}
