import { afterEach, expect, it, vi, beforeEach } from 'vitest';
import { render, screen, fireEvent } from '@testing-library/react';
import { MemoryRouter, Routes, Route } from 'react-router-dom';
import client from '@/api/client';
import { useAuthStore } from '@/store/authStore';
import type { User } from '@/types';
import {
  isLocalBuyer,
  isLocalPlan,
  isLocalReturn,
  isLocalSubscription,
  storefront,
} from '@/config/storefront';
import SubscriptionPlanPage from '@/pages/public/SubscriptionPlanPage';
import type { MySubscription } from '@/api/userSubscriptions';
import SubscriptionPaymentPage from '@/pages/subscriber/SubscriptionPaymentPage';
import SubscriptionManagePage from '@/pages/subscriber/SubscriptionManagePage';
import ProfilePage from '@/pages/subscriber/ProfilePage';
import EmailVerifyPage from '@/pages/auth/EmailVerifyPage';
import { createLoginPath, getSafeLoginReturnTarget } from '@/utils/loginReturn';
import { loadTossPaymentsSdk } from './localBilling';

vi.hoisted(() => {
  vi.stubEnv('MODE', 'sales-storefront');
  vi.stubEnv('VITE_APP_MODE', 'sales-integrated');
  vi.stubGlobal('__LOCAL_STOREFRONT__', true);
  vi.stubGlobal('__SALES_RELEASE_ID__', 'ats-local-16-20261220');
  vi.stubGlobal('__SALES_ROUTES__', [
    'GET /api/users/me',
    'GET /api/utils/public-capabilities',
    'GET /api/subscriptions',
    'GET /api/user-subscriptions/me',
    'GET /api/payments/orders/{orderID}/outcome',
    'GET /api/payments/billing-agreements/me',
    'POST /api/payments/billing-agreements/confirm',
    'POST /api/payments/billing-agreements/prepare',
    'GET /api/tracks/{trackId}/download',
    'GET /api/auth/verify-email',
  ]);
});
vi.mock('@/router', () => ({ router: { navigate: vi.fn() } }));
const original = client.defaults.adapter;
const buyer: User = {
  id: 8,
  userType: 'INDIVIDUAL',
  role: 'USER',
  email: 'buyer@example.invalid',
  nickname: 'Buyer14',
  isVerified: true,
  phonePersonal: null,
  phoneCompany: null,
  companyName: null,
  job: null,
  createdAt: '2026-12-20',
};
const plan: MySubscription['subscription'] = {
  id: 1,
  name: 'STANDARD',
  description: 'synthetic',
  userType: 'INDIVIDUAL',
  priceMonthly: 9900,
  priceYearly: 99000,
  isActive: true,
  downloadPerDay: 5,
  maxPlaylists: 1,
  maxWhitelistChannels: 1,
};
const sub: MySubscription = {
  id: 5,
  userId: buyer.id,
  subscription: plan,
  billingCycle: 'MONTHLY',
  status: 'ACTIVE',
  startedAt: '2026-12-20',
  expiresAt: '2027-01-20',
  pendingBillingCycle: null,
  pendingSubscriptionId: null,
};
const callback = 'orderId=fixture&amount=9900&purchase=1';
const auth = '&authKey=mock-journey-14&customerKey=local-customer';
const calls: string[] = [];
let current: MySubscription;
let nextDate: string;
function mount(path: string) {
  return render(
    <MemoryRouter initialEntries={[path]}>
      <Routes>
        <Route path="/subscriptions" element={<SubscriptionPlanPage />} />
        <Route path="/subscriptions/checkout/*" element={<SubscriptionPaymentPage />} />
        <Route path="/subscriptions/manage" element={<SubscriptionManagePage />} />
        <Route path="/profile" element={<ProfilePage />} />
        <Route path="/email-verify" element={<EmailVerifyPage />} />
      </Routes>
    </MemoryRouter>,
  );
}
beforeEach(() => {
  expect(storefront).toBe(true);
  vi.spyOn(Date, 'now').mockReturnValue(Date.parse('2026-12-20T10:00:00+09:00'));
  useAuthStore.getState().login('synthetic', buyer);
  calls.length = 0;
  current = sub;
  nextDate = sub.expiresAt;
  client.defaults.adapter = async (config) => {
    calls.push(config.method + ' ' + config.url);
    const payload: Record<string, unknown> = {
      '/users/me': { data: buyer },
      '/subscriptions': { dataList: [current.subscription] },
      '/user-subscriptions/me': { data: current },
      '/payments/orders/fixture/outcome': {
        data: {
          purpose: 'SUBSCRIBE',
          orderStatus: 'DONE',
          userSubscriptionId: sub.id,
          targetSubscriptionId: 1,
          targetBillingCycle: current.billingCycle,
        },
      },
      '/payments/billing-agreements/me': {
        data: {
          provider: 'TOSS',
          status: 'ACTIVE',
          cancelledAt: null,
          nextBillingAt: nextDate,
          subscription: current,
        },
      },
    };
    return {
      config,
      status: 200,
      statusText: 'OK',
      headers: { 'x-atstudio-sales-mode': 'STOREFRONT ats-local-16-20261220' },
      data: payload[config.url!],
    };
  };
});
afterEach(() => {
  client.defaults.adapter = original;
  useAuthStore.getState().clearSession();
  vi.restoreAllMocks();
});

it.each([
  { id: 2 },
  { isVerified: false },
  { role: 'ADMIN' as const },
  { email: 'user@example.invalid' },
  { userType: 'BUSINESS' as const },
  { trialConsentRequired: true },
])('hides checkout and blocks direct requests for non-buyers %#', async (patch) => {
  const user = { ...buyer, ...patch };
  expect(isLocalBuyer(user)).toBe(false);
  useAuthStore.getState().login('switched', user);
  mount(
    '/subscriptions/checkout?planId=1&userType=INDIVIDUAL&billingCycle=MONTHLY&purpose=SUBSCRIBE',
  );
  expect(await screen.findByRole('alert')).toHaveTextContent('시험 구매자만');
  await expect(client.post('/payments/billing-agreements/prepare', {})).rejects.toThrow();
  await expect(client.get('/tracks/1/download')).rejects.toThrow();
  expect(calls).toEqual([]);
});
it('reaches the existing subscription without claiming that a buyer cannot make changes anywhere', async () => {
  mount('/profile?tab=subscription');
  await screen.findByText('2027.01.20');
  const links = screen.getAllByRole('button', { name: '구독 관리' });
  fireEvent.click(links[links.length - 1]);
  expect(await screen.findByText(/이용 중 · 만료일/)).toBeVisible();
  expect(screen.queryByText(/현재 계정은 조회 전용/)).toBeNull();
  expect(calls.some((call) => call.startsWith('post'))).toBe(false);
});
it.each([
  { userId: 9 },
  { startedAt: '2026-12-21' },
  { expiresAt: '2026-12-19' },
  { expiresAt: '2026-13-31' },
  { pendingSubscriptionId: 4 },
  { status: 'EXPIRED' as const },
  { billingCycle: 'YEARLY' as const },
  { subscription: { ...plan, priceMonthly: 0 } },
])('does not show stale or mismatched access %#', async (patch) => {
  current = { ...sub, ...patch };
  expect(isLocalSubscription(current, buyer.id)).toBe(false);
  mount('/subscriptions/manage');
  expect(await screen.findByRole('button', { name: '다시 시도' })).toBeVisible();
  expect(screen.queryByText(/이용 중 · 만료일/)).toBeNull();
});
it.each([
  callback.replace('&purchase=1', '') + auth,
  callback + auth + '&purchase=1',
  callback + auth + '&returnAmount=9900',
  callback.replace('9900', '1') + auth,
  callback + auth.replace('mock-journey-14', 'other'),
  callback + '&authKey=mock-journey-14',
  callback + '&purpose=BILLING_AGREEMENT',
])('refuses malformed callbacks before dispatch %#', async (query) => {
  mount('/subscriptions/checkout/success?' + query);
  expect(await screen.findByRole('alert')).toHaveTextContent('인증 정보가 올바르지 않습니다');
  expect(calls).toEqual([]);
});
it.each([
  { priceMonthly: 12900 },
  { priceYearly: 129000 },
  { priceMonthly: 12900, priceYearly: 129000 },
  { priceMonthly: 1, priceYearly: 9900 },
  { priceMonthly: 15000, priceYearly: 99_999_999 },
  { monthlyPriceVersion: 1 },
  { yearlyPriceVersion: 2 },
])('keeps paid access but holds new orders on catalog change %#', async (prices) => {
  const subscription = { ...plan, ...prices };
  current = { ...sub, subscription };
  expect(isLocalPlan(subscription)).toBe(false);
  expect(isLocalSubscription(current, buyer.id)).toBe(true);
  expect(isLocalSubscription(current, buyer.id + 1)).toBe(false);
  expect(isLocalSubscription({ ...current, status: 'EXPIRED' }, buyer.id)).toBe(false);
  current = { ...current, billingCycle: 'YEARLY', expiresAt: '2027-12-20' };
  expect(isLocalSubscription(current, buyer.id)).toBe(true);
  mount('/subscriptions');
  expect(await screen.findByText(/아래 금액은 현재 판매가/)).toBeVisible();
  expect(screen.getByRole('button', { name: '현재 플랜' })).toBeDisabled();
  expect(calls.some((call) => call.startsWith('post'))).toBe(false);
});
it.each([
  { id: 2 },
  { downloadPerDay: 8 },
  { isActive: false },
  { priceYearly: 100_000_000 },
  { priceMonthly: -1 },
  { priceMonthly: 1.25 },
  { priceYearly: NaN },
  { monthlyPriceVersion: -1 },
])('rejects unrelated plan drift after repricing %#', (patch) => {
  const subscription = { ...plan, priceMonthly: 12900, ...patch };
  expect(isLocalSubscription({ ...sub, subscription }, buyer.id)).toBe(false);
});
it('preserves the original amount and period on callback recovery after repricing', async () => {
  current = {
    ...sub,
    billingCycle: 'YEARLY',
    expiresAt: '2027-12-20',
    subscription: { ...plan, priceMonthly: 12900, priceYearly: 129000 },
  };
  nextDate = current.expiresAt;
  mount('/subscriptions/checkout/success?' + callback.replace('9900', '99000'));
  expect(await screen.findByText('이용 중 · 만료일 2027.12.20')).toBeVisible();
  expect(calls.some((call) => call.startsWith('post'))).toBe(false);
});
it.each(['MONTHLY', 'YEARLY'] as const)(
  'preserves paid %s access after renewal cancellation through the final Seoul day',
  async (billingCycle) => {
    const expiresAt = billingCycle === 'YEARLY' ? '2027-12-20' : '2027-01-20';
    current = {
      ...sub,
      billingCycle,
      status: 'CANCELLED',
      expiresAt,
      subscription: { ...plan, priceMonthly: 12900, yearlyPriceVersion: 7 },
    };
    vi.mocked(Date.now).mockReturnValue(Date.parse(expiresAt + 'T23:59:59+09:00'));
    expect(isLocalSubscription(current, buyer.id)).toBe(true);
    expect(isLocalSubscription(current, buyer.id + 1)).toBe(false);
    expect(isLocalSubscription({ ...current, pilotGrantProtected: true }, buyer.id)).toBe(false);
    const view = mount('/subscriptions');
    expect(await screen.findByText(/자동 갱신 해지 · 만료일/)).toBeVisible();
    expect(screen.getByRole('button', { name: '현재 플랜' })).toBeDisabled();
    view.unmount();
    mount('/profile?tab=subscription');
    expect(await screen.findByText('자동 갱신 해지')).toBeVisible();
    const links = screen.getAllByRole('button', { name: '구독 관리' });
    fireEvent.click(links[links.length - 1]);
    const banner = await screen.findByText(/자동 갱신 해지 · 만료일/);
    expect(banner).toHaveTextContent(expiresAt.replace(/-/g, '.') + '까지 이용 가능');
    expect(calls.some((call) => call.startsWith('post'))).toBe(false);
    vi.mocked(Date.now).mockReturnValue(Date.parse(expiresAt + 'T23:59:59+09:00') + 1000);
    expect(isLocalSubscription(current, buyer.id)).toBe(false);
  },
);
it('does not treat a cancelled renewal as a fresh checkout success', async () => {
  current = { ...sub, status: 'CANCELLED' };
  mount('/subscriptions/checkout/success?' + callback);
  expect(await screen.findByRole('button', { name: '상태 다시 확인' })).toBeVisible();
  expect(calls.some((call) => call.startsWith('post'))).toBe(false);
});
it('recovers an annual payment only with matching cycle and amount', async () => {
  current = { ...sub, billingCycle: 'YEARLY', expiresAt: '2027-12-20' };
  nextDate = current.expiresAt;
  mount('/subscriptions/checkout/success?' + callback.replace('9900', '99000'));
  expect(await screen.findByText('이용 중 · 만료일 2027.12.20')).toBeVisible();
  expect(calls.filter((call) => call.startsWith('post'))).toEqual([]);
});
it('blocks annual callbacks returning a monthly entitlement', async () => {
  mount('/subscriptions/checkout/success?' + callback.replace('9900', '99000'));
  expect(await screen.findByRole('button', { name: '상태 다시 확인' })).toBeVisible();
  expect(calls.filter((call) => call.startsWith('post'))).toEqual([]);
});
it('accepts leap day annual access only to the matching end date', () => {
  const year = {
    ...sub,
    billingCycle: 'YEARLY' as const,
    startedAt: '2028-02-29',
    expiresAt: '2029-02-28',
  };
  vi.mocked(Date.now).mockReturnValue(Date.parse('2028-03-03T00:00:00Z'));
  expect(isLocalSubscription(year, buyer.id)).toBe(true);
  expect(isLocalSubscription({ ...year, expiresAt: '2029-03-01' }, buyer.id)).toBe(false);
  expect(
    isLocalSubscription({ ...year, subscription: { ...plan, priceYearly: 0 } }, buyer.id),
  ).toBe(false);
});
it('requires a matching next billing date on read-only reconciliation and never repeats confirmation', async () => {
  nextDate = '2026-01-01';
  mount('/subscriptions/checkout/success?' + callback);
  const recheck = await screen.findByRole('button', { name: '상태 다시 확인' });
  nextDate = sub.expiresAt;
  fireEvent.click(recheck);
  expect(await screen.findByText(/이용 중 · 만료일/)).toBeVisible();
  expect(calls.filter((call) => call.startsWith('post'))).toEqual([]);
  expect(calls.filter((call) => call.endsWith('/outcome'))).toHaveLength(2);
});
it('does not confirm an authenticated callback without the consumed quote', async () => {
  expect(isLocalReturn(new URLSearchParams(callback + auth), true)).toBe(true);
  mount('/subscriptions/checkout/success?' + callback + auth);
  expect(await screen.findByRole('alert')).toHaveTextContent('인증 정보가 올바르지 않습니다');
  expect(calls).toEqual([]);
});
it('does not offer verification for a repeated token parameter', () => {
  const test = '11111111-1111-4111-8111-111111111111';
  mount('/email-verify?token=' + test + '&token=' + test);
  expect(screen.queryByRole('button', { name: '메일 인증' })).toBeNull();
  expect(calls).toEqual([]);
});
it('keeps the mock handoff on one order and rejects credential-bearing or conflicting callbacks', async () => {
  const origin = 'http://127.0.0.1:18084';
  const replace = vi.fn();
  const originalLocation = window.location;
  vi.stubGlobal('location', { origin, replace });
  try {
    const sdk = await loadTossPaymentsSdk();
    const run = sdk('test_ck_local_inert').payment({
      customerKey: 'local-customer',
    }).requestBillingAuth;
    const successUrl = origin + '/subscriptions/checkout/success?' + callback;
    const failUrl = origin + '/subscriptions/checkout/fail?' + callback;
    const valid = { method: 'CARD', successUrl, failUrl };
    for (const altered of [
      failUrl + '#origin',
      failUrl.replace('fixture', 'other'),
      failUrl.replace('127.', 'invalid@127.'),
    ]) {
      await expect(run({ ...valid, failUrl: altered })).rejects.toThrow();
    }
    expect(replace).not.toHaveBeenCalled();
    await run(valid);
    expect(replace).toHaveBeenCalledWith(successUrl + auth);
  } finally {
    vi.stubGlobal('location', originalLocation);
  }
});

it('clears local authentication values before the login redirect, including a direct return target', () => {
  const path = '/subscriptions/checkout/success';
  const search = '?' + callback + auth;
  const login = createLoginPath({ pathname: path, search });
  const destination = new URL(login, 'https://example.invalid').searchParams.get('returnTo');
  expect(destination).toBe(path + '?' + callback);
  expect(getSafeLoginReturnTarget(path + search)).toBe(destination);
  expect(getSafeLoginReturnTarget(path + search + '&purchase=1')).toBeNull();
  expect(getSafeLoginReturnTarget(path.replace('success', 'fail') + search)).toBeNull();
  expect(getSafeLoginReturnTarget('/subscriptions/checkout' + search)).toBeNull();
});
it('loads signup policies through the auth API after storefront startup and rejects the earlier app', async () => {
  const { fetchPublicCapabilities } = await import('@/api/auth');
  const doc = { version: 'fixture', text: 'Test' };
  const signupPolicies = { terms: doc, privacy: doc, marketing: doc };
  const sales = {
    releaseId: 'ats-local-16-20261220',
    contractVersion: 1,
    phase: 'JOURNEY',
    environment: 'TEST',
    signupEnabled: true,
    checkoutEnabled: true,
    downloadsEnabled: true,
  };
  client.defaults.adapter = async (config) => ({
    config,
    status: 200,
    statusText: 'OK',
    headers: { 'x-atstudio-sales-mode': 'STOREFRONT ats-local-16-20261220' },
    data: { data: { sales, signupPolicies, passwordLoginEnabled: true, testUsersEnabled: false } },
  });
  await expect(fetchPublicCapabilities()).resolves.toMatchObject({
    signupPolicies,
    emailVerification: { enabled: true, deliveryMode: 'LOCAL_SMTP' },
  });
  sales.releaseId = 'ats-local-14r-20261220';
  await expect(fetchPublicCapabilities()).rejects.toThrow();
});
