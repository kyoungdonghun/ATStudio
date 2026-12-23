import { afterEach, beforeEach, expect, it, vi } from 'vitest';
import { loadTossPaymentsSdk } from '@/utils/tossPayments';
import { fixture as restrictedFixture, session } from './restrictedFixture';

const origin = 'https://checkout.example.invalid';
const fixture = () => restrictedFixture(origin);
beforeEach(() => {
  vi.useFakeTimers();
  vi.setSystemTime(new Date('2026-12-20T12:00:00+09:00'));
  vi.stubGlobal('location', { origin });
});
afterEach(() => {
  vi.useRealTimers();
  vi.unstubAllGlobals();
});

it('binds the acknowledged quote to the actual SDK loader with an offline factory', async () => {
  const { prepare, quote, order } = fixture();
  const { consent, afterConsent } = prepare();
  expect(consent).toEqual({
    quoteId: quote.quoteId,
    orderId: order.orderId,
    confirmations: Array(5).fill(true),
    renewalAccepted: true,
  });
  const payment = vi.fn();
  const factory = vi.fn(() => ({ payment }));
  vi.stubGlobal('TossPayments', factory);
  const sdk = await loadTossPaymentsSdk();
  const launch = afterConsent(quote.quoteId, session);
  expect(launch).toMatchObject({
    method: 'CARD',
    successUrl: order.checkout.successUrl,
    failUrl: order.checkout.failUrl,
  });
  launch.payment(sdk);
  expect(factory).toHaveBeenCalledWith('test_ck_fixture');
  expect(payment).toHaveBeenCalledWith({ customerKey: order.checkout.customerKey });
});

const rejected: Record<string, (f: ReturnType<typeof fixture>) => void> = {
  'wrong owner': (f) => f.scope.ownerId++,
  'different plan': (f) => f.scope.planId++,
  'missing quote': (f) => delete f.order.purchaseQuote,
  'wrong amount': (f) => {
    f.order.amount = f.plan.priceMonthly = f.quote.monthlyListPrice = f.quote.nextAmount = 9800;
  },
  'renewal change': (f) => {
    f.quote.priceVersion = 'candidate-0-1-0';
    f.quote.nextAmount++;
  },
  business: (f) => {
    f.plan.userType = f.quote.userType = 'BUSINESS';
  },
  'different tier': (f) => (f.plan.name = f.quote.planName = 'DELUXE'),
  annual: (f) => (f.order.billingCycle = 'YEARLY'),
  'wrong terms': (f) => (f.quote.termsVersion = 'draft'),
  'missing renewal': (f) => f.checked.pop(),
  'missing checkbox': (f) => f.checked.shift(),
  'edited consent': (f) => (f.quote.confirmations[0] = 'different'),
  'local SDK': (f) => (f.scope.clientKey = f.order.checkout.clientKey = 'test_ck_local_inert'),
  LIVE: (f) => (f.scope.clientKey = f.order.checkout.clientKey = 'live_ck_fixture'),
  'other TEST': (f) => (f.order.checkout.clientKey = 'test_ck_other'),
  'wrong customer format': (f) => (f.order.checkout.customerKey = 'fake'),
  'success query': (f) => (f.order.checkout.successUrl += '?purchase=0'),
  'fail fragment': (f) => (f.order.checkout.failUrl += '#'),
  offsite: (f) =>
    (f.order.checkout.successUrl = 'https://other.invalid/subscriptions/checkout/success'),
  'wrong pin': (f) => (f.scope.origin = 'https://other.invalid'),
  'different runtime': () => vi.stubGlobal('location', { origin: 'https://other.invalid' }),
};
it.each(Object.keys(rejected))('blocks %s', (key) => {
  const f = fixture();
  rejected[key](f);
  expect(f.prepare).toThrow();
});
it.each([
  'http://checkout.example.invalid',
  origin + '/',
  origin + ':443',
  'https://user@checkout.example.invalid',
])('rejects noncanonical or insecure %s', (value) => {
  const { scope, order, prepare } = fixture();
  scope.origin = value;
  vi.stubGlobal('location', { origin: value });
  order.checkout.successUrl = value + '/subscriptions/checkout/success';
  order.checkout.failUrl = value + '/subscriptions/checkout/fail';
  expect(prepare).toThrow();
});
it('checks session, acknowledgement, expiry and substitution after consent', () => {
  const { prepare, quote, order } = fixture();
  const { afterConsent } = prepare();
  expect(() => afterConsent('other', session)).toThrow();
  for (const change of [{ userId: 7 }, { generation: 4 }, { verifiedIndividualAdult: false }]) {
    expect(() => afterConsent(quote.quoteId, { ...session, ...change })).toThrow();
  }
  order.checkout.clientKey = 'live_ck_fixture';
  expect(() => afterConsent(quote.quoteId, session)).toThrow();
  order.checkout.clientKey = 'test_ck_fixture';
  vi.advanceTimersByTime(600000);
  expect(() => afterConsent(quote.quoteId, session)).toThrow();
});
