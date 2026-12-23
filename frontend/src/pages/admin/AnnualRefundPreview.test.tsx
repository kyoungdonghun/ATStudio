import { act, fireEvent, render, screen } from '@testing-library/react';
import { afterEach, beforeEach, expect, it, vi } from 'vitest';
import type { AdminSubscriptionPayment, AnnualRefundQuote } from '@/api/admin';
import client from '@/api/client';
import { getAuthSessionGeneration, useAuthStore } from '@/store/authStore';
import type { User } from '@/types';
import AnnualRefundPreview from './AnnualRefundPreview';

vi.hoisted(() => {
  vi.stubEnv('MODE', 'sales-storefront');
  vi.stubEnv('VITE_APP_MODE', 'sales-integrated');
  vi.stubGlobal('__LOCAL_STOREFRONT__', true);
  vi.stubGlobal('__SALES_RELEASE_ID__', 'ats-local-16-20261220');
  vi.stubGlobal('__SALES_ROUTES__', ['POST /api/admin/payments/refund-preview/{paymentId}/annual']);
});
vi.mock('@/router', () => ({ router: { navigate: vi.fn() } }));

const payment: AdminSubscriptionPayment = {
  id: 11,
  userId: 8,
  userNickname: 'buyer',
  orderId: 'year-one',
  subscriptionName: 'STANDARD',
  billingCycle: 'YEARLY',
  provider: 'TOSS',
  amount: 99000,
  paymentStatus: 'DONE',
  providerReference: null,
  createdAt: '2026-01-31T10:00:00',
};
const basis: AnnualRefundQuote = {
  start: '2026-01-31',
  received: '2026-05-03',
  paid: 99000,
  monthly: 9900,
  months: 3,
  usedExtras: 0,
  alreadyReturned: 0,
  amount: 69300,
};
const original = client.defaults.adapter;
let reply: AnnualRefundQuote;
const calls: unknown[] = [];
const admin = { id: 1, role: 'ADMIN', email: 'admin@example.invalid' } as User;
const close = vi.fn();

beforeEach(() => {
  useAuthStore.getState().login('synthetic', admin);
  close.mockClear();
  calls.length = 0;
  reply = basis;
  client.defaults.adapter = async (config) => {
    calls.push([config.method, config.url, JSON.parse(config.data)]);
    return {
      config,
      status: 200,
      statusText: 'OK',
      headers: { 'x-atstudio-sales-mode': 'STOREFRONT ats-local-16-20261220' },
      data: { data: reply },
    };
  };
});

afterEach(() => {
  client.defaults.adapter = original;
  useAuthStore.getState().clearSession();
});

function mount(patch: Partial<AdminSubscriptionPayment> = {}) {
  return render(
    <AnnualRefundPreview
      payment={{ ...payment, ...patch }}
      session={getAuthSessionGeneration()}
      onClose={close}
    />,
  );
}

function submit(received = basis.received, extras = '0') {
  mount();
  const button = screen.getByRole('button', { name: '환급액 산출' });
  fireEvent.change(screen.getByLabelText('사건 참조'), { target: { value: 'case-16' } });
  fireEvent.change(screen.getByLabelText('증빙 참조'), { target: { value: 'proof-16' } });
  fireEvent.change(screen.getByLabelText('접수 시각 (한국)'), {
    target: { value: received + 'T11:59:03' },
  });
  fireEvent.change(screen.getByLabelText('사용한 부가서비스 금액 (원)'), {
    target: { value: extras },
  });
  expect(button).toBeDisabled();
  fireEvent.click(screen.getByRole('checkbox'));
  fireEvent.click(button);
}

it('uses the annual preview only and clears the estimate and confirmation after edits', async () => {
  submit();
  const result = await screen.findByRole('status', { name: '연간 환급액 산출 결과' });
  expect(result).toHaveTextContent('월 정상가 9,900원 × 3개월');
  expect(result).toHaveTextContent('예상 환급액 69,300원');
  expect(calls).toEqual([
    [
      'post',
      '/admin/payments/refund-preview/11/annual',
      {
        caseRef: 'case-16',
        evidenceRef: 'proof-16',
        receivedKst: expect.stringMatching(/^2026-05-03T11:59:03(?:\.000)?$/),
        usedExtras: 0,
        noSubsequentUseConfirmed: true,
      },
    ],
  ]);
  fireEvent.change(screen.getByLabelText('증빙 참조'), { target: { value: 'revised' } });
  expect(screen.queryByRole('status')).toBeNull();
  expect(screen.getByRole('button', { name: '환급액 산출' })).toBeDisabled();
});

it.each([
  { received: '2026-02-28', months: 1, amount: 89100 },
  { received: '2026-03-30', months: 1, amount: 89100 },
  { received: '2026-03-31', months: 2, amount: 79200 },
  { received: '2026-04-30', months: 3, amount: 69300 },
  { received: '2026-05-01', months: 3, amount: 66300, usedExtras: 2000, alreadyReturned: 1000 },
  { start: '2028-02-29', received: '2029-02-28', months: 12, amount: 0 },
])('accepts clamped anniversaries and exact deductions %#', async (patch) => {
  reply = { ...basis, ...patch };
  submit(reply.received, String(reply.usedExtras));
  expect(await screen.findByRole('status')).toHaveTextContent(
    '예상 환급액 ' + reply.amount.toLocaleString('ko-KR') + '원',
  );
});

it.each([
  { monthly: 8250, amount: 74250 },
  { paid: 9900 },
  { months: 2, amount: 79200 },
  { received: '2026-05-04' },
  { start: '2026-02-30' },
  { usedExtras: 1000, amount: 68300 },
  { alreadyReturned: -1000, amount: 70300 },
  { amount: 69301 },
])('rejects a mismatched server estimate %#', async (patch) => {
  reply = { ...basis, ...patch };
  submit();
  expect(await screen.findByRole('alert')).toHaveTextContent('일치하지 않습니다');
  expect(screen.queryByRole('status')).toBeNull();
});

it.each([
  { billingCycle: 'MONTHLY' },
  { provider: null },
  { paymentStatus: 'FAILED' },
  { amount: 9900 },
  { orderId: null },
])('does not allow an unrelated payment %#', (patch) => {
  mount(patch);
  expect(screen.queryByRole('checkbox')).toBeNull();
  expect(calls).toEqual([]);
});

it('does not retain estimates after login replacement', async () => {
  submit();
  await screen.findByRole('status');
  act(() => useAuthStore.getState().login('replacement', admin));
  expect(screen.queryByRole('status')).toBeNull();
  expect(close).toHaveBeenCalled();
});

it('does not render a late response after changing the case', async () => {
  let done!: () => void;
  const pause = new Promise<void>((resolve) => {
    done = resolve;
  });
  let signal: AbortSignal | undefined;
  client.defaults.adapter = async (config) => {
    signal = config.signal as AbortSignal;
    await pause;
    return {
      config,
      status: 200,
      statusText: 'OK',
      headers: { 'x-atstudio-sales-mode': 'STOREFRONT ats-local-16-20261220' },
      data: { data: basis },
    };
  };
  submit();
  fireEvent.change(screen.getByLabelText('사건 참조'), { target: { value: 'other-case' } });
  expect(signal?.aborted).toBe(true);
  await act(async () => {
    done();
    await pause;
  });
  expect(screen.queryByRole('status')).toBeNull();
});
