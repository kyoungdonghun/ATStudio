import type { BillingAgreementPrepareResponse } from '@/api/payments';
import type { SubscriptionPlan } from '@/api/subscriptions';
import {
  cancellationMethod,
  purchaseConfirmations,
  renewalConsent,
  previewRightsVersion,
} from '@/utils/purchaseTerms';
import { restrictedTestConfirmation } from './restrictedTestConfirmation';

export const session = { userId: 42, generation: 3, verifiedIndividualAdult: true };
export function fixture(origin: string) {
  const scope = { origin, ownerId: 42, planId: 1, clientKey: 'test_ck_fixture' };
  const plan: SubscriptionPlan = {
    id: 1,
    name: 'STANDARD',
    description: '',
    userType: 'INDIVIDUAL',
    priceMonthly: 9900,
    priceYearly: 99000,
    isActive: true,
    downloadPerDay: 5,
    maxPlaylists: 1,
    maxWhitelistChannels: 1,
  };
  const quote = {
    quoteId: '12345678-1234-4123-8123-123456789abc',
    planName: plan.name,
    userType: plan.userType,
    downloadPerDay: 5,
    maxPlaylists: 1,
    maxWhitelistChannels: 1,
    termsVersion: 'candidate-terms-20261219',
    priceVersion: 'candidate-0-0-0',
    rightsVersion: previewRightsVersion,
    monthlyListPrice: 9900,
    nextAmount: 9900,
    rightsScope: '개인 채널 일반 영상',
    cancellationMethod,
    confirmations: [...purchaseConfirmations],
    renewalConsent,
  };
  const order: BillingAgreementPrepareResponse = {
    orderId: 'ATS-BILL-20261220-ABCD1234',
    provider: 'TOSS',
    purpose: 'SUBSCRIBE',
    agreementStatus: 'READY',
    subscriptionId: 1,
    billingCycle: 'MONTHLY',
    amount: 9900,
    currency: 'KRW',
    expiresAt: '2026-12-20T12:10:00',
    expectedNextBillingDate: '2027-01-20',
    purchaseQuote: quote,
    checkout: {
      type: 'TOSS_BILLING_AUTH',
      method: 'CARD',
      clientKey: scope.clientKey,
      customerKey: 'ats_billing_' + 'a'.repeat(32),
      successUrl: origin + '/subscriptions/checkout/success',
      failUrl: origin + '/subscriptions/checkout/fail',
    },
  };
  const checked = [...purchaseConfirmations, renewalConsent];
  const prepare = () => restrictedTestConfirmation(scope, session, order, plan, checked);
  return { scope, order, quote, checked, prepare, plan };
}
