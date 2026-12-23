import type { User } from '@/types';
import type { SubscriptionPlan } from '@/api/subscriptions';
import type { MySubscription } from '@/api/userSubscriptions';
import type { AdminSubscriptionPayment } from '@/api/admin';
import { isCalendarDate, nextBillingDate } from '@/utils/purchaseReturn';
declare const __LOCAL_STOREFRONT__: boolean;
export const storefront =
  import.meta.env.MODE === 'sales-storefront' &&
  typeof __LOCAL_STOREFRONT__ !== 'undefined' &&
  __LOCAL_STOREFRONT__;
export const localOrigin = 'http://127.0.0.1:18084';
declare const __SALES_RELEASE_ID__: string;
export const pricingStorefront =
  storefront &&
  typeof __SALES_RELEASE_ID__ !== 'undefined' &&
  __SALES_RELEASE_ID__ === 'ats-local-18-20261220';
export const annualStorefront =
  storefront &&
  typeof __SALES_RELEASE_ID__ !== 'undefined' &&
  (pricingStorefront || __SALES_RELEASE_ID__ === 'ats-local-16-20261220');
export const release = pricingStorefront
  ? 'ats-local-18-20261220'
  : annualStorefront
    ? 'ats-local-16-20261220'
    : 'ats-local-15r-20261220';
export function localPrice(cycle: unknown) {
  if (cycle === 'MONTHLY') return 9900;
  if (annualStorefront && cycle === 'YEARLY') return 99000;
  return undefined;
}

export function canReviewAnnual(payment: AdminSubscriptionPayment) {
  return (
    annualStorefront &&
    payment.billingCycle === 'YEARLY' &&
    payment.paymentStatus === 'DONE' &&
    payment.provider === 'TOSS' &&
    Number.isSafeInteger(payment.id) &&
    payment.id > 0 &&
    !!payment.orderId &&
    payment.amount === localPrice('YEARLY')
  );
}

// Match the isolated server's verified buyer. Profile edits may change the nickname.
export function isLocalBuyer(user: User | null | undefined) {
  return (
    !!user &&
    Number.isSafeInteger(user.id) &&
    user.id > 2 &&
    user.email === 'buyer@example.invalid' &&
    user.role === 'USER' &&
    user.userType === 'INDIVIDUAL' &&
    user.isVerified === true &&
    !user.trialConsentRequired
  );
}

export function localBuyerBlocked(state: {
  user: User | null;
  role: string;
  accessToken: string | null;
}) {
  return storefront && (!state.accessToken || state.role !== 'USER' || !isLocalBuyer(state.user));
}

function isLocalStandard(plan?: SubscriptionPlan): plan is SubscriptionPlan {
  return (
    plan?.id === 1 &&
    plan.name === 'STANDARD' &&
    plan.userType === 'INDIVIDUAL' &&
    plan.isActive === true &&
    (!annualStorefront || plan.downloadPerDay === 5)
  );
}

// New orders still require the original catalog in the isolated checkout.
export function isLocalPlan(plan?: SubscriptionPlan) {
  return (
    isLocalStandard(plan) &&
    plan.priceMonthly === localPrice('MONTHLY') &&
    (!annualStorefront ||
      (plan.priceYearly === localPrice('YEARLY') &&
        plan.monthlyPriceVersion == null &&
        plan.yearlyPriceVersion == null))
  );
}

function validCatalogPrice(price: number) {
  return Number.isSafeInteger(price) && price > 0 && price <= 99_999_999;
}

function validVersion(version?: number) {
  return version == null || (Number.isSafeInteger(version) && version > 0);
}

// The server verifies the paid period. Prices in /me describe the current catalog only.
function isExistingPlan(plan?: SubscriptionPlan) {
  if (!annualStorefront) return isLocalPlan(plan);
  return (
    isLocalStandard(plan) &&
    validCatalogPrice(plan.priceMonthly) &&
    validCatalogPrice(plan.priceYearly) &&
    validVersion(plan.monthlyPriceVersion) &&
    validVersion(plan.yearlyPriceVersion)
  );
}

export function isLocalSubscription(sub: MySubscription | null | undefined, owner?: number) {
  const today = new Date(Date.now() + 9 * 3600000).toISOString().slice(0, 10);
  return (
    !!sub &&
    !!owner &&
    sub.userId === owner &&
    Number.isSafeInteger(sub.id) &&
    sub.id > 0 &&
    (sub.status === 'ACTIVE' || (annualStorefront && sub.status === 'CANCELLED')) &&
    localPrice(sub.billingCycle) !== undefined &&
    !sub.pilotGrantProtected &&
    sub.pendingSubscriptionId == null &&
    sub.pendingBillingCycle == null &&
    isCalendarDate(sub.startedAt) &&
    isCalendarDate(sub.expiresAt) &&
    sub.startedAt <= today &&
    sub.expiresAt >= today &&
    sub.startedAt < sub.expiresAt &&
    (!annualStorefront ||
      nextBillingDate(sub.billingCycle, new Date(sub.startedAt)) === sub.expiresAt) &&
    isExistingPlan(sub.subscription)
  );
}

export function isLocalReturn(query: URLSearchParams, authenticated: boolean) {
  const allowed = ['orderId', 'amount', 'purchase'];
  if (authenticated) allowed.push('authKey', 'customerKey');
  return (
    [...query.keys()].length === allowed.length &&
    allowed.every((key) => query.getAll(key).length === 1) &&
    /^[A-Za-z0-9_-]{1,128}$/.test(query.get('orderId') ?? '') &&
    (query.get('amount') === '9900' || (annualStorefront && query.get('amount') === '99000')) &&
    query.get('purchase') === '1' &&
    (!authenticated ||
      (query.get('authKey') === 'mock-journey-14' && !!query.get('customerKey')?.trim()))
  );
}
