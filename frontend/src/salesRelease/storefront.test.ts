import { afterEach, it, vi, expect } from 'vitest';
import { localOrder } from './storefrontOrder';
import { purchaseConfirmations, renewalConsent, cancellationMethod } from '../utils/purchaseTerms';
import { localOrigin } from '../config/storefront';
const plan = {
  id: 1,
  name: 'STANDARD',
  userType: 'INDIVIDUAL',
  priceMonthly: 9900,
  isActive: true,
  downloadPerDay: 5,
  maxPlaylists: 1,
  maxWhitelistChannels: 1,
};
const quote = {
  quoteId: 'quoted',
  planName: plan.name,
  userType: plan.userType,
  termsVersion: 'candidate-terms-20261219',
  rightsVersion: 'candidate-rights-20261219',
  priceVersion: 'candidate-0-0-0',
  monthlyListPrice: 9900,
  nextAmount: 9900,
  downloadPerDay: 5,
  maxPlaylists: 1,
  maxWhitelistChannels: 1,
  rightsScope: '개인 채널 일반 영상',
  confirmations: purchaseConfirmations,
  renewalConsent,
  cancellationMethod,
};
const order = {
  orderId: 'monthly',
  provider: 'TOSS',
  purpose: 'SUBSCRIBE',
  agreementStatus: 'READY',
  subscriptionId: 1,
  billingCycle: 'MONTHLY',
  amount: 9900,
  currency: 'KRW',
  expiresAt: '2099-01-01T12:30:00',
  expectedNextBillingDate: '2099-02-01',
  purchaseQuote: quote,
  checkout: {
    type: 'TOSS_BILLING_AUTH',
    method: 'CARD',
    successUrl: 'http://localhost:5173/subscriptions/checkout/success',
    failUrl: 'http://localhost:5173/subscriptions/checkout/fail',
    clientKey: 'test_ck_local_inert',
    customerKey: 'fixture',
  },
};

afterEach(() => {
  vi.unstubAllGlobals();
  vi.restoreAllMocks();
});
function check(change = {}, origin = localOrigin) {
  vi.spyOn(Date, 'now').mockReturnValue(Date.parse('2099-01-01T03:00:00Z'));
  vi.stubGlobal('location', { origin });
  return localOrder(
    { ...order, ...change } as unknown as Parameters<typeof localOrder>[0],
    plan as Parameters<typeof localOrder>[1],
    'MONTHLY',
  );
}
it('maps only the two local mock callback URLs', () => {
  const { checkout } = check();
  expect(checkout.successUrl).toBe(localOrigin + '/subscriptions/checkout/success');
  expect(checkout.failUrl).toBe(localOrigin + '/subscriptions/checkout/fail');
  expect(() => check({}, 'https://example.invalid')).toThrow();
});
it.each([
  { purchaseQuote: null },
  { amount: 100 },
  {
    checkout: {
      ...order.checkout,
      successUrl: 'https://example.invalid/subscriptions/checkout/success',
    },
  },
  { checkout: { ...order.checkout, failUrl: order.checkout.failUrl + '?x=1' } },
  { checkout: { ...order.checkout, successUrl: order.checkout.failUrl } },
  { checkout: { ...order.checkout, clientKey: 'invalid' } },
])('refuses invalid local order %#', (change) => {
  expect(() => check(change)).toThrow();
});
it.each(['ats-local-15r-20261220', 'ats-local-16-20261220'])(
  'isolates annual quotes in %s',
  async (id) => {
    vi.resetModules();
    vi.stubEnv('MODE', 'sales-storefront');
    vi.stubGlobal('__LOCAL_STOREFRONT__', true);
    vi.stubGlobal('__SALES_RELEASE_ID__', id);
    vi.stubGlobal('location', { origin: localOrigin });
    vi.spyOn(Date, 'now').mockReturnValue(Date.parse('2099-01-01T03:00:00Z'));
    try {
      const { localOrder: validate } = await import('./storefrontOrder');
      const { isLocalReturn } = await import('../config/storefront');
      const product = { ...plan, priceYearly: 99000 } as Parameters<typeof validate>[1];
      const annual = {
        ...order,
        billingCycle: 'YEARLY',
        amount: 99000,
        expectedNextBillingDate: '2100-01-01',
        purchaseQuote: { ...quote, nextAmount: 99000 },
      } as unknown as Parameters<typeof validate>[0];
      const run = (patch = {}, cycle: 'MONTHLY' | 'YEARLY' = 'YEARLY') =>
        validate({ ...annual, ...patch }, product, cycle);
      const enabled = id === 'ats-local-16-20261220';
      expect(
        isLocalReturn(new URLSearchParams('orderId=fixture&purchase=1&amount=99000'), false),
      ).toBe(enabled);
      if (enabled) expect(run().amount).toBe(99000);
      else expect(() => run()).toThrow();
      expect(() => run({}, 'MONTHLY')).toThrow();
      for (const patch of [
        { amount: 9900 },
        { billingCycle: 'MONTHLY' },
        { expectedNextBillingDate: '2099-02-01' },
        { purchaseQuote: { ...quote, nextAmount: 99000, monthlyListPrice: 8250 } },
        { purchaseQuote: quote },
      ])
        expect(() => run(patch)).toThrow();
    } finally {
      vi.unstubAllEnvs();
      vi.resetModules();
    }
  },
);
