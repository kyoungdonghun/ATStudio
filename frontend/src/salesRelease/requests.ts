import { matchesProxy, readPhase } from './hold';
import type { BillingAgreementPrepareResponse as Order } from '../api/payments';
import type { SubscriptionPlan } from '../api/subscriptions';
import { nextBillingDate, quoteIsCurrent } from '../utils/purchaseReturn';
import {
  purchaseConfirmations,
  renewalConsent,
  cancellationMethod,
  planScope,
  previewRightsVersion,
} from '../utils/purchaseTerms';

// The release API snapshots current, renewal and monthly list versions, in that order.
function matchesPrices(order: Order, plan: SubscriptionPlan) {
  const quote = order.purchaseQuote;
  if (!quote || typeof quote.priceVersion !== 'string') return false;
  const versions = /^candidate-(0|[1-9]\d*)-(0|[1-9]\d*)-(0|[1-9]\d*)$/.exec(quote.priceVersion);
  if (!versions) return false;
  const [, current, next, monthly] = versions.map(Number);
  const planVersion =
    order.billingCycle === 'YEARLY' ? plan.yearlyPriceVersion : plan.monthlyPriceVersion;
  return (
    [current, next, monthly].every(Number.isSafeInteger) &&
    monthly === (plan.monthlyPriceVersion ?? 0) &&
    current === (planVersion ?? 0) &&
    (current === next ? quote.nextAmount === order.amount : next > 0)
  );
}

export function verifyQuote(order: Order, plan: SubscriptionPlan, cycle: Order['billingCycle']) {
  const q = order.purchaseQuote;
  if (
    !q ||
    typeof q.quoteId !== 'string' ||
    !q.quoteId.trim() ||
    typeof order.orderId !== 'string' ||
    !order.orderId.trim() ||
    order.subscriptionId !== plan.id ||
    plan.isActive !== true ||
    !['MONTHLY', 'YEARLY'].includes(cycle) ||
    order.billingCycle !== cycle ||
    order.agreementStatus !== 'READY' ||
    order.provider !== 'TOSS' ||
    order.purpose !== 'SUBSCRIBE' ||
    !Number.isSafeInteger(order.amount) ||
    order.amount <= 0 ||
    order.amount !== (cycle === 'MONTHLY' ? plan.priceMonthly : plan.priceYearly) ||
    order.currency !== 'KRW' ||
    !quoteIsCurrent(order) ||
    order.expectedNextBillingDate !== nextBillingDate(cycle) ||
    q.termsVersion !== 'candidate-terms-20261219' ||
    q.rightsVersion !== previewRightsVersion ||
    !matchesPrices(order, plan) ||
    q.planName !== plan.name ||
    q.userType !== plan.userType ||
    q.monthlyListPrice !== plan.priceMonthly ||
    !Number.isSafeInteger(q.monthlyListPrice) ||
    q.monthlyListPrice <= 0 ||
    !Number.isSafeInteger(q.nextAmount) ||
    q.nextAmount <= 0 ||
    q.downloadPerDay !== plan.downloadPerDay ||
    q.maxPlaylists !== plan.maxPlaylists ||
    q.maxWhitelistChannels !== plan.maxWhitelistChannels ||
    !q.rightsScope ||
    q.rightsScope !== planScope(plan) ||
    q.renewalConsent !== renewalConsent ||
    q.cancellationMethod !== cancellationMethod ||
    !Array.isArray(q.confirmations) ||
    q.confirmations.length !== 5 ||
    !purchaseConfirmations.every((s, i) => s === q.confirmations[i])
  )
    throw Error();
  return q;
}

export function localClient(id: string, close: () => void, integrated = false) {
  const phase = integrated ? 'INTEGRATED' : 'RESTRICTED';
  let token = '';
  let stopped = false;
  function stop(): never {
    token = '';
    if (!stopped) {
      stopped = true;
      close();
    }
    throw Error();
  }
  async function request<T>(path: string, body?: unknown, key?: string): Promise<T> {
    if (stopped) stop();
    if ((await readPhase(id, integrated)) !== phase || stopped) stop();
    const result = await fetch('/api/' + path, {
      method: body ? 'POST' : 'GET',
      mode: 'same-origin',
      cache: 'no-store',
      credentials: 'omit',
      redirect: 'error',
      referrerPolicy: 'no-referrer',
      signal: AbortSignal.timeout(15000),
      headers: {
        ...(body && integrated ? { 'X-ATStudio-App-Mode': phase + ' ' + id } : {}),
        ...(token ? { Authorization: 'Bearer ' + token } : {}),
        ...(body ? { 'Content-Type': 'application/json' } : {}),
        ...(key ? { 'Idempotency-Key': key } : {}),
      },
      body: body ? JSON.stringify(body) : undefined,
    });
    if (stopped || !matchesProxy(result, id, phase) || [401, 403].includes(result.status)) stop();
    if (!result.ok) throw Error();
    if (result.status === 204 && path === 'auth/logout') return undefined as T;
    if (
      result.status !== (key ? 201 : 200) ||
      result.headers.get('content-type')?.split(';')[0].trim().toLowerCase() !== 'application/json'
    )
      stop();
    return result.json();
  }
  return {
    request,
    stop,
    authenticate(value: string) {
      if (typeof value !== 'string' || !value.trim() || stopped || token) stop();
      token = value;
    },
  };
}
export type Client = ReturnType<typeof localClient>;
