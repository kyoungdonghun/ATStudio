import client from '@/api/client';

export type PricingChoice = 'ACCEPT' | 'DECLINE' | 'WITHDRAW';
export type PricingCycle = 'MONTHLY' | 'YEARLY';
export interface PricingOffer {
  id: number;
  plan: string;
  cycle: PricingCycle;
  previousAmount: number;
  newAmount: number;
  effectiveOn: string;
  decision: PricingChoice | 'NEW_CHECKOUT' | 'PLAN_SELECTION' | null;
  decisionVersion?: number;
  canAccept: boolean;
}

export async function fetchPricingOffers(signal: AbortSignal) {
  const response = await client.get<{ dataList: PricingOffer[] }>(
    '/user-subscriptions/me/price-changes',
    { signal },
  );
  return response.data.dataList;
}

export async function decidePrice(
  id: number,
  choice: PricingChoice,
  signal?: AbortSignal,
  decisionVersion?: number,
) {
  const response = await client.post<{ data: PricingOffer }>(
    `/user-subscriptions/me/price-changes/${id}/decision`,
    decisionVersion === undefined ? { choice } : { choice, decisionVersion },
    signal ? { signal, skipAuthReplay: true } : undefined,
  );
  return response.data.data;
}

export async function announcePrice(
  planId: number,
  cycle: PricingCycle,
  amount: number,
  effectiveOn: string,
) {
  const response = await client.post<{ data: PricingOffer }>(
    `/admin/subscriptions/${planId}/price-changes`,
    { cycle, amount, effectiveOn },
  );
  return response.data.data;
}
