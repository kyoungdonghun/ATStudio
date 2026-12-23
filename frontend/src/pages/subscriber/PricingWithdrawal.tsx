import { useRef, useState } from 'react';
import { Link } from 'react-router-dom';
import { createQuestion, fetchQuestionDetail } from '@/api/questions';
import type { MySubscription } from '@/api/userSubscriptions';
import { isLocalSubscription, localBuyerBlocked } from '@/config/storefront';
import { isAuthSessionCurrent, useAuthStore } from '@/store/authStore';
import { pendingWithdrawal, withdrawalRequest } from '@/utils/withdrawalRequest';
import Button from '@/components/ui/Button';

export default function PricingWithdrawal({
  session,
  subscription,
}: {
  session: number;
  subscription: MySubscription;
}) {
  const [confirmed, setConfirmed] = useState(false);
  const sent = useRef(false);
  const [result, setResult] = useState<'ready' | 'sending' | 'unknown' | number>('ready');
  const blocked = useAuthStore(localBuyerBlocked);
  const owner = useAuthStore((state) => state.user?.id);
  if (blocked || !isLocalSubscription(subscription, owner)) return null;

  function current() {
    const state = useAuthStore.getState();
    return (
      isAuthSessionCurrent(session) &&
      !localBuyerBlocked(state) &&
      state.user?.id === subscription.userId
    );
  }

  async function submit() {
    if (!confirmed || sent.current || !current() || !isLocalSubscription(subscription, owner))
      return;
    sent.current = true;
    setResult('sending');
    try {
      const ticket = await createQuestion(withdrawalRequest, { skipAuthReplay: true });
      if (!current()) return;
      if (
        !Number.isSafeInteger(ticket.id) ||
        ticket.id <= 0 ||
        !pendingWithdrawal(ticket) ||
        (ticket.user && ticket.user.id !== owner)
      ) {
        setResult('unknown');
        return;
      }
      const detail = await fetchQuestionDetail(ticket.id);
      if (current())
        setResult(
          detail.id === ticket.id && detail.user?.id === owner && pendingWithdrawal(detail)
            ? ticket.id
            : 'unknown',
        );
    } catch {
      if (current()) setResult('unknown');
    }
  }
  return (
    <details>
      <summary>{withdrawalRequest.title}</summary>
      <p>
        탈퇴 요청은 즉시 비공개로 접수됩니다. 담당자가 미사용 기간과 환불 가능 여부를 확인한 뒤
        탈퇴를 처리합니다.
      </p>
      <p>
        접수만으로 계정이 삭제되거나 자동 갱신이 중단되거나 환불이 진행되지는 않습니다. 자동 갱신은{' '}
        <Link to="/subscriptions/manage">구독 관리</Link>에서 별도로 해지해 주세요.
      </p>
      {typeof result === 'number' ? (
        <p role="status">
          <Link to={`/questions/${result}`}>비공개 접수 내역 #{result}</Link>
        </p>
      ) : result === 'unknown' ? (
        <p role="alert">
          접수 여부를 확인하지 못했습니다. 다시 요청하기 전에{' '}
          <Link to="/questions?tab=mine">내 문의</Link>에서 확인해 주세요.
        </p>
      ) : (
        <>
          <label>
            <input
              type="checkbox"
              checked={confirmed}
              disabled={result === 'sending'}
              onChange={(e) => setConfirmed(e.target.checked)}
            />
            탈퇴 요청을 비공개로 접수하는 데 동의합니다.
          </label>
          <Button
            type="button"
            variant="danger"
            size="sm"
            disabled={!confirmed || result === 'sending'}
            onClick={submit}
          >
            {result === 'sending' ? '접수 확인 중…' : '탈퇴 요청 접수'}
          </Button>
        </>
      )}
    </details>
  );
}
