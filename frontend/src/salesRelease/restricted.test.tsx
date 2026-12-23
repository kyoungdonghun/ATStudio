import { afterEach, beforeEach, it, expect, vi } from 'vitest';
import { render, screen, fireEvent, cleanup } from '@testing-library/react';
import { Restricted } from './restricted';
import { matchesRestricted } from './hold';
import { localClient, verifyQuote } from './requests';
import {
  planScope,
  purchaseConfirmations,
  renewalConsent,
  cancellationMethod,
} from '../utils/purchaseTerms';
import type { SubscriptionPlan } from '../api/subscriptions';
import type { BillingAgreementPrepareResponse } from '../api/payments';
const id = 'local-test';
const sales = {
  phase: 'RESTRICTED',
  environment: 'TEST',
  releaseId: id,
  contractVersion: 1,
  signupEnabled: false,
  checkoutEnabled: false,
  downloadsEnabled: false,
};
const data = { sales, passwordLoginEnabled: true, testUsersEnabled: false };
const plan = {
  id: 1,
  name: 'STANDARD',
  userType: 'INDIVIDUAL',
  priceMonthly: 9000,
  priceYearly: 90000,
  downloadPerDay: 5,
  maxPlaylists: 1,
  maxWhitelistChannels: 1,
  isActive: true,
  description: '',
} as SubscriptionPlan;
const quote = {
  quoteId: 'quote',
  planName: plan.name,
  userType: plan.userType,
  termsVersion: 'candidate-terms-20261219',
  rightsVersion: 'candidate-rights-20261219',
  priceVersion: 'candidate-0-0-0',
  monthlyListPrice: 9000,
  nextAmount: 9000,
  downloadPerDay: 5,
  maxPlaylists: 1,
  maxWhitelistChannels: 1,
  rightsScope: planScope(plan)!,
  confirmations: purchaseConfirmations,
  renewalConsent,
  cancellationMethod,
};
const order = {
  orderId: 'order',
  provider: 'TOSS',
  purpose: 'SUBSCRIBE',
  agreementStatus: 'READY',
  subscriptionId: 1,
  billingCycle: 'MONTHLY',
  amount: 9000,
  currency: 'KRW',
  expiresAt: '2099-01-01T13:30:00',
  expectedNextBillingDate: '2099-02-01',
  purchaseQuote: quote,
  checkout: { type: 'TOSS_BILLING_AUTH' },
} as BillingAgreementPrepareResponse;
beforeEach(() => {
  vi.spyOn(Date, 'now').mockReturnValue(Date.parse('2099-01-01T03:00:00Z'));
});
afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
  vi.restoreAllMocks();
});
it.each([
  { phase: 'HOLD' },
  { environment: 'LIVE' },
  { releaseId: 'bad' },
  { checkoutEnabled: true },
  { downloadsEnabled: true },
  { signupEnabled: true },
])('stays closed on %o', (changes) => {
  expect(matchesRestricted({ data }, id)).toBe(true);
  expect(matchesRestricted({ data: { ...data, sales: { ...sales, ...changes } } }, id)).toBe(false);
});
it('stops before a stale POST', async () => {
  const close = vi.fn();
  const api = localClient(id, close);
  const fetch = vi
    .fn()
    .mockResolvedValue(Response.json({ data: { ...data, passwordLoginEnabled: false } }));
  vi.stubGlobal('fetch', fetch);
  await expect(api.request('auth/login', {})).rejects.toThrow();
  expect(fetch).toHaveBeenCalledTimes(1);
  expect(close).toHaveBeenCalled();
});
it.each(['HOLD ' + id, 'RESTRICTED stale', ''])(
  'rejects a mismatched restricted proxy %s',
  async (mode) => {
    const close = vi.fn();
    const api = localClient(id, close);
    const fetch = vi
      .fn()
      .mockResolvedValueOnce(
        Response.json({ data }, { headers: { 'X-ATStudio-Sales-Mode': mode } }),
      );
    vi.stubGlobal('fetch', fetch);
    await expect(api.request('users/me')).rejects.toThrow();
    expect(fetch).toHaveBeenCalledTimes(1);
    expect(close).toHaveBeenCalledOnce();
  },
);
it.each([401, 403, 200])(
  'stops a session after denied access or response drift %s',
  async (status) => {
    const close = vi.fn();
    const api = localClient(id, close);
    const headers = { 'X-ATStudio-Sales-Mode': 'RESTRICTED ' + id };
    const fetch = vi
      .fn()
      .mockResolvedValueOnce(Response.json({ data }, { headers }))
      .mockResolvedValueOnce(
        Response.json({ data: {} }, { status, headers: status === 200 ? {} : headers }),
      );
    vi.stubGlobal('fetch', fetch);
    api.authenticate('token');
    await expect(api.request('users/me')).rejects.toThrow();
    await expect(api.request('subscriptions')).rejects.toThrow();
    expect(fetch).toHaveBeenCalledTimes(2);
    expect(close).toHaveBeenCalledOnce();
  },
);
it('accepts explicit future price changes and clamps the next Seoul calendar month', () => {
  vi.mocked(Date.now).mockReturnValue(Date.parse('2099-01-30T15:00:00Z'));
  const changed = { ...quote, priceVersion: 'candidate-0-5-0', nextAmount: 9800 };
  const revised = {
    ...order,
    expiresAt: '2099-01-31T00:10:00',
    expectedNextBillingDate: '2099-02-28',
    purchaseQuote: changed,
  };
  expect(verifyQuote(revised, plan, 'MONTHLY')).toEqual(changed);
  expect(() =>
    verifyQuote({ ...revised, expectedNextBillingDate: '2099-03-03' }, plan, 'MONTHLY'),
  ).toThrow();
  const annual = {
    ...revised,
    amount: 90000,
    billingCycle: 'YEARLY' as const,
    expectedNextBillingDate: '2100-01-31',
    purchaseQuote: { ...quote, nextAmount: 90000 },
  };
  expect(verifyQuote(annual, plan, 'YEARLY')).toEqual(annual.purchaseQuote);
});
it.each([
  { confirmations: [] },
  { monthlyListPrice: 5000 },
  { renewalConsent: 'different' },
  { rightsScope: 'different' },
  { rightsVersion: 'stale' },
  { termsVersion: 'stale' },
  { priceVersion: 'candidate-3-3-0' },
  { priceVersion: 'candidate-0-0-9' },
  { nextAmount: 9999 },
])('rejects changed quote %o', (patch) => {
  expect(() =>
    verifyQuote({ ...order, purchaseQuote: { ...quote, ...patch } }, plan, 'MONTHLY'),
  ).toThrow();
});
async function login(role: string) {
  const request = vi
    .fn()
    .mockResolvedValueOnce({ data: { accessToken: 'session' } })
    .mockResolvedValueOnce({
      data: {
        role,
        userType: plan.userType,
        id: 2,
        email: 'test@example.invalid',
        isVerified: true,
      },
    });
  render(
    <Restricted
      client={{
        request,
        authenticate: vi.fn(),
        stop: vi.fn(() => {
          throw Error();
        }),
      }}
    />,
  );
  fireEvent.change(screen.getByLabelText('시험 이메일'), {
    target: { value: 'test@example.invalid' },
  });
  fireEvent.submit(screen.getByText('로그인').closest('form')!);
  await screen.findByText('로그아웃');
  return request;
}
it('clears a provisional token when the identity cannot be confirmed', async () => {
  const stop = vi.fn(() => {
    throw Error();
  });
  const request = vi
    .fn()
    .mockResolvedValueOnce({ data: { accessToken: 'temp' } })
    .mockRejectedValueOnce(new Error());
  render(<Restricted client={{ request, stop, authenticate: vi.fn() }} />);
  fireEvent.submit(screen.getByText('로그인').closest('form')!);
  await screen.findByText(/완료 여부/);
  expect(stop).toHaveBeenCalledOnce();
  expect(screen.queryByText('상품 조회')).toBeNull();
});
it('retains one preparation command when the first response is lost', async () => {
  const request = await login('USER');
  request
    .mockResolvedValueOnce({ dataList: [plan] })
    .mockRejectedValueOnce(new Error())
    .mockResolvedValueOnce({ data: order });
  fireEvent.click(screen.getByText('상품 조회'));
  fireEvent.click(await screen.findByText('시험 주문 준비'));
  await screen.findByText(/완료 여부/);
  fireEvent.click(screen.getByText('시험 주문 준비'));
  await screen.findByText('시험 동의 저장');
  expect(request.mock.calls[3][2]).toBeTruthy();
  expect(request.mock.calls[3]).toEqual(request.mock.calls[4]);
});
it('consents only after five confirmations and renewal, never confirms payment', async () => {
  const request = await login('USER');
  request
    .mockResolvedValueOnce({ dataList: [plan] })
    .mockResolvedValueOnce({ data: order })
    .mockResolvedValueOnce({ data: quote.quoteId });
  fireEvent.click(screen.getByText('상품 조회'));
  fireEvent.click(await screen.findByText('시험 주문 준비'));
  const submit = await screen.findByText('시험 동의 저장');
  const checks = screen.getAllByRole('checkbox');
  expect(checks).toHaveLength(6);
  checks.slice(0, 5).forEach((c) => fireEvent.click(c));
  fireEvent.click(submit);
  expect(request).toHaveBeenCalledTimes(4);
  fireEvent.click(checks[5]);
  fireEvent.click(submit);
  await screen.findByText(/동의를 저장/);
  expect(request).toHaveBeenLastCalledWith('payments/billing-agreements/consent', {
    orderId: 'order',
    quoteId: 'quote',
    confirmations: [true, true, true, true, true],
    renewalAccepted: true,
  });
});
it('shows the server refund and invalidates it when edited', async () => {
  const request = await login('ADMIN');
  request.mockResolvedValueOnce({
    data: {
      start: '2026-09-01',
      received: '2026-12-01',
      paid: 999000,
      monthly: 99900,
      months: 3,
      amount: 699300,
      alreadyReturned: 0,
      usedExtras: 0,
    },
  });
  for (const [name, value] of [
    ['결제 번호', '51'],
    ['사건 참조', 'CASE'],
    ['증빙 참조', 'PROOF'],
    ['접수 시각 (한국)', '2026-12-01T14:00'],
    ['사용한 부가서비스 금액 (원)', '0'],
  ])
    fireEvent.change(screen.getByLabelText(name), { target: { value } });
  fireEvent.click(screen.getByRole('checkbox'));
  fireEvent.click(screen.getByText('환급액 산출'));
  await screen.findByText(/699,300/);
  fireEvent.change(screen.getByLabelText('결제 번호'), { target: { value: '52' } });
  expect(screen.queryByText(/699,300/)).toBeNull();
  request.mockResolvedValueOnce({
    data: {
      start: '2026-09-01',
      received: '2026-12-01',
      paid: 999000,
      monthly: 99900,
      months: 3,
      amount: 749250,
      alreadyReturned: 0,
      usedExtras: 0,
    },
  });
  fireEvent.click(screen.getByText('환급액 산출'));
  await screen.findByText(/완료 여부/);
  expect(screen.queryByText(/749,250/)).toBeNull();
});
