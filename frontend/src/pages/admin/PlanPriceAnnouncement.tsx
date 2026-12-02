import { useState, type FormEvent } from 'react';
import { announcePrice, type PricingCycle } from '@/api/pricingConsent';
import type { SubscriptionPlan } from '@/api/subscriptions';
import Button from '@/components/ui/Button';

export default function PlanPriceAnnouncement({ plans }: { plans: SubscriptionPlan[] }) {
  const [planId, setPlanId] = useState('');
  const [cycle, setCycle] = useState<PricingCycle>('MONTHLY');
  const [amount, setAmount] = useState('');
  const [date, setDate] = useState('');
  const [message, setMessage] = useState('');
  const [busy, setBusy] = useState(false);
  const plan = plans.find((p) => p.id === Number(planId));
  const previous = plan && (cycle === 'MONTHLY' ? plan.priceMonthly : plan.priceYearly);

  async function submit(event: FormEvent) {
    event.preventDefault();
    if (!plan || previous === undefined || busy) return;
    if (
      !window.confirm(
        `${plan.name} · ${date}부터 ${previous.toLocaleString()}원 → ${Number(amount).toLocaleString()}원. 해당 회원에게 동의 요청을 보낼까요?`,
      )
    )
      return;
    setBusy(true);
    try {
      const offer = await announcePrice(plan.id, cycle, Number(amount), date);
      setMessage(`${offer.plan} 요금 변경을 등록했습니다. 시행일 ${offer.effectiveOn}.`);
      setAmount('');
    } catch {
      setMessage(
        '등록 여부를 확인해 주세요. 내일부터 30일 이내 날짜와 인상 금액을 입력해야 하며 같은 주기의 예정 변경은 하나만 등록할 수 있습니다.',
      );
    } finally {
      setBusy(false);
    }
  }
  return (
    <details>
      <summary>요금 인상·무료 이용권의 유료 전환</summary>
      <form onSubmit={(event) => void submit(event)}>
        <label>
          상품{' '}
          <select required value={planId} onChange={(e) => setPlanId(e.target.value)}>
            <option value="">상품 선택</option>
            {plans
              .filter((p) => p.isActive)
              .map((p) => (
                <option key={p.id} value={p.id}>
                  {p.name} · {p.userType === 'BUSINESS' ? '기업' : '개인'}
                </option>
              ))}
          </select>
        </label>
        <label>
          결제 주기{' '}
          <select value={cycle} onChange={(e) => setCycle(e.target.value as PricingCycle)}>
            <option value="MONTHLY">월간</option>
            <option value="YEARLY">연간</option>
          </select>
        </label>
        <label>
          변경 금액(원){' '}
          <input
            type="number"
            required
            step={1}
            min={(previous ?? 0) + 1}
            max={99999999}
            value={amount}
            onChange={(e) => setAmount(e.target.value)}
          />
        </label>
        <label>
          시행일{' '}
          <input type="date" required value={date} onChange={(e) => setDate(e.target.value)} />
        </label>
        <Button type="submit" disabled={busy}>
          변경 조건 확인
        </Button>
        {message && <p role="status">{message}</p>}
      </form>
    </details>
  );
}
