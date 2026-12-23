// @vitest-environment-options {"url":"http://127.0.0.1:19413/"}
import { afterEach, beforeEach, expect, it, vi } from 'vitest';
import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import client from '@/api/client';
import { useAuthStore } from '@/store/authStore';
import type { User } from '@/types';
import { Checkout } from './PcPages';
import { bootstrapPc, pcCheckout, pcContext, pcMarker, pcOrigin, pcRelease } from './pcTest';
import { fixture } from './restrictedFixture';
import { expectHeldOperations } from '@/test/heldOperations';

vi.hoisted(() => {
  vi.stubEnv('MODE', 'sales-pc-test');
  vi.stubEnv('VITE_APP_MODE', 'sales-pc-test');
  vi.stubEnv('VITE_AUDIO_DOWNLOADS_PAUSED', 'true');
  vi.stubGlobal('__SALES_RELEASE_ID__', 'ats-pc-15-20261220');
});
vi.mock('@/router', () => ({ router: { navigate: vi.fn() } }));
// The frontend type environment contains DOM APIs only. Use the test
// runner's Web Crypto implementation for jsdom and independent SHA-256 fixtures.
const { webcrypto, createHash } = await vi.importActual<{
  webcrypto: Crypto;
  createHash: (algorithm: string) => { update(text: string): { digest(encoding: 'hex'): string } };
}>('node:crypto');

const buyer: User = {
  id: 42,
  nickname: 'Maildeadbeef',
  email: 'buyer@example.invalid',
  isVerified: true,
  userType: 'INDIVIDUAL',
  role: 'USER',
  job: null,
  phoneCompany: null,
  phonePersonal: null,
  companyName: null,
  createdAt: '2026-12-20',
};
const { plan, order, quote } = fixture(pcOrigin);
const subscription = {
  id: 7,
  userId: buyer.id,
  subscription: plan,
  billingCycle: 'MONTHLY',
  status: 'ACTIVE',
  startedAt: '2026-12-20',
  expiresAt: '2027-01-20',
};
const outcome = {
  orderStatus: 'DONE',
  purpose: 'SUBSCRIBE',
  userSubscriptionId: 7,
  targetSubscriptionId: 1,
  targetBillingCycle: 'MONTHLY',
};
const agreement = {
  provider: 'TOSS',
  status: 'ACTIVE',
  subscription,
  nextBillingAt: subscription.expiresAt,
};
const adapter = client.defaults.adapter;
const base = '/payments/billing-agreements/';
const verify = '/users/me';
const callback =
  '/subscriptions/checkout/success?orderId=' + order.orderId + '&amount=9900&purchase=1';
const auth = '&authKey=fixture&customerKey=' + order.checkout.customerKey;
const posts = vi.fn();
const sdk = vi.fn();
let replies: Record<string, unknown>;
let marker: string;
function policy(text: string) {
  return { text, version: 'pc15-20261220@' + createHash('sha256').update(text).digest('hex') };
}
function supply(sales = {}, terms = policy('미확정 거래는 대조 후 정리합니다.')) {
  const data = {
    sales: {
      releaseId: pcRelease,
      environment: 'TEST',
      phase: 'RESTRICTED',
      clientKey: order.checkout.clientKey,
      contractVersion: 1,
      ownerId: buyer.id,
      downloadsEnabled: false,
      planId: 1,
      ...sales,
    },
    passwordLoginEnabled: true,
    testUsersEnabled: false,
    emailVerification: { enabled: true, deliveryMode: 'REMOTE_SMTP' },
    signupPolicies: { terms, privacy: policy('시험 자료 정리'), marketing: policy('광고 없음') },
  };
  vi.stubGlobal(
    'fetch',
    vi.fn(
      async () =>
        new Response(JSON.stringify({ data }), {
          headers: { 'X-ATStudio-Sales-Mode': marker, 'Content-Type': 'application/json' },
        }),
    ),
  );
  return bootstrapPc();
}
function show(path: string) {
  return render(
    <MemoryRouter initialEntries={[path]}>
      <Checkout />
    </MemoryRouter>,
  );
}
beforeEach(async () => {
  marker = pcMarker;
  vi.stubGlobal('crypto', webcrypto);
  vi.spyOn(Date, 'now').mockReturnValue(Date.parse('2026-12-20T12:00:00+09:00'));
  vi.stubGlobal(
    'TossPayments',
    vi.fn(() => ({ payment: () => ({ requestBillingAuth: sdk }) })),
  );
  await supply();
  replies = {
    [verify]: buyer,
    [base + 'prepare']: order,
    [base + 'consent']: quote.quoteId,
    [base + 'confirm']: outcome,
    ['/payments/orders/' + order.orderId + '/outcome']: outcome,
    '/user-subscriptions/me': subscription,
    [base + 'me']: agreement,
  };
  client.defaults.adapter = async (config) => {
    if (config.headers.get('X-ATStudio-App-Mode') !== pcMarker) throw Error();
    const path = config.url!;
    if (config.method === 'post') posts(path, JSON.parse(config.data));
    const data = path === '/subscriptions' ? { dataList: [plan] } : { data: replies[path] };
    return {
      config,
      headers: { 'x-atstudio-sales-mode': marker },
      data,
      status: 200,
      statusText: 'OK',
    };
  };
  useAuthStore.getState().login('synthetic', buyer);
});
afterEach(() => {
  client.defaults.adapter = adapter;
  useAuthStore.getState().clearSession();
  vi.restoreAllMocks();
  vi.clearAllMocks();
  vi.unstubAllGlobals();
  vi.stubGlobal('__SALES_RELEASE_ID__', pcRelease);
});

it('fails closed on mixed releases, invalid scope or unverified policy documents', async () => {
  expect(pcContext().scope.ownerId).toBe(42);
  for (const change of [
    { releaseId: 'other' },
    { environment: 'LIVE' },
    { phase: 'OPEN' },
    { ownerId: 0 },
    { planId: 2 },
    { contractVersion: 2 },
    { downloadsEnabled: true },
    { clientKey: 'test_ck_local_inert' },
    { clientKey: 'live_ck_fixture' },
  ]) {
    await expect(supply(change)).rejects.toThrow();
    expect(pcContext).toThrow();
  }
  for (const doc of [
    { ...policy('original'), text: 'altered' },
    policy('Local rehearsal only'),
    { ...policy('valid'), version: 'legacy' },
  ])
    await expect(supply({}, doc)).rejects.toThrow();
  marker = 'OTHER';
  await expect(supply()).rejects.toThrow();
  marker = pcMarker;
  vi.stubGlobal('location', { origin: 'http://localhost:19413' });
  await expect(supply()).rejects.toThrow();
});

it('binds real checkout, per-tab quote and authenticated readback to one confirmation', async () => {
  const entry = show(pcCheckout);
  const button = await screen.findByRole('button', { name: '결제수단 등록 및 첫 결제하기' });
  expect(button).toBeDisabled();
  const checks = screen.getAllByRole('checkbox');
  expect(checks).toHaveLength(6);
  for (const check of checks) fireEvent.click(check);
  fireEvent.click(button);
  await waitFor(() => expect(sdk).toHaveBeenCalledTimes(1));
  expect(sdk).toHaveBeenCalledWith({
    method: 'CARD',
    successUrl: pcOrigin + callback,
    failUrl: pcOrigin + callback.replace('success', 'fail'),
  });
  expect(posts).toHaveBeenCalledWith(base + 'consent', {
    orderId: order.orderId,
    quoteId: quote.quoteId,
    confirmations: Array(5).fill(true),
    renewalAccepted: true,
  });
  expect(localStorage.length).toBe(0);
  expect(
    Object.keys(sessionStorage).every((key) => key.startsWith('atstudio.pc.' + pcRelease + '.')),
  ).toBe(true);
  entry.unmount();
  const done = show(callback + auth);
  await screen.findByText('TEST 결제 확인 완료');
  expect(posts).toHaveBeenLastCalledWith(
    base + 'confirm',
    expect.objectContaining({ quoteId: quote.quoteId, orderId: order.orderId, amount: 9900 }),
  );
  done.unmount();
  show(callback + auth);
  await screen.findByText('자동결제 인증 정보가 올바르지 않습니다.');
  expect(posts).toHaveBeenCalledTimes(3);
});

it.each([
  callback,
  callback.replace('&purchase=1', ''),
  callback + '&purchase=1',
  callback.replace('9900', '1'),
])('rejects unbound return %s', async (path) => {
  show(path + auth);
  await screen.findByText('자동결제 인증 정보가 올바르지 않습니다.');
  expect(posts).not.toHaveBeenCalled();
});
it.each([
  { id: 43 },
  { isVerified: false },
  { userType: 'BUSINESS' },
  { role: 'ADMIN' },
  { trialConsentRequired: true },
])('blocks changed identity before prepare %j', async (change) => {
  replies[verify] = { ...buyer, ...change };
  show(pcCheckout);
  await screen.findByText('지정된 시험 계정으로 로그인해 주세요.');
  expect(posts).not.toHaveBeenCalled();
});
it('rejects a mixed response and refuses unapproved API paths', async () => {
  marker = 'OTHER';
  await expect(client.get(verify)).rejects.toThrow();
  marker = pcMarker;
  await expect(client.post('/auth/refresh')).rejects.toThrow();
  expect(posts).not.toHaveBeenCalled();
});

it('stops all 37 held operations before PC dispatch', async () => {
  await expectHeldOperations('현재 조회만 가능합니다.');
});
