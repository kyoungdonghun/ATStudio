import type { BillingAgreementPrepareResponse } from '@/api/payments';
import { safeSessionStorage } from '@/utils/safeStorage';

const RETURN_KEY = 'ats.purchase-return.v1';

export type PurchaseTarget = Pick<
  BillingAgreementPrepareResponse,
  'subscriptionId' | 'billingCycle'
>;

export function isCalendarDate(value: unknown): value is string {
  if (typeof value !== 'string' || !/^\d{4}-\d{2}-\d{2}$/.test(value)) return false;
  const parsed = new Date(`${value}T00:00:00Z`);
  return Number.isFinite(parsed.getTime()) && parsed.toISOString().slice(0, 10) === value;
}

// The backend returns LocalDateTime values in Seoul time without an offset.
export function isSeoulTimestamp(value: unknown): value is string {
  return (
    typeof value === 'string' &&
    isCalendarDate(value.slice(0, 10)) &&
    /^.{10}T(?:[01]\d|2[0-3]):[0-5]\d(?::[0-5]\d(?:\.\d{1,9})?)?$/.test(value)
  );
}

export function nextBillingDate(
  cycle: PurchaseTarget['billingCycle'],
  now = new Date(Date.now() + 9 * 3600_000),
) {
  const month = now.getUTCMonth() + (cycle === 'YEARLY' ? 12 : 1);
  const last = new Date(Date.UTC(now.getUTCFullYear(), month + 1, 0)).getUTCDate();
  return new Date(Date.UTC(now.getUTCFullYear(), month, Math.min(last, now.getUTCDate())))
    .toISOString()
    .slice(0, 10);
}

function isUnexpired(value: unknown): boolean {
  return isSeoulTimestamp(value) && Date.parse(value + '+09:00') > Date.now();
}

export function quoteIsCurrent(order: BillingAgreementPrepareResponse): boolean {
  const next = order.expectedNextBillingDate;
  return (
    isUnexpired(order.expiresAt) &&
    isCalendarDate(next) &&
    Date.parse(next + 'T00:00:00+09:00') > Date.now()
  );
}

// Keep only the most recent quoted launch in this tab. No provider credentials
// in storage, and no quote or member identifiers in redirect URLs.
export function rememberPurchase(order: BillingAgreementPrepareResponse, owner?: number): boolean {
  if (!order.purchaseQuote || !owner) return false;
  const { orderId, amount, expiresAt, purchaseQuote, subscriptionId, billingCycle } = order;
  return safeSessionStorage.setItem(
    RETURN_KEY,
    JSON.stringify({
      owner,
      orderId,
      amount,
      expiresAt,
      quoteId: purchaseQuote.quoteId,
      subscriptionId,
      billingCycle,
    }),
  );
}

function pendingPurchase() {
  const raw = safeSessionStorage.getItem(RETURN_KEY);
  if (!raw) return null;
  try {
    const saved = JSON.parse(raw);
    return saved as Record<string, unknown> | null;
  } catch {
    return null;
  }
}

export function hasPendingPurchase(orderId: string): boolean {
  return pendingPurchase()?.orderId === orderId;
}

export function consumePurchase(
  orderId: string,
  amount: number,
  owner?: number,
): { quoteId: string; target: PurchaseTarget } | null {
  const saved = pendingPurchase();
  if (!owner || saved?.owner !== owner || saved.orderId !== orderId || saved.amount !== amount)
    return null;
  if (!safeSessionStorage.removeItem(RETURN_KEY)) return null;
  const { quoteId, subscriptionId, billingCycle } = saved;
  if (
    !isUnexpired(saved.expiresAt) ||
    typeof quoteId !== 'string' ||
    !quoteId.trim() ||
    typeof subscriptionId !== 'number' ||
    !Number.isSafeInteger(subscriptionId) ||
    subscriptionId <= 0 ||
    (billingCycle !== 'MONTHLY' && billingCycle !== 'YEARLY')
  )
    return null;
  return { quoteId, target: { subscriptionId, billingCycle } };
}
