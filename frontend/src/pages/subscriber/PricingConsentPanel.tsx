import { useEffect, useState, useRef } from 'react';
import {
  decidePrice,
  fetchPricingOffers,
  type PricingChoice,
  type PricingOffer,
} from '@/api/pricingConsent';
import Button from '@/components/ui/Button';
import { isSalesCandidate } from '@/config/appMode';
import { SalesPricingNotice } from './SalesMemberNotice';

import type { MySubscription } from '@/api/userSubscriptions';
import { pricingStorefront, isLocalSubscription, localBuyerBlocked } from '@/config/storefront';
import { getAuthSessionGeneration, isAuthSessionCurrent, useAuthStore } from '@/store/authStore';
import { useAccountStorageCurrent } from '@/hooks/useAccountStorageCurrent';
import { isCalendarDate } from '@/utils/purchaseReturn';

// Only the isolated storefront can pass null to check post-expiry withdrawals.
type Membership = MySubscription | null;

export default function PricingConsentPanel({ member }: { member?: Membership }) {
  if (pricingStorefront && member !== undefined) return <MemberOffers member={member} />;
  if (isSalesCandidate()) {
    return <SalesPricingNotice />;
  }
  return <PricingOffers />;
}

function authorized(member: Membership, generation: number) {
  const state = useAuthStore.getState();
  return (
    isAuthSessionCurrent(generation) &&
    !localBuyerBlocked(state) &&
    (member === null || (member.status === 'ACTIVE' && isLocalSubscription(member, state.user?.id)))
  );
}

function MemberOffers({ member }: { member: Membership }) {
  const [session] = useState(getAuthSessionGeneration);
  const current = useAccountStorageCurrent();
  const active = useAuthStore(
    (state) =>
      (member === null || state.user?.id === member.userId) &&
      !localBuyerBlocked(state) &&
      isAuthSessionCurrent(session),
  );
  if (!active || !current || !authorized(member, session)) return null;
  return <PricingOffers key={member?.id ?? 'retry'} member={member} session={session} />;
}

function valid(offer: PricingOffer, member: Membership) {
  if (!offer || !isCalendarDate(offer.effectiveOn)) return false;
  const today = new Date(Date.now() + 9 * 3600000).toISOString().slice(0, 10);
  const days = (Date.parse(offer.effectiveOn) - Date.parse(today)) / 86400000;
  return (
    Number.isSafeInteger(offer.id) &&
    offer.id > 0 &&
    offer.plan === (member?.subscription.name ?? 'STANDARD') &&
    (member
      ? offer.cycle === member.billingCycle
      : !offer.canAccept && ['MONTHLY', 'YEARLY'].includes(offer.cycle)) &&
    days <= 30 &&
    offer.canAccept === days > 0 &&
    Number.isSafeInteger(offer.decisionVersion) &&
    (offer.decision === null ? offer.decisionVersion === 0 : (offer.decisionVersion ?? 0) > 0) &&
    Number.isSafeInteger(offer.previousAmount) &&
    offer.previousAmount > 0 &&
    Number.isSafeInteger(offer.newAmount) &&
    offer.newAmount > offer.previousAmount &&
    offer.newAmount <= 99999999 &&
    [null, 'ACCEPT', 'WITHDRAW', 'DECLINE', 'NEW_CHECKOUT', 'PLAN_SELECTION'].includes(
      offer.decision,
    )
  );
}

function validate(offers: PricingOffer[], member?: Membership) {
  if (
    member !== undefined &&
    (!Array.isArray(offers) ||
      !offers.every((o) => valid(o, member)) ||
      new Set(offers.map((o) => o.id)).size !== offers.length ||
      new Set(offers.map((o) => o.effectiveOn)).size !== offers.length ||
      offers.filter((o) => !o.canAccept).length > 1)
  )
    throw Error('Invalid pricing');
  return offers;
}

function PricingOffers({ member, session = 0 }: { member?: Membership; session?: number }) {
  const lifecycle = useRef<AbortController | null>(null);
  const sending = useRef(false);
  const [offers, setOffers] = useState<PricingOffer[]>([]);
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  useEffect(() => {
    const request = new AbortController();
    lifecycle.current = request;
    fetchPricingOffers(request.signal)
      .then((result) => {
        if (!request.signal.aborted && (member === undefined || authorized(member, session)))
          setOffers(validate(result, member));
      })
      .catch(() => {
        if (!request.signal.aborted)
          setError('요금 변경 정보를 불러오지 못했습니다. 새로고침해 주세요.');
      });
    return () => request.abort();
  }, [member, session]);

  async function decide(id: number, choice: PricingChoice) {
    const request = lifecycle.current;
    if (
      !request ||
      request.signal.aborted ||
      sending.current ||
      (member !== undefined && !authorized(member, session)) ||
      (member === null && choice !== 'WITHDRAW')
    )
      return;
    sending.current = true;
    setBusy(true);
    setError('');
    try {
      if (member !== undefined) {
        const previous = offers.find((o) => o.id === id);
        if (!previous || previous.decisionVersion === undefined || !valid(previous, member))
          throw Error('Expired offer');
        const sameTerms = (o: PricingOffer) =>
          valid(o, member) &&
          o.id === id &&
          o.previousAmount === previous.previousAmount &&
          o.newAmount === previous.newAmount &&
          o.effectiveOn === previous.effectiveOn &&
          o.cycle === previous.cycle &&
          o.canAccept === previous.canAccept;
        const latest = validate(await fetchPricingOffers(request.signal), member);
        if (request.signal.aborted || !authorized(member, session)) return;
        if (
          !latest.some(
            (o) =>
              sameTerms(o) &&
              o.decision === previous.decision &&
              o.decisionVersion === previous.decisionVersion,
          )
        )
          throw Error('Changed offer');
        const result = await decidePrice(id, choice, request.signal, previous.decisionVersion);
        if (request.signal.aborted || !authorized(member, session)) return;
        if (
          !sameTerms(result) ||
          result.decision !== choice ||
          (result.decisionVersion ?? 0) <= previous.decisionVersion
        )
          throw Error('Mismatch');
        const refreshed = validate(await fetchPricingOffers(request.signal), member);
        if (request.signal.aborted || !authorized(member, session)) return;
        if (
          !refreshed.some(
            (o) =>
              sameTerms(o) && o.decision === choice && o.decisionVersion === result.decisionVersion,
          )
        )
          throw Error('Missing choice');
        setOffers(refreshed);
        return;
      }
      const updated = await decidePrice(id, choice);
      setOffers((current) => current.map((offer) => (offer.id === id ? updated : offer)));
    } catch {
      if (request.signal.aborted) return;
      if (member !== undefined) setOffers([]);
      setError('선택을 확인하지 못했습니다. 새로고침 후 현재 상태를 확인해 주세요.');
    } finally {
      sending.current = false;
      setBusy(false);
    }
  }
  return (
    <>
      {error && <p role="alert">{error}</p>}
      {offers.map((offer) => {
        const accepted =
          offer.decision === 'ACCEPT' ||
          offer.decision === 'NEW_CHECKOUT' ||
          offer.decision === 'PLAN_SELECTION';
        const status = accepted
          ? '동의함'
          : offer.decision === 'WITHDRAW'
            ? '철회함'
            : offer.decision === 'DECLINE'
              ? '거절함'
              : '미동의';
        return (
          <section key={offer.id} aria-label="구독 요금 변경" data-effective-on={offer.effectiveOn}>
            <h2>{offer.plan} 요금 변경</h2>
            <p>
              {offer.effectiveOn}부터 {offer.cycle === 'MONTHLY' ? '매월' : '매년'}{' '}
              {offer.previousAmount.toLocaleString()}원 → {offer.newAmount.toLocaleString()}원 ·
              {member !== undefined ? '모의 결제 · 실제 청구 없음' : '등록된 토스 자동결제 수단'}
            </p>
            <p>
              {member !== undefined && !offer.canAccept
                ? '이 요금의 신규 동의 기간이 끝났습니다. '
                : '시행 전날까지 동의할 수 있습니다. '}
              미동의·철회 시 변경 요금으로 갱신되지 않습니다.
              {member === null
                ? '재시도 기간에는 기존 동의만 철회할 수 있습니다. 이용 기간은 연장되지 않습니다.'
                : member
                  ? '이미 결제한 기간은 만료일까지 유지됩니다. 이 시험 환경에서는 자동 갱신되지 않습니다.'
                  : '해지하면 현재 이용 종료일까지 사용할 수 있으며, 환불은 별도 신청입니다.'}
            </p>
            <p aria-live="polite">나의 선택 · {status}</p>
            {offer.canAccept && !accepted && (
              <Button disabled={busy} onClick={() => void decide(offer.id, 'ACCEPT')}>
                변경 요금에 동의
              </Button>
            )}
            {offer.canAccept && !accepted && offer.decision !== 'DECLINE' && (
              <Button disabled={busy} onClick={() => void decide(offer.id, 'DECLINE')}>
                동의하지 않음
              </Button>
            )}
            {accepted && (
              <Button disabled={busy} onClick={() => void decide(offer.id, 'WITHDRAW')}>
                동의 철회
              </Button>
            )}
          </section>
        );
      })}
    </>
  );
}
