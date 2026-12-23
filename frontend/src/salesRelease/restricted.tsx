import { useRef, useState, type FormEvent } from 'react';

import { verifyQuote, type Client } from './requests';
import type { BillingAgreementPrepareResponse as Order } from '../api/payments';
import type { SubscriptionPlan } from '../api/subscriptions';
import type { LoginResponse, MeResponse } from '../api/auth';
import type { TrackListItem } from '../types';
import { isCalendarDate } from '../utils/purchaseReturn';
import { renewalTermsNotice } from '../utils/purchaseTerms';

type Review = {
  start: string;
  received: string;
  monthly: number;
  months: number;
  amount: number;
  alreadyReturned: number;
  usedExtras: number;
  paid: number;
};
function Field({
  label,
  name,
  type = 'text',
  pattern,
}: {
  label: string;
  name: string;
  type?: string;
  pattern?: string;
}) {
  return (
    <label>
      {label}
      <input name={name} type={type} pattern={pattern} required autoComplete="off" />
    </label>
  );
}
type Action = (data: FormData) => Promise<string>;
export function Restricted({ client }: { client: Client }) {
  const { request } = client;
  const [me, setMe] = useState<MeResponse>();
  const [plans, setPlans] = useState<SubscriptionPlan[]>([]);
  const [order, setOrder] = useState<Order>();
  const [review, setReview] = useState<Review>();
  const [tracks, setTracks] = useState<TrackListItem[]>([]);
  const [message, setMessage] = useState('');
  const [busy, setBusy] = useState(false);
  const active = useRef(false);
  const pending = useRef<{ plan: number; cycle: string; key: string }>();
  const submit = (action: Action) => async (e: FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    if (active.current) return;
    const data = new FormData(e.currentTarget);
    active.current = true;
    setBusy(true);
    setMessage('확인 중…');
    try {
      setMessage(await action(data));
    } catch {
      setMessage('완료 여부를 확인하지 못했습니다. 다시 실행하기 전에 처리 결과를 확인하세요.');
    } finally {
      active.current = false;
      setBusy(false);
    }
  };
  const q = order?.purchaseQuote;
  const login: Action = async (data) => {
    const { data: session } = await request<{ data: LoginResponse }>(
      'auth/login',
      Object.fromEntries(data),
    );
    try {
      client.authenticate(session.accessToken);
      const { data: user } = await request<{ data: MeResponse }>('users/me');
      if (
        !['ADMIN', 'USER'].includes(user.role) ||
        user.isVerified !== true ||
        user.trialConsentRequired ||
        user.email !== String(data.get('email')).trim().toLowerCase() ||
        !Number.isSafeInteger(user.id) ||
        user.id <= 0 ||
        !['INDIVIDUAL', 'BUSINESS'].includes(user.userType)
      )
        throw Error();
      setMe(user);
    } catch {
      client.stop();
    }
    return '시험 계정 로그인 완료';
  };
  const prepare: Action = async (data) => {
    const plan = plans.find((p) => p.id === Number(data.get('plan')));
    if (!plan) throw Error();
    const cycle = data.get('cycle');
    if (cycle !== 'YEARLY' && cycle !== 'MONTHLY') throw Error();
    // Keep an uncertain command bound to one product and key for this session.
    pending.current ??= { plan: plan.id, cycle, key: crypto.randomUUID() };
    if (pending.current.plan !== plan.id || pending.current.cycle !== cycle) throw Error();
    const { data: prepared } = await request<{ data: Order }>(
      'payments/billing-agreements/prepare',
      { subscriptionId: plan.id, billingCycle: cycle, purpose: 'SUBSCRIBE' },
      pending.current.key,
    );
    verifyQuote(prepared, plan, cycle);
    pending.current = undefined;
    setOrder(prepared);
    return '구매 조건을 확인하세요.';
  };
  const accept: Action = async (data) => {
    if (!order || !q || data.getAll('confirm').length !== 5 || !data.has('renew')) throw Error();
    const plan = plans.find((p) => p.id === order.subscriptionId);
    if (!plan) throw Error();
    verifyQuote(order, plan, order.billingCycle);
    const { data: id } = await request<{ data: string }>('payments/billing-agreements/consent', {
      orderId: order.orderId,
      quoteId: q.quoteId,
      confirmations: q.confirmations.map(() => true),
      renewalAccepted: true,
    });
    if (id !== q.quoteId) throw Error();
    setOrder(undefined);
    return '동의를 저장했습니다. 결제는 진행하지 않습니다.';
  };
  return (
    <section className="restricted">
      <h1>AT.M · 판매 기능 시험</h1>
      <p>로컬 TEST 전용 · 실제 결제와 원본 제공은 중단되어 있습니다. 시험 자료만 입력하세요.</p>
      <div role="status">{message}</div>
      <fieldset disabled={busy}>
        <form
          onSubmit={submit(async () => {
            const result = await request<{ dataList: TrackListItem[] }>('tracks');
            setTracks(result.dataList.filter((t) => Number.isSafeInteger(t.id) && t.id > 0));
            return '음원 조회 완료';
          })}
        >
          <button>음원 조회</button>
        </form>
        {tracks.map((t) => (
          <article key={t.id}>
            {t.title}
            <audio preload="none" controls src={'/api/tracks/' + t.id + '/stream'} />
          </article>
        ))}
        {!me ? (
          <form onSubmit={submit(login)}>
            <Field label="시험 이메일" name="email" type="email" />
            <Field label="비밀번호" name="password" type="password" />
            <button>로그인</button>
          </form>
        ) : (
          <>
            <form
              onSubmit={submit(async () => {
                try {
                  await request('auth/logout', {});
                } finally {
                  location.replace('/');
                }
                return '';
              })}
            >
              <button>로그아웃</button>
            </form>
            {me.role === 'USER' &&
              (!q || !order ? (
                <>
                  <form
                    onSubmit={submit(async () => {
                      const list = await request<{ dataList: SubscriptionPlan[] }>('subscriptions');
                      setPlans(
                        list.dataList.filter((p) => p.isActive && p.userType === me.userType),
                      );
                      return '상품 조회 완료';
                    })}
                  >
                    <button>상품 조회</button>
                  </form>
                  {plans.length > 0 && (
                    <form onSubmit={submit(prepare)}>
                      <label>
                        상품
                        <select name="plan">
                          {plans.map((p) => (
                            <option key={p.id} value={p.id}>
                              {p.name}
                            </option>
                          ))}
                        </select>
                      </label>
                      <label>
                        주기
                        <select name="cycle">
                          <option value="MONTHLY">월간</option>
                          <option value="YEARLY">연간</option>
                        </select>
                      </label>
                      <button>시험 주문 준비</button>
                    </form>
                  )}
                </>
              ) : (
                <form onSubmit={submit(accept)}>
                  <h2>
                    {q.planName} · {order.billingCycle === 'YEARLY' ? '연간' : '월간'}{' '}
                    {order.amount.toLocaleString()}원
                  </h2>
                  <p>
                    {q.rightsScope} · 월 정상가 {q.monthlyListPrice.toLocaleString()}원<br />
                    다음 결제 {order.expectedNextBillingDate} · {q.nextAmount.toLocaleString()}원
                    <br />
                    해지 방법 {q.cancellationMethod}
                  </p>
                  <p>{renewalTermsNotice}</p>
                  {q.confirmations.map((s) => (
                    <label key={s}>
                      <input required type="checkbox" name="confirm" />
                      {s}
                    </label>
                  ))}
                  <label>
                    <input required type="checkbox" name="renew" />
                    {q.renewalConsent}
                  </label>
                  <button>시험 동의 저장</button>
                </form>
              ))}
            {me.role === 'ADMIN' && (
              <>
                <form
                  onChange={() => {
                    setReview(undefined);
                    setMessage('');
                  }}
                  onSubmit={submit(async (data) => {
                    setReview(undefined);
                    const { paymentId, caseRef, evidenceRef, receivedKst, usedExtras } =
                      Object.fromEntries(data);
                    const extras = Number(usedExtras);
                    if (
                      !data.has('confirmed') ||
                      !/^[1-9]\d*$/.test(String(paymentId)) ||
                      !/^\d+$/.test(String(usedExtras)) ||
                      !Number.isSafeInteger(extras)
                    )
                      throw Error();
                    const { data: r } = await request<{ data: Review }>(
                      'admin/payments/refund-preview/' + paymentId + '/annual',
                      {
                        caseRef,
                        evidenceRef,
                        receivedKst,
                        usedExtras: extras,
                        noSubsequentUseConfirmed: true,
                      },
                    );
                    if (
                      !isCalendarDate(r.start) ||
                      !isCalendarDate(r.received) ||
                      r.received !== String(receivedKst).slice(0, 10) ||
                      r.start > r.received ||
                      r.months > 12 ||
                      r.monthly === 0 ||
                      r.paid === 0 ||
                      r.alreadyReturned > r.paid ||
                      r.usedExtras !== extras ||
                      r.amount !==
                        Math.max(
                          0,
                          r.paid - r.monthly * r.months - r.usedExtras - r.alreadyReturned,
                        ) ||
                      ![
                        r.monthly,
                        r.months,
                        r.amount,
                        r.alreadyReturned,
                        r.usedExtras,
                        r.paid,
                      ].every((v) => Number.isSafeInteger(v) && v >= 0)
                    )
                      throw Error();
                    setReview(r);
                    return '산출 완료 · 실제 환불은 실행하지 않습니다.';
                  })}
                >
                  <h2>연간 중도해지 검토</h2>
                  <Field label="결제 번호" name="paymentId" pattern="[1-9][0-9]*" />
                  <Field label="사건 참조" name="caseRef" />
                  <Field label="증빙 참조" name="evidenceRef" />
                  <Field label="접수 시각 (한국)" name="receivedKst" type="datetime-local" />
                  <Field label="사용한 부가서비스 금액 (원)" name="usedExtras" pattern="[0-9]+" />
                  <label>
                    <input type="checkbox" name="confirmed" required />
                    접수 후 추가 사용 없음 확인
                  </label>
                  <button>환급액 산출</button>
                  {review && (
                    <p>
                      시작일 {review.start} · 접수일 {review.received}
                      <br />
                      결제 {review.paid}원 · 월 정상가 {review.monthly}원 × {review.months}개월 ·
                      부가서비스 {review.usedExtras}원 · 기환급 {review.alreadyReturned}원 · 예상
                      환급 {review.amount.toLocaleString()}원
                    </p>
                  )}
                </form>
                <form
                  onSubmit={submit(async (data) => {
                    const { trackId, isrc, version, sha256 } = Object.fromEntries(data);
                    if (!/^\d+$/.test(String(trackId))) throw Error();
                    const result = await request<{ data: { isrc: string } }>(
                      'admin/tracks/' + trackId + '/recording',
                      { isrc, version: Number(version), sha256 },
                    );
                    if (result.data.isrc !== isrc) throw Error();
                    return '녹음 정보 저장 완료';
                  })}
                >
                  <h2>녹음 정보</h2>
                  <Field label="곡 번호" name="trackId" pattern="[1-9][0-9]*" />
                  <Field label="ISRC" name="isrc" pattern="[A-Z]{2}[A-Z0-9]{3}[0-9]{7}" />
                  <Field label="세대" name="version" pattern="[0-9]+" />
                  <Field label="원본 SHA-256" name="sha256" pattern="[0-9a-f]{64}" />
                  <button>녹음 정보 저장</button>
                </form>
              </>
            )}
          </>
        )}
      </fieldset>
    </section>
  );
}
