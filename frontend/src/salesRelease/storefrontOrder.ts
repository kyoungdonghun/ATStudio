import { localPrice, localOrigin, isLocalPlan } from '../config/storefront';
import type { BillingAgreementPrepareResponse } from '../api/payments';
import type { SubscriptionPlan } from '../api/subscriptions';
import { verifyQuote } from './requests';
export function localOrder(
  order: BillingAgreementPrepareResponse,
  plan: SubscriptionPlan,
  cycle: BillingAgreementPrepareResponse['billingCycle'],
) {
  const q = verifyQuote(order, plan, cycle);
  const amount = localPrice(cycle);
  const { checkout } = order;
  if (
    location.origin !== localOrigin ||
    !isLocalPlan(plan) ||
    !/^[A-Za-z0-9_-]{1,128}$/.test(order.orderId) ||
    !amount ||
    order.amount !== amount ||
    q.nextAmount !== amount ||
    checkout.clientKey !== 'test_ck_local_inert' ||
    checkout.type !== 'TOSS_BILLING_AUTH' ||
    checkout.method !== 'CARD' ||
    typeof checkout.customerKey !== 'string' ||
    !checkout.customerKey.trim() ||
    checkout.successUrl !== 'http://localhost:5173/subscriptions/checkout/success' ||
    checkout.failUrl !== 'http://localhost:5173/subscriptions/checkout/fail'
  )
    throw Error('로컬 모의 결제 조건이 일치하지 않습니다.');
  return {
    ...order,
    checkout: {
      ...checkout,
      successUrl: localOrigin + '/subscriptions/checkout/success',
      failUrl: localOrigin + '/subscriptions/checkout/fail',
    },
  };
}
