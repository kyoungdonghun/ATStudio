import { useEffect, useRef, useState } from 'react';
import { fetchPricingOffers } from '@/api/pricingConsent';
import type { SubscriptionPlan } from '@/api/subscriptions';
import {
  cancelMySubscription,
  fetchMySubscription,
  reactivateMySubscription,
  type MySubscription,
} from '@/api/userSubscriptions';
import Button from '@/components/ui/Button';
import Modal from '@/components/ui/Modal';
import {
  isLocalPlan,
  isLocalSubscription,
  localBuyerBlocked,
  localPrice,
  pricingStorefront,
} from '@/config/storefront';
import { useAccountStorageCurrent } from '@/hooks/useAccountStorageCurrent';
import { getAuthSessionGeneration, isAuthSessionCurrent, useAuthStore } from '@/store/authStore';
import { safeStorage } from '@/utils/safeStorage';
import styles from './SubscriptionManagePage.module.css';

interface Props {
  member: MySubscription;
  plans: SubscriptionPlan[];
  onVerified: (updated: MySubscription) => void;
  onFailure: (message: string) => void;
}

export default function PricingRenewal({ member, plans, onVerified, onFailure }: Props) {
  const [session] = useState(getAuthSessionGeneration);
  const current = useAccountStorageCurrent();
  const blocked = useAuthStore(localBuyerBlocked);
  const [open, setOpen] = useState(false);
  const [busy, setBusy] = useState(false);
  const request = useRef<AbortController | null>(null);
  useEffect(() => () => request.current?.abort(), []);
  const resume = member.status === 'CANCELLED';
  const action = resume ? '자동 갱신 재개' : '자동 갱신 해지';

  function matches(sub: MySubscription, status: MySubscription['status']) {
    const state = useAuthStore.getState();
    return (
      pricingStorefront &&
      isAuthSessionCurrent(session) &&
      !localBuyerBlocked(state) &&
      safeStorage.getItem('accessToken') === state.accessToken &&
      isLocalSubscription(sub, state.user?.id) &&
      sub.id === member.id &&
      sub.status === status &&
      sub.billingCycle === member.billingCycle &&
      sub.startedAt === member.startedAt &&
      sub.expiresAt === member.expiresAt &&
      (!resume || isLocalPlan(sub.subscription))
    );
  }

  if (!current || blocked || !isAuthSessionCurrent(session)) return null;
  const samePlan = plans.filter((plan) => plan.id === member.subscription.id);
  if (
    !matches(member, member.status) ||
    (resume && (samePlan.length !== 1 || !isLocalPlan(samePlan[0])))
  )
    return <p>현재 요금 정보를 확인할 수 없어 자동 갱신을 변경할 수 없습니다.</p>;

  async function confirm() {
    if (!open || request.current || !matches(member, member.status)) return;
    const controller = new AbortController();
    request.current = controller;
    setBusy(true);
    try {
      const [before, offers] = await Promise.all([
        fetchMySubscription(controller.signal),
        resume ? fetchPricingOffers(controller.signal) : [],
      ]);
      if (controller.signal.aborted) return;
      if (!matches(before, member.status) || !Array.isArray(offers) || offers.length)
        throw Error('Changed terms');
      if (resume) {
        const result = await reactivateMySubscription();
        if (!matches(result, 'ACTIVE')) throw Error('Unexpected reactivation');
      } else await cancelMySubscription();
      if (controller.signal.aborted || !isAuthSessionCurrent(session)) return;
      const after = await fetchMySubscription(controller.signal);
      if (!matches(after, resume ? 'ACTIVE' : 'CANCELLED')) throw Error('Unconfirmed renewal');
      if (!controller.signal.aborted) onVerified(after);
    } catch {
      if (!controller.signal.aborted && isAuthSessionCurrent(session))
        onFailure(
          '자동 갱신 변경을 확인할 수 없습니다. 다시 시도하면 현재 구독 상태만 조회합니다.',
        );
    }
  }

  return (
    <>
      <Button variant={resume ? 'primary' : 'danger'} onClick={() => setOpen(true)}>
        {action}
      </Button>
      <Modal title={action + ' 확인'} open={open} busy={busy} onClose={() => setOpen(false)}>
        <div className={styles.modalBody}>
          <p>
            {resume
              ? '다음 주기부터 자동 갱신을 다시 시작합니다. 모의 갱신 금액은 ' +
                (member.billingCycle === 'YEARLY' ? '연 ' : '월 ') +
                localPrice(member.billingCycle)?.toLocaleString('ko-KR') +
                '원입니다.'
              : '다음 자동 갱신을 중단합니다. 이 작업으로 환불이 신청되지는 않습니다.'}
          </p>
          <p>지금 추가 결제는 없으며 {member.expiresAt}까지 이용할 수 있습니다.</p>
        </div>
        <div className={styles.modalFooter}>
          <Button variant="ghost" disabled={busy} onClick={() => setOpen(false)}>
            돌아가기
          </Button>
          <Button
            variant={resume ? 'primary' : 'danger'}
            disabled={busy}
            loading={busy}
            onClick={confirm}
          >
            {resume ? '재개 확정' : '해지 확정'}
          </Button>
        </div>
      </Modal>
    </>
  );
}
