import { useCallback, useEffect, useRef, useState, type FormEvent } from 'react';
import { Link } from 'react-router-dom';
import { isB2TestMode, isSalesCandidate } from '@/config/appMode';
import {
  createCampaign,
  listCampaigns,
  previewCampaign,
  publishCampaign,
  readCampaignAudit,
  type Audience,
  type Campaign,
  type Draft,
  type Kind,
} from '@/api/mailCampaigns';
import { fetchAdminSubscriptionPlans, type SubscriptionPlan } from '@/api/subscriptions';
import styles from './NoticeCreatePage.module.css';

const kinds: Record<Kind, string> = {
  TERMS: '일반 이용약관',
  ADVERSE_TERMS: '불리한 이용약관',
  PRIVACY: '개인정보처리방침',
  MARKETING: '광고성 행사',
};
const audiences: Record<Audience, string> = {
  MEMBERS: '전체 인증 회원',
  SUBSCRIBERS: '이용기간이 남은 구독 회원',
  PLAN: '지정 상품의 구독 회원',
};
const outcomes: Record<string, string> = {
  PENDING: '대기',
  CLAIMED: '발송 시도 기록',
  UNKNOWN: '결과 불명',
  ACCEPTED: '발송사 접수',
  SUPPRESSED: '발송 제외',
};
const labels = {
  revision: '버전 식별자',
  title: '제목',
  reason: '변경 사유',
  beforeText: '종전 내용',
  afterText: '변경 내용',
  options: '회원 선택·해지·문의 방법',
};

function useMailPage<T>(load: (page: number, signal: AbortSignal) => Promise<T[]>) {
  const [query, setQuery] = useState({ page: 0 });
  const [result, setResult] = useState<{ query: typeof query; rows: T[] | null }>();

  useEffect(() => {
    const request = new AbortController();
    load(query.page, request.signal)
      .then((rows) => {
        if (!request.signal.aborted) setResult({ query, rows });
      })
      .catch(() => {
        if (!request.signal.aborted) setResult({ query, rows: null });
      });
    return () => request.abort();
  }, [load, query]);

  // A retry for the same page also gets a fresh owner. Never display the prior result.
  return {
    rows: result?.query === query ? result.rows : undefined,
    page: query.page,
    go: (page: number) => setQuery({ page }),
  };
}

function DeliveryRows({ id, status }: { id: number; status: string }) {
  const load = useCallback(
    (page: number, signal: AbortSignal) => readCampaignAudit(id, status, page, signal),
    [id, status],
  );
  const { page, rows, go } = useMailPage(load);
  if (rows === undefined) return <p role="status">발송 기록을 불러오는 중입니다.</p>;
  if (rows === null) {
    return (
      <div role="alert">
        <p>발송 기록을 불러오지 못했습니다.</p>
        <button type="button" onClick={() => go(page)}>
          {page + 1}쪽 다시 조회
        </button>
      </div>
    );
  }

  return (
    <>
      <p role="status">{rows.length ? `${page + 1}쪽` : '해당 발송 기록이 없습니다.'}</p>
      <ul>
        {rows.map((r) => (
          <li key={r.attemptId}>
            발송 #{r.attemptId} · 회원 #{r.memberId} · {outcomes[r.status]} ·{' '}
            {r.updatedAt.replace('T', ' ')} (한국시간)
          </li>
        ))}
      </ul>
      {page > 0 && (
        <button type="button" onClick={() => go(page - 1)}>
          이전 기록
        </button>
      )}
      {rows.length === 30 && (
        <button type="button" onClick={() => go(page + 1)}>
          다음 기록
        </button>
      )}
    </>
  );
}

function DeliveryAudit({ id }: { id: number }) {
  const [status, setStatus] = useState('');
  return (
    <section aria-label="개별 발송 기록">
      <label>
        개별 발송 기록{' '}
        <select value={status} onChange={(e) => setStatus(e.target.value)}>
          <option value="">상태 선택</option>
          {Object.entries(outcomes).map(([key, name]) => (
            <option key={key} value={key}>
              {name}
            </option>
          ))}
        </select>
      </label>
      {status && <DeliveryRows key={status} id={id} status={status} />}
    </section>
  );
}

function planLabel(plan: SubscriptionPlan) {
  const audience = plan.userType === 'BUSINESS' ? '기업' : '개인';
  return `${plan.name} · ${audience} · #${plan.id}${plan.isActive ? '' : ' (비활성)'}`;
}

type CampaignAction =
  | { type: 'create'; target: Draft }
  | { type: 'preview' | 'publish'; target: Campaign };

function matchesRequest({ type, target }: CampaignAction, result: Campaign) {
  if (
    !Number.isSafeInteger(result.id) ||
    result.id <= 0 ||
    typeof result.details !== 'string' ||
    !result.details.trim() ||
    target.kind !== result.kind ||
    target.revision !== result.revision ||
    target.title !== result.title ||
    target.audience !== result.audience ||
    target.planId !== result.planId ||
    target.sendOn !== result.sendOn ||
    target.effectiveOn !== result.effectiveOn
  ) {
    return false;
  }
  if (type === 'create') return result.state === 'DRAFT';
  if (target.id !== result.id || target.details !== result.details) return false;
  // Another operator can publish a draft between the list and the preview.
  if (type === 'publish' || target.state === 'PUBLISHED') return result.state === 'PUBLISHED';
  return result.state === 'DRAFT' || result.state === 'PUBLISHED';
}

export default function MailCampaignsPage() {
  const trial = isB2TestMode();
  const policyOnly = trial || isSalesCandidate();
  const [kind, setKind] = useState<Kind>('TERMS');
  const [audience, setAudience] = useState<Audience>('MEMBERS');
  const { rows: list, page, go } = useMailPage(listCampaigns);
  const [selected, setSelected] = useState<Campaign | null>(null);
  const [plans, setPlans] = useState<SubscriptionPlan[] | null>(null);
  const [planError, setPlanError] = useState(false);
  const [planRetry, setPlanRetry] = useState(0);
  const needsPlans = audience === 'PLAN' || selected?.audience === 'PLAN';
  const selectedPlan = plans?.find((plan) => plan.id === selected?.planId);
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState('');
  const pending = useRef(false);

  useEffect(() => {
    if (!needsPlans || plans) return;
    const controller = new AbortController();
    setPlanError(false);
    fetchAdminSubscriptionPlans(controller.signal)
      .then((result) => {
        if (!controller.signal.aborted) setPlans(result);
      })
      .catch(() => {
        if (!controller.signal.aborted) setPlanError(true);
      });
    return () => controller.abort();
  }, [needsPlans, plans, planRetry]);

  function showPage(next: number) {
    if (pending.current) return;
    setSelected(null);
    setMessage('');
    go(next);
  }

  async function action(request: CampaignAction) {
    if (isSalesCandidate() && request.type !== 'preview') return;
    if (pending.current) return;
    pending.current = true;
    setSelected(null);
    setBusy(true);
    setMessage('');
    try {
      const { type, target } = request;
      const result = await (type === 'create'
        ? createCampaign(target)
        : type === 'preview'
          ? previewCampaign(target.id)
          : publishCampaign(target.id));
      if (!matchesRequest(request, result)) {
        setMessage('선택한 캠페인과 조회 결과가 달라 작업을 중단했습니다.');
        return;
      }
      setSelected(result);
      if (type === 'preview' && target.state !== result.state) go(page);
    } catch (error) {
      const failure = error as { response?: { data?: { message?: string } } };
      setMessage(
        failure.response?.data?.message ??
          '처리 결과를 확인하지 못했습니다. 목록에서 현재 상태를 확인해 주세요.',
      );
    } finally {
      // Reconcile uncertain writes by reading the list, never by replaying the action.
      if (request.type !== 'preview') go(page);
      pending.current = false;
      setBusy(false);
    }
  }
  function create(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (policyOnly && kind === 'MARKETING') return;
    const values = new FormData(event.currentTarget);
    const field = (name: string) => String(values.get(name) ?? '').trim();
    const planId = audience === 'PLAN' ? Number(field('planId')) : null;
    if (audience === 'PLAN' && !plans?.some((plan) => plan.id === planId)) {
      setSelected(null);
      setMessage('대상 상품을 선택해 주세요.');
      return;
    }
    const draft: Draft = {
      kind,
      audience,
      planId,
      title: field('title'),
      revision: field('revision'),
      reason: field('reason'),
      beforeText: field('beforeText'),
      afterText: field('afterText'),
      options: field('options'),
      sendOn: field('sendOn'),
      effectiveOn: field('effectiveOn'),
    };
    void action({ type: 'create', target: draft });
  }

  return (
    <main className={styles.page}>
      <h1 className={styles.title}>{policyOnly ? '정책 메일' : '정책·광고 메일'}</h1>
      {trial && <p>가오픈 기간에는 정책 안내만 발송하며 광고 메일은 보내지 않습니다.</p>}
      {isSalesCandidate() ? (
        <p>판매 시험에서는 메일 초안 작성과 발행을 할 수 없습니다.</p>
      ) : (
        <form
          key={kind === 'MARKETING' ? 'marketing' : 'policy'}
          onSubmit={create}
          className={styles.form}
        >
          <label className={styles.formGroup}>
            종류
            <select
              value={kind}
              disabled={busy}
              onChange={(e) => {
                const next = e.target.value as Kind;
                if (
                  Object.prototype.hasOwnProperty.call(kinds, next) &&
                  !(policyOnly && next === 'MARKETING')
                ) {
                  if ((kind === 'MARKETING') !== (next === 'MARKETING')) {
                    setSelected(null);
                    setMessage('');
                  }
                  setKind(next);
                }
              }}
            >
              {Object.entries(kinds)
                .filter(([key]) => !policyOnly || key !== 'MARKETING')
                .map(([key, label]) => (
                  <option key={key} value={key}>
                    {label}
                  </option>
                ))}
            </select>
          </label>
          {!policyOnly && (
            <p>광고와 정책 공지 사이를 전환하면 작성 중인 문구와 날짜가 지워집니다.</p>
          )}
          <label className={styles.formGroup}>
            적용 대상
            <select value={audience} onChange={(e) => setAudience(e.target.value as Audience)}>
              {Object.entries(audiences).map(([key, label]) => (
                <option key={key} value={key}>
                  {label}
                </option>
              ))}
            </select>
          </label>
          {audience === 'PLAN' && (
            <label className={styles.formGroup}>
              대상 상품
              <select className={styles.formInput} name="planId" required disabled={!plans?.length}>
                <option value="">
                  {plans ? (plans.length ? '상품 선택' : '등록된 상품 없음') : '상품 확인 필요'}
                </option>
                {plans?.map((plan) => (
                  <option key={plan.id} value={plan.id}>
                    {planLabel(plan)}
                  </option>
                ))}
              </select>
            </label>
          )}
          {Object.entries(labels)
            .filter(
              ([field]) => kind !== 'MARKETING' || ['title', 'reason', 'revision'].includes(field),
            )
            .map(([field, label]) => (
              <label className={styles.formGroup} key={field}>
                {field === 'reason' && kind === 'MARKETING' ? '행사 대상·조건·혜택' : label}
                <input
                  className={styles.formInput}
                  name={field}
                  required
                  maxLength={field === 'revision' ? 80 : field === 'title' ? 120 : 600}
                  pattern={field === 'revision' ? '[A-Za-z0-9._\\-]+' : undefined}
                />
              </label>
            ))}
          <label>
            발송 시작일 <input type="date" name="sendOn" required />
          </label>
          <label>
            {kind === 'MARKETING' ? '행사 종료일' : '정책 시행일'}{' '}
            <input type="date" name="effectiveOn" required />
          </label>
          {kind === 'ADVERSE_TERMS' && (
            <p>공지 게시와 개별 안내는 시행 30일 전까지 시작해야 합니다.</p>
          )}
          {kind === 'MARKETING' && (
            <p>발송 직전 유효한 광고 이메일 수신 동의가 있는 회원에게만 발송합니다.</p>
          )}
          <button type="submit" disabled={busy || (audience === 'PLAN' && !plans?.length)}>
            초안 저장 및 대상 확인
          </button>
        </form>
      )}

      <h2>캠페인 목록</h2>
      <button type="button" disabled={busy} onClick={() => showPage(page)}>
        목록 새로고침
      </button>
      {list === null && <p role="alert">목록을 불러오지 못했습니다. 목록을 새로고침해 주세요.</p>}
      <ul>
        {list?.map((item) => (
          <li key={item.id}>
            <button
              type="button"
              disabled={busy}
              onClick={() => action({ type: 'preview', target: item })}
            >
              {item.title} · {item.revision} · {item.state === 'DRAFT' ? '초안' : '승인됨'}
            </button>
          </li>
        ))}
      </ul>
      {list && page > 0 && (
        <button type="button" disabled={busy} onClick={() => showPage(page - 1)}>
          이전
        </button>
      )}
      {list?.length === 20 && (
        <button type="button" disabled={busy} onClick={() => showPage(page + 1)}>
          다음
        </button>
      )}
      {needsPlans && planError && (
        <div role="alert">
          상품 목록을 불러오지 못했습니다.
          <button type="button" onClick={() => setPlanRetry((current) => current + 1)}>
            상품 다시 조회
          </button>
        </div>
      )}
      {selected && (
        <section aria-label="캠페인 검토">
          <h2>{selected.title}</h2>
          <p>
            {kinds[selected.kind]} · {selected.revision} · {audiences[selected.audience]}{' '}
            {selected.audience === 'PLAN' &&
              (selectedPlan ? planLabel(selectedPlan) : '상품을 확인할 수 없습니다.')}
          </p>
          <p>발송 시작일 {selected.sendOn}</p>
          <p style={{ whiteSpace: 'pre-wrap' }}>{selected.details}</p>
          {selected.state === 'DRAFT' && policyOnly && selected.kind === 'MARKETING' ? (
            <p>
              {trial ? '가오픈 기간에는' : '판매 시험에서는'} 광고 초안을 승인하거나 발송 예약할 수
              없습니다.
            </p>
          ) : selected.state === 'DRAFT' ? (
            <>
              <p>현재 예상 수신자 {selected.eligibleNow}명</p>
              <button
                type="button"
                disabled={
                  isSalesCandidate() || busy || (selected.audience === 'PLAN' && !selectedPlan)
                }
                onClick={() => action({ type: 'publish', target: selected })}
              >
                {selected.kind === 'MARKETING'
                  ? '광고 내용 승인 및 발송 예약'
                  : '정책 공지 게시 및 개별 발송 예약'}
              </button>
            </>
          ) : (
            <>
              {isSalesCandidate() && <p>판매 시험에서는 대상 확정과 메일 발송이 중지됩니다.</p>}
              {selected.audienceFixedAt ? (
                <p>발송 대상 확정 · {selected.audienceFixedAt.replace('T', ' ')} (한국시간)</p>
              ) : (
                !isSalesCandidate() && <p>발송 시작일에 대상을 확정합니다.</p>
              )}
              {selected.noticeId && (
                <Link to={'/notices/' + selected.noticeId}>게시한 정책 공지 보기</Link>
              )}
              <p>
                {Object.entries(outcomes)
                  .map(([status, label]) => label + ' ' + (selected.counts[status] ?? 0) + '건')
                  .join(' · ')}
              </p>
              <DeliveryAudit key={selected.id} id={selected.id} />
            </>
          )}
        </section>
      )}
      <p role="status">{message}</p>
    </main>
  );
}
