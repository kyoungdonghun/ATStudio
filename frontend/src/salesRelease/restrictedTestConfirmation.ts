import type { BillingAgreementPrepareResponse, recordPurchaseConsent } from '@/api/payments';
import type { SubscriptionPlan } from '@/api/subscriptions';
import type { loadTossPaymentsSdk } from '@/utils/tossPayments';
import { verifyQuote } from './requests';
import { pcOrigin, pcTest } from './pcTest';

// Supplied independently by the approved release and the authenticated session.
export interface RestrictedTestScope {
  origin: string;
  clientKey: string;
  ownerId: number;
  planId: number;
}

type Session = {
  userId: number;
  generation: number;
  verifiedIndividualAdult: boolean;
};

type TossFactory = Awaited<ReturnType<typeof loadTossPaymentsSdk>>;

export function checkRestrictedTestOrder(
  scope: Readonly<RestrictedTestScope>,
  session: Session,
  order: BillingAgreementPrepareResponse,
  plan: SubscriptionPlan,
) {
  const { origin, ownerId, clientKey, planId } = scope;
  const url = new URL(origin);
  const quote = verifyQuote(order, plan, 'MONTHLY');
  const { orderId, checkout } = order;
  const { customerKey, successUrl, failUrl } = checkout;
  const generation = session.generation;
  const owns = (current: Session) =>
    current.userId === ownerId &&
    current.generation === generation &&
    current.verifiedIndividualAdult === true;
  if (
    (pcTest ? origin !== pcOrigin : url.protocol !== 'https:') ||
    url.origin !== origin ||
    window.location.origin !== origin ||
    !Number.isSafeInteger(ownerId) ||
    ownerId <= 0 ||
    !Number.isSafeInteger(generation) ||
    !owns(session) ||
    !Number.isSafeInteger(planId) ||
    planId <= 0 ||
    plan.id !== planId ||
    plan.name !== 'STANDARD' ||
    plan.userType !== 'INDIVIDUAL' ||
    ![plan.downloadPerDay, plan.maxPlaylists, plan.maxWhitelistChannels].every(
      (limit) => Number.isSafeInteger(limit) && limit >= 0,
    ) ||
    order.amount !== 9900 ||
    quote.nextAmount !== 9900 ||
    !/^ATS-BILL-\d{8}-[A-F0-9]{8}$/.test(orderId) ||
    !/^[a-f0-9]{8}-[a-f0-9]{4}-4[a-f0-9]{3}-[89ab][a-f0-9]{3}-[a-f0-9]{12}$/.test(quote.quoteId) ||
    checkout.type !== 'TOSS_BILLING_AUTH' ||
    checkout.method !== 'CARD' ||
    typeof clientKey !== 'string' ||
    !/^test_ck_[A-Za-z0-9_-]+$/.test(clientKey) ||
    clientKey === 'test_ck_local_inert' ||
    checkout.clientKey !== clientKey ||
    typeof customerKey !== 'string' ||
    !/^ats_billing_[A-Za-z0-9_-]{32}$/.test(customerKey) ||
    successUrl !== origin + '/subscriptions/checkout/success' ||
    failUrl !== origin + '/subscriptions/checkout/fail'
  )
    throw Error('제한 TEST 결제 조건이 일치하지 않습니다.');
  return { quote, owns, customerKey };
}

export function restrictedTestConfirmation(
  scope: Readonly<RestrictedTestScope>,
  session: Session,
  order: BillingAgreementPrepareResponse,
  plan: SubscriptionPlan,
  checked: readonly string[],
) {
  const { quote, owns, customerKey } = checkRestrictedTestOrder(scope, session, order, plan);
  const { origin, clientKey } = scope;
  const {
    orderId,
    checkout: { successUrl, failUrl },
  } = order;
  if (
    !Array.isArray(checked) ||
    checked.length !== quote.confirmations.length + 1 ||
    ![...quote.confirmations, quote.renewalConsent].every((text) => checked.includes(text))
  )
    throw Error('제한 TEST 결제 조건이 일치하지 않습니다.');

  const quoteId = quote.quoteId;
  const consent: Parameters<typeof recordPurchaseConsent>[0] = {
    orderId,
    quoteId,
    confirmations: quote.confirmations.map(() => true),
    renewalAccepted: true,
  };
  const snapshot = JSON.stringify([order, plan, checked]);
  // Recheck before loading the SDK and again after the asynchronous load.
  const afterConsent = (acknowledgedQuote: string, current: Session) => {
    if (
      acknowledgedQuote !== quoteId ||
      !owns(current) ||
      window.location.origin !== origin ||
      snapshot !== JSON.stringify([order, plan, checked]) ||
      verifyQuote(order, plan, 'MONTHLY').quoteId !== quoteId
    )
      throw Error('제한 TEST 결제 동의를 다시 확인해 주세요.');
    return {
      payment: (toss: TossFactory) => toss(clientKey).payment({ customerKey }),
      successUrl,
      failUrl,
      method: 'CARD' as const,
    };
  };
  return { consent, afterConsent };
}
