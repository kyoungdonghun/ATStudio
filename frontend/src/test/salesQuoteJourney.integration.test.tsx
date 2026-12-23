import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter, Routes, Route } from 'react-router-dom';
import { afterEach, expect, it, vi } from 'vitest';
import client from '@/api/client';
import SubscriptionPaymentPage from '@/pages/subscriber/SubscriptionPaymentPage';
import { useAuthStore } from '@/store/authStore';
import { cancellationMethod, purchaseConfirmations, renewalConsent } from '@/utils/purchaseTerms';

vi.mock('@/router', () => ({ router: { navigate: vi.fn() } }));
const adapter = client.defaults.adapter;
afterEach(() => {
  client.defaults.adapter = adapter;
  useAuthStore.getState().clearSession();
  sessionStorage.clear();
  vi.unstubAllGlobals();
  vi.unstubAllEnvs();
  vi.restoreAllMocks();
});

function mount(path: string) {
  return render(
    <MemoryRouter initialEntries={[path]}>
      <Routes>
        <Route path="/subscriptions/checkout/*" element={<SubscriptionPaymentPage />} />
        <Route path="/subscriptions/manage" element={<p>구독 관리 도착</p>} />
      </Routes>
    </MemoryRouter>,
  );
}

// Isolated component journey. The packaged preview must still block the checkout route.
it.each([
  ['MONTHLY', 'subscription id'],
  ['YEARLY', 'subscription id'],
  ['MONTHLY', 'member'],
  ['YEARLY', 'agreement owner'],
  ['YEARLY', 'missing owner'],
  ['MONTHLY', 'agreement status'],
  ['YEARLY', 'plan type'],
  ['YEARLY', 'different plan'],
  ['MONTHLY', 'different cycle'],
  ['YEARLY', 'lost confirmation response'],
])(
  'reconciles %s via the HTTP adapter after %s mismatch without repeating consent or confirmation',
  async (billingCycle, fault) => {
    vi.stubEnv('VITE_APP_MODE', 'full');
    vi.stubEnv('VITE_AUDIO_DOWNLOADS_PAUSED', 'true');
    vi.spyOn(Date, 'now').mockReturnValue(Date.parse('2027-01-31T20:00:00+09:00'));
    useAuthStore.getState().login(
      'fixture',
      {
        id: 7,
        userType: 'BUSINESS',
        role: 'USER',
        nickname: 'fixture',
        email: 'fixture@example.invalid',
        companyName: 'fixture',
        phonePersonal: null,
        phoneCompany: null,
        job: null,
        createdAt: '2026-10-15',
        isVerified: true,
        trialConsentRequired: false,
      },
      'fixture-refresh',
    );
    const handoff = vi.fn().mockResolvedValue(undefined);
    vi.stubGlobal(
      'TossPayments',
      vi.fn(() => ({ payment: () => ({ requestBillingAuth: handoff }) })),
    );
    const limits = {
      userType: 'BUSINESS',
      downloadPerDay: 5,
      maxWhitelistChannels: 1,
      maxPlaylists: 3,
    };
    const plan = {
      ...limits,
      id: 6,
      name: 'PREMIUM',
      description: 'fixture',
      priceMonthly: 99900,
      priceYearly: 999000,
      isActive: true,
    };
    const amount = billingCycle === 'MONTHLY' ? plan.priceMonthly : plan.priceYearly;
    const orderId = 'synthetic-7';
    const quoteId = '11111111-1111-4111-8111-111111111111';
    const purpose = 'SUBSCRIBE';
    const customerKey = 'fixture-7';
    const quote = {
      ...limits,
      quoteId,
      planName: plan.name,
      monthlyListPrice: plan.priceMonthly,
      nextAmount: amount,
      rightsScope: '기업·브랜드·광고 콘텐츠',
      rightsVersion: 'candidate-rights-20261219',
      termsVersion: 'candidate-terms-20261219',
      priceVersion: 'candidate-0-0-0',
      confirmations: purchaseConfirmations,
      renewalConsent,
      cancellationMethod,
    };
    const checkout = {
      type: 'TOSS_BILLING_AUTH',
      clientKey: 'test_ck_fixture',
      customerKey,
      method: 'CARD',
      successUrl: location.origin + '/subscriptions/checkout/success',
      failUrl: location.origin + '/subscriptions/checkout/fail',
    };
    const nextBillingAt = billingCycle === 'MONTHLY' ? '2027-02-28' : '2028-01-31';
    const subscription = {
      id: 4,
      userId: 7,
      userNickname: 'fixture',
      subscription: plan,
      status: 'ACTIVE',
      billingCycle,
      startedAt: '2027-01-31',
      expiresAt: billingCycle === 'MONTHLY' ? '2027-02-27' : '2028-01-30',
      pendingSubscriptionId: null,
      pendingBillingCycle: null,
      createdAt: '2027-01-31T20:01:00',
    };
    const prefix = '/payments/billing-agreements/';
    const writes: Array<{ url: string | undefined; body: unknown }> = [];
    const headers: unknown[] = [];
    let synchronized = false;
    client.defaults.adapter = async (config) => {
      const url = config.url;
      const reply = (data: unknown) => ({
        config,
        status: 200,
        statusText: 'OK',
        headers: {},
        data,
      });
      if (config.method === 'post') {
        writes.push({ url, body: JSON.parse(config.data) });
        headers.push(config.headers.get('Idempotency-Key'));
      }
      const mismatch = synchronized ? null : fault;
      const current = {
        ...subscription,
        subscription: {
          ...plan,
          id: mismatch === 'different plan' ? 5 : plan.id,
          userType: mismatch === 'plan type' ? 'INDIVIDUAL' : plan.userType,
        },
        billingCycle: mismatch === 'different cycle' ? 'YEARLY' : billingCycle,
      };
      switch (url) {
        case '/subscriptions':
          return reply({ dataList: [plan] });
        case prefix + 'prepare':
          return reply({
            data: {
              orderId,
              provider: 'TOSS',
              purpose,
              agreementStatus: 'READY',
              subscriptionId: plan.id,
              billingCycle,
              amount,
              currency: 'KRW',
              expiresAt: '2027-01-31T20:10:00',
              expectedNextBillingDate: nextBillingAt,
              purchaseQuote: quote,
              checkout,
            },
          });
        case prefix + 'consent':
          return reply({ data: quoteId });
        case prefix + 'confirm':
          if (fault === 'lost confirmation response') throw new Error('response lost');
          return reply({
            data: {
              orderId,
              orderStatus: 'DONE',
              provider: 'TOSS',
              agreementStatus: 'ACTIVE',
              nextBillingAt,
              subscription,
            },
          });
        case '/payments/orders/' + orderId + '/outcome':
          return reply({
            data: {
              purpose,
              orderStatus: mismatch === 'lost confirmation response' ? 'PROCESSING' : 'DONE',
              userSubscriptionId: 4,
              targetSubscriptionId: current.subscription.id,
              targetBillingCycle: current.billingCycle,
            },
          });
        case '/user-subscriptions/me':
          return reply({ data: { ...current, userId: mismatch === 'member' ? 8 : 7 } });
        case prefix + 'me':
          return reply({
            data: {
              provider: 'TOSS',
              status: 'ACTIVE',
              payMethod: 'CARD',
              maskedMethod: null,
              nextBillingAt,
              lastChargedAt: '2027-01-31T20:01:00',
              cancelledAt: null,
              subscription: {
                ...current,
                id: mismatch === 'subscription id' ? 5 : 4,
                status: mismatch === 'agreement status' ? 'CANCELLED' : 'ACTIVE',
                userId:
                  mismatch === 'missing owner' ? undefined : mismatch === 'agreement owner' ? 8 : 7,
              },
            },
          });
        default:
          throw new Error('Unexpected request: ' + url);
      }
    };
    const page = mount(
      '/subscriptions/checkout?planId=6&userType=BUSINESS&billingCycle=' +
        billingCycle +
        '&purpose=SUBSCRIBE',
    );
    const checks = await screen.findAllByRole('checkbox');
    expect(checks).toHaveLength(6);
    expect(screen.getByText(/표시된 다운로드 한도와 관계없이/)).toBeVisible();
    const button = screen.getByRole('button', { name: /첫 결제하기/ });
    for (const check of checks) {
      expect(button).toBeDisabled();
      fireEvent.click(check);
    }
    fireEvent.click(button);
    await waitFor(() => expect(handoff).toHaveBeenCalledOnce());
    expect(headers[0]).toMatch(/^[0-9a-f-]{36}$/);
    expect(writes).toEqual([
      { url: prefix + 'prepare', body: { subscriptionId: 6, billingCycle, purpose } },
      {
        url: prefix + 'consent',
        body: { orderId, quoteId, confirmations: Array(5).fill(true), renewalAccepted: true },
      },
    ]);
    const redirect = new URL(handoff.mock.calls[0][0].successUrl);
    expect(redirect.href).not.toContain(quoteId);
    page.unmount();
    redirect.searchParams.set('customerKey', customerKey);
    redirect.searchParams.set('authKey', 'synthetic');
    mount(redirect.pathname + redirect.search);
    const retry = await screen.findByRole('button', { name: '상태 다시 확인' });
    expect(screen.queryByText('구독 관리 도착')).toBeNull();
    synchronized = true;
    fireEvent.click(retry);
    await screen.findByText('구독 관리 도착');
    expect(writes.slice(2)).toEqual([
      {
        url: prefix + 'confirm',
        body: { orderId, quoteId, amount, customerKey, authKey: 'synthetic' },
      },
    ]);
    expect(handoff).toHaveBeenCalledOnce();
  },
);
