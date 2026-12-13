import { useEffect, useRef, useState, type FormEvent } from 'react';
import { Link } from 'react-router-dom';
import { isB2TestMode } from '@/config/appMode';
import {
  createCampaign,
  listCampaigns,
  previewCampaign,
  publishCampaign,
  readCampaignAudit,
  type RecipientAudit,
  type Audience,
  type Campaign,
  type Draft,
  type Kind,
} from '@/api/mailCampaigns';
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

function DeliveryAudit({ id }: { id: number }) {
  const [status, setStatus] = useState('');
  const [page, setPage] = useState(0);
  const [rows, setRows] = useState<RecipientAudit[]>([]);
  const [message, setMessage] = useState('');
  useEffect(() => {
    if (!status) return;
    const request = new AbortController();
    readCampaignAudit(id, status, page, request.signal)
      .then((items) => {
        if (request.signal.aborted) return;
        setRows(items);
        setMessage(items.length ? '' : '해당 발송 기록이 없습니다.');
      })
      .catch(() => {
        if (!request.signal.aborted) setMessage('발송 기록을 불러오지 못했습니다.');
      });
    return () => request.abort();
  }, [id, status, page]);
  return (
    <section aria-label="개별 발송 기록">
      <label>
        개별 발송 기록{' '}
        <select
          value={status}
          onChange={(e) => {
            setStatus(e.target.value);
            setPage(0);
            setRows([]);
            setMessage('');
          }}
        >
          <option value="">상태 선택</option>
          {Object.entries(outcomes).map(([key, name]) => (
            <option key={key} value={key}>
              {name}
            </option>
          ))}
        </select>
      </label>
      {status && (
        <>
          <ul>
            {rows.map((r) => (
              <li key={r.attemptId}>
                발송 #{r.attemptId} · 회원 #{r.memberId} · {outcomes[r.status]} ·{' '}
                {r.updatedAt.replace('T', ' ')} (한국시간)
              </li>
            ))}
          </ul>
          {page > 0 && (
            <button type="button" onClick={() => setPage(page - 1)}>
              이전 기록
            </button>
          )}
          {rows.length === 30 && (
            <button type="button" onClick={() => setPage(page + 1)}>
              다음 기록
            </button>
          )}
          {message && <p role="status">{message}</p>}
        </>
      )}
    </section>
  );
}

export default function MailCampaignsPage() {
  const trial = isB2TestMode();
  const [kind, setKind] = useState<Kind>('TERMS');
  const [audience, setAudience] = useState<Audience>('MEMBERS');
  const [list, setList] = useState<Campaign[]>([]);
  const [selected, setSelected] = useState<Campaign | null>(null);
  const [page, setPage] = useState(0);
  const [refresh, setRefresh] = useState(0);
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState('');
  const pending = useRef(false);

  useEffect(() => {
    const controller = new AbortController();
    listCampaigns(page, controller.signal)
      .then(setList)
      .catch(() => {
        if (!controller.signal.aborted) setMessage('목록을 불러오지 못했습니다.');
      });
    return () => controller.abort();
  }, [page, refresh]);

  async function action(work: () => Promise<Campaign>) {
    if (pending.current) return;
    pending.current = true;
    setBusy(true);
    setMessage('');
    try {
      setSelected(await work());
      setRefresh((value) => value + 1);
    } catch (error) {
      const failure = error as { response?: { data?: { message?: string } } };
      setMessage(
        failure.response?.data?.message ??
          '처리 결과를 확인하지 못했습니다. 목록에서 현재 상태를 확인해 주세요.',
      );
    } finally {
      pending.current = false;
      setBusy(false);
    }
  }
  function create(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (trial && kind === 'MARKETING') return;
    const values = new FormData(event.currentTarget);
    const field = (name: string) => String(values.get(name) ?? '').trim();
    const draft: Draft = {
      kind,
      audience,
      planId: audience === 'PLAN' ? Number(field('planId')) : null,
      title: field('title'),
      revision: field('revision'),
      reason: field('reason'),
      beforeText: field('beforeText'),
      afterText: field('afterText'),
      options: field('options'),
      sendOn: field('sendOn'),
      effectiveOn: field('effectiveOn'),
    };
    void action(() => createCampaign(draft));
  }

  return (
    <main className={styles.page}>
      <h1 className={styles.title}>{trial ? '정책 메일' : '정책·광고 메일'}</h1>
      {trial && <p>가오픈 기간에는 정책 안내만 발송하며 광고 메일은 보내지 않습니다.</p>}
      <form onSubmit={create} className={styles.form}>
        <label className={styles.formGroup}>
          종류
          <select
            value={kind}
            onChange={(e) => {
              const next = e.target.value as Kind;
              if (
                Object.prototype.hasOwnProperty.call(kinds, next) &&
                !(trial && next === 'MARKETING')
              ) {
                setKind(next);
              }
            }}
          >
            {Object.entries(kinds)
              .filter(([key]) => !trial || key !== 'MARKETING')
              .map(([key, label]) => (
                <option key={key} value={key}>
                  {label}
                </option>
              ))}
          </select>
        </label>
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
          <label>
            상품 번호 <input type="number" min="1" name="planId" required />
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
        <button type="submit" disabled={busy}>
          초안 저장 및 대상 확인
        </button>
      </form>

      <h2>캠페인 목록</h2>
      <button type="button" onClick={() => setRefresh((value) => value + 1)}>
        목록 새로고침
      </button>
      <ul>
        {list.map((item) => (
          <li key={item.id}>
            <button
              type="button"
              disabled={busy}
              onClick={() => action(() => previewCampaign(item.id))}
            >
              {item.title} · {item.revision} · {item.state === 'DRAFT' ? '초안' : '승인됨'}
            </button>
          </li>
        ))}
      </ul>
      {page > 0 && (
        <button type="button" onClick={() => setPage(page - 1)}>
          이전
        </button>
      )}
      {list.length === 20 && (
        <button type="button" onClick={() => setPage(page + 1)}>
          다음
        </button>
      )}
      {selected && (
        <section aria-label="캠페인 검토">
          <h2>{selected.title}</h2>
          <p>
            {kinds[selected.kind]} · {selected.revision} · {audiences[selected.audience]}{' '}
            {selected.planId ?? ''}
          </p>
          <p>발송 시작일 {selected.sendOn}</p>
          <p style={{ whiteSpace: 'pre-wrap' }}>{selected.details}</p>
          {selected.state === 'DRAFT' && trial && selected.kind === 'MARKETING' ? (
            <p>가오픈 기간에는 광고 초안을 승인하거나 발송 예약할 수 없습니다.</p>
          ) : selected.state === 'DRAFT' ? (
            <>
              <p>현재 예상 수신자 {selected.eligibleNow}명</p>
              <button
                type="button"
                disabled={busy}
                onClick={() => action(() => publishCampaign(selected.id))}
              >
                {selected.kind === 'MARKETING'
                  ? '광고 내용 승인 및 발송 예약'
                  : '정책 공지 게시 및 개별 발송 예약'}
              </button>
            </>
          ) : (
            <>
              <p>
                {selected.audienceFixedAt
                  ? '발송 대상 확정 · ' + selected.audienceFixedAt.replace('T', ' ') + ' (한국시간)'
                  : '발송 시작일에 대상을 확정합니다.'}
              </p>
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
