import { act, fireEvent, render, screen, waitFor } from '@testing-library/react';
import axios from 'axios';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import { afterEach, beforeEach, expect, it, vi } from 'vitest';
import client from '@/api/client';
import TrialSessionBoundary from '@/router/TrialSessionBoundary';
import { replaceSessionTokens, useAuthStore } from '@/store/authStore';
import type { User } from '@/types';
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
