import { useEffect, useState } from 'react';
import {
  decidePrice,
  fetchPricingOffers,
  type PricingChoice,
  type PricingOffer,
} from '@/api/pricingConsent';
import Button from '@/components/ui/Button';

export default function PricingConsentPanel() {
  const [offers, setOffers] = useState<PricingOffer[]>([]);
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  useEffect(() => {
    const request = new AbortController();
    fetchPricingOffers(request.signal)
      .then(setOffers)
      .catch(() => {
        if (!request.signal.aborted)
          setError('요금 변경 정보를 불러오지 못했습니다. 새로고침해 주세요.');
      });
    return () => request.abort();
  }, []);

  async function decide(id: number, choice: PricingChoice) {
    setBusy(true);
    setError('');
    try {
      const updated = await decidePrice(id, choice);
      setOffers((current) => current.map((offer) => (offer.id === id ? updated : offer)));
    } catch {
      setError('선택을 확인하지 못했습니다. 새로고침 후 현재 상태를 확인해 주세요.');
    } finally {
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
          <section key={offer.id} aria-label="구독 요금 변경">
            <h2>{offer.plan} 요금 변경</h2>
            <p>
              {offer.effectiveOn}부터 {offer.cycle === 'MONTHLY' ? '매월' : '매년'}{' '}
              {offer.previousAmount.toLocaleString()}원 → {offer.newAmount.toLocaleString()}원 ·
              등록된 토스 자동결제 수단
            </p>
            <p>
              시행 전날까지 동의할 수 있습니다. 미동의·철회 시 변경 요금으로 갱신되지 않습니다.
              해지하면 현재 이용 종료일까지 사용할 수 있으며, 환불은 별도 신청입니다.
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
