import { act, fireEvent, render, screen, waitFor } from '@testing-library/react';
import axios from 'axios';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import { afterEach, beforeEach, expect, it, vi } from 'vitest';
import client from '@/api/client';
import TrialSessionBoundary from '@/router/TrialSessionBoundary';
import { replaceSessionTokens, useAuthStore } from '@/store/authStore';
import type { User } from '@/types';
import { cancellationMethod, purchaseConfirmations, renewalConsent } from '@/utils/purchaseTerms';
import SubscriptionPaymentPage from './SubscriptionPaymentPage';

vi.mock('@/router', () => ({ router: { navigate: vi.fn() } }));

const originalAdapter = client.defaults.adapter;
const member: User = {
  id: 7,
  userType: 'INDIVIDUAL',
  nickname: 'fixture',
  role: 'USER',
  email: 'fixture@example.invalid',
  phonePersonal: null,
  phoneCompany: null,
  job: null,
  companyName: null,
  isVerified: true,
  trialConsentRequired: false,
  createdAt: '2026-12-13',
};
const prepare = vi.fn();
const authorize = vi.fn();
const profile = vi.fn();
const route =
  '/subscriptions/checkout?planId=1&userType=INDIVIDUAL&billingCycle=MONTHLY&purpose=BILLING_AGREEMENT';

function mount() {
  return render(
    <MemoryRouter initialEntries={[route]}>
      <Routes>
        <Route element={<TrialSessionBoundary />}>
          <Route path="/subscriptions/checkout" element={<SubscriptionPaymentPage />} />
        </Route>
      </Routes>
    </MemoryRouter>,
  );
}

beforeEach(() => {
  vi.stubEnv('VITE_APP_MODE', 'b2-test');
  sessionStorage.clear();
  localStorage.clear();
  useAuthStore.getState().login('first', member, 'refresh-first');
  authorize.mockReset().mockResolvedValue(undefined);
  window.TossPayments = vi.fn(() => ({
    widgets: vi.fn(),
    payment: () => ({ requestBillingAuth: authorize }),
  }));
  vi.spyOn(axios, 'post').mockRejectedValue(new Error('Unexpected refresh'));
  prepare.mockReset();
  profile.mockReset();
  client.defaults.adapter = async (config) => {
    let data;
    if (config.url === '/users/me') {
      const accepted = profile(config.headers.Authorization);
      if (!accepted) throw { config, response: { status: 401 } };
      data = { data: member };
    } else if (config.url === '/subscriptions') {
      data = { dataList: [{ id: 1, name: 'STANDARD', userType: 'INDIVIDUAL' }] };
    } else if (config.url === '/payments/billing-agreements/prepare') {
      await prepare(config.headers.Authorization);
      data = {
        data: {
          orderId: 'local-order',
          provider: 'TOSS',
          purpose: 'BILLING_AGREEMENT',
          agreementStatus: 'READY',
          subscriptionId: 1,
          billingCycle: 'MONTHLY',
          amount: 0,
          currency: 'KRW',
          expiresAt: '2026-12-31T12:00:00',
          checkout: {
            type: 'TOSS_BILLING_AUTH',
            clientKey: 'test_ck_fixture',
            customerKey: 'fixture',
            successUrl: 'http://localhost/subscriptions/checkout/success',
            failUrl: 'http://localhost/subscriptions/checkout/fail',
            method: 'CARD',
          },
        },
      };
    } else throw new Error('Unexpected test request');
    return { config, data, status: 200, statusText: 'OK', headers: {} };
  };
});

afterEach(() => {
  client.defaults.adapter = originalAdapter;
  delete window.TossPayments;
  useAuthStore.getState().clearSession();
  localStorage.clear();
  sessionStorage.clear();
  vi.restoreAllMocks();
  vi.unstubAllEnvs();
});

it('restores B2 before preparation and preserves TEST card re-registration across token rotation', async () => {
  useAuthStore.setState({ trialStatus: 'unknown' });
  profile.mockReturnValueOnce(false).mockReturnValueOnce(true);
  vi.mocked(axios.post).mockResolvedValueOnce({
    data: { data: { accessToken: 'second', refreshToken: 'refresh-second' } },
  });
  mount();
  expect(screen.getByRole('status')).toHaveTextContent(/이용 상태/);
  expect(prepare).not.toHaveBeenCalled();
  const button = await screen.findByRole('button', { name: '카드 등록하기' });
  expect(profile.mock.calls).toEqual([['Bearer first'], ['Bearer second']]);
  expect(axios.post).toHaveBeenCalledOnce();
  expect(prepare.mock.calls).toEqual([['Bearer second']]);
  act(() => replaceSessionTokens('third', 'refresh-third'));
  fireEvent.click(button);
  await waitFor(() => expect(authorize).toHaveBeenCalledOnce());
  expect(prepare).toHaveBeenCalledOnce();
});

it.each([7, 8])(
  'blocks an old preparation after another accepted login for member %i',
  async (id) => {
    let finish!: () => void;
    prepare.mockReturnValueOnce(
      new Promise<void>((resolve) => {
        finish = resolve;
      }),
    );
    mount();
    await waitFor(() => expect(prepare).toHaveBeenCalledOnce());
    act(() =>
      useAuthStore.getState().login('replacement', { ...member, id }, 'refresh-replacement'),
    );
    await act(async () => finish());
    expect(screen.getByRole('alert')).toHaveTextContent(/로그인 또는 주문 정보/);
    expect(screen.queryByText('local-order')).not.toBeInTheDocument();
    expect(prepare).toHaveBeenCalledOnce();
    expect(authorize).not.toHaveBeenCalled();
  },
);

it('blocks card authorization when another tab has replaced storage before event delivery', async () => {
  mount();
  const button = await screen.findByRole('button', { name: '카드 등록하기' });
  localStorage.setItem('accessToken', 'other-tab');
  localStorage.setItem('refreshToken', 'refresh-other-tab');
  await act(async () => {
    fireEvent.click(button);
  });
  expect(window.TossPayments).not.toHaveBeenCalled();
  expect(authorize).not.toHaveBeenCalled();
  expect(localStorage.getItem('accessToken')).toBe('other-tab');
});

it('sends the exact annual quote through consent and a single matching return', async () => {
  vi.stubEnv('VITE_APP_MODE', 'full');
  vi.spyOn(Date, 'now').mockReturnValue(Date.parse('2026-12-19T12:00:00+09:00'));
  useAuthStore.getState().login('fixture', { ...member, userType: 'BUSINESS' });
  const plan = {
    id: 1,
    name: 'STANDARD',
    isActive: true,
    userType: 'BUSINESS',
    priceMonthly: 19900,
    priceYearly: 199000,
    downloadPerDay: 10,
    maxWhitelistChannels: 2,
    maxPlaylists: 5,
  };
  const quoteId = '11111111-1111-4111-8111-111111111111';
  const orderId = 'annual-fixture';
  const amount = plan.priceYearly;
  const paymentPath = '/payments/billing-agreements';
  const subscription = {
    id: 21,
    userId: member.id,
    subscription: plan,
    billingCycle: 'YEARLY',
    status: 'ACTIVE',
  };
  const requests: unknown[] = [];
  client.defaults.adapter = async (config) => {
    if (config.method === 'post') {
      requests.push([config.url, config.headers.Authorization, JSON.parse(config.data)]);
    }
    const responses: Record<string, unknown> = {
      '/subscriptions': { dataList: [plan] },
      [paymentPath + '/prepare']: {
        data: {
          orderId,
          amount,
          currency: 'KRW',
          purpose: 'SUBSCRIBE',
          subscriptionId: 1,
          billingCycle: 'YEARLY',
          provider: 'TOSS',
          agreementStatus: 'READY',
          expectedNextBillingDate: '2027-12-19',
          expiresAt: '2026-12-19T12:15:00.123456',
          checkout: {
            type: 'TOSS_BILLING_AUTH',
            clientKey: 'test_ck_fixture',
            customerKey: 'fixture',
            successUrl: window.location.origin + '/subscriptions/checkout/success',
            failUrl: window.location.origin + '/subscriptions/checkout/fail',
            method: 'CARD',
          },
          purchaseQuote: {
            quoteId,
            planName: plan.name,
            userType: plan.userType,
            downloadPerDay: plan.downloadPerDay,
            maxWhitelistChannels: plan.maxWhitelistChannels,
            maxPlaylists: plan.maxPlaylists,
            monthlyListPrice: plan.priceMonthly,
            nextAmount: amount,
            termsVersion: 'terms-1',
            rightsVersion: 'rights-1',
            priceVersion: 'pricing-1',
            rightsScope: '자사 채널 일반 영상만 허용 (고객 납품 및 광고 제외)',
            cancellationMethod,
            confirmations: purchaseConfirmations,
            renewalConsent,
          },
        },
      },
      [paymentPath + '/consent']: { data: quoteId },
      [paymentPath + '/confirm']: { data: { orderId, orderStatus: 'DONE' } },
      ['/payments/orders/' + orderId + '/outcome']: {
        data: {
          targetSubscriptionId: 1,
          targetBillingCycle: 'YEARLY',
          userSubscriptionId: 21,
          purpose: 'SUBSCRIBE',
          orderStatus: 'DONE',
        },
      },
      [paymentPath + '/me']: { data: { provider: 'TOSS', subscription, status: 'ACTIVE' } },
      '/user-subscriptions/me': { data: subscription },
    };
    const data = responses[config.url ?? ''];
    if (!data) throw new Error('Unexpected test request');
    return { config, data, status: 200, statusText: 'OK', headers: {} };
  };
  function visit(path: string) {
    return render(
      <MemoryRouter initialEntries={[path]}>
        <Routes>
          <Route path="/subscriptions/checkout" element={<SubscriptionPaymentPage />} />
          <Route path="/subscriptions/checkout/success" element={<SubscriptionPaymentPage />} />
          <Route path="/subscriptions/manage" element={<p>확인 완료</p>} />
        </Routes>
      </MemoryRouter>,
    );
  }
  const page = visit(
    '/subscriptions/checkout?planId=1&userType=BUSINESS&billingCycle=YEARLY&purpose=SUBSCRIBE',
  );
  const submit = await screen.findByRole('button', { name: /첫 결제하기/ });
  expect(screen.getByText(/자사 채널 일반 영상만/)).toHaveTextContent('고객 납품 및 광고 제외');
  expect(screen.getByText('₩19,900')).toBeVisible();
  for (const text of purchaseConfirmations) {
    fireEvent.click(screen.getByRole('checkbox', { name: text }));
  }
  expect(submit).toBeDisabled();
  fireEvent.click(screen.getByRole('checkbox', { name: renewalConsent }));
  fireEvent.click(submit);
  await waitFor(() => expect(authorize).toHaveBeenCalledOnce());
  await act(async () => fireEvent.click(submit));
  expect(authorize).toHaveBeenCalledOnce();
  page.unmount();
  const success = new URL(authorize.mock.calls[0][0].successUrl);
  const callback = success.pathname + success.search + '&authKey=synthetic&customerKey=fixture';
  const returned = visit(callback);
  expect(await screen.findByText('확인 완료')).toBeVisible();
  returned.unmount();
  visit(callback);
  expect(await screen.findByRole('alert')).toHaveTextContent('인증 정보가 올바르지 않습니다');
  fireEvent.click(screen.getByRole('button', { name: '상태 다시 확인' }));
  expect(await screen.findByText('확인 완료')).toBeVisible();
  expect(requests).toEqual([
    [
      paymentPath + '/prepare',
      'Bearer fixture',
      { subscriptionId: 1, billingCycle: 'YEARLY', purpose: 'SUBSCRIBE' },
    ],
    [
      paymentPath + '/consent',
      'Bearer fixture',
      { orderId, quoteId, confirmations: [true, true, true, true, true], renewalAccepted: true },
    ],
    [
      paymentPath + '/confirm',
      'Bearer fixture',
      { orderId, quoteId, amount, authKey: 'synthetic', customerKey: 'fixture' },
    ],
  ]);
});
