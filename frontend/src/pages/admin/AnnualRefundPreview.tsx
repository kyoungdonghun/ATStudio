import { useEffect, useRef, useState, type FormEvent } from 'react';
import {
  previewAnnualRefund,
  type AdminSubscriptionPayment,
  type AnnualRefundQuote,
  type AnnualRefundReview,
} from '@/api/admin';
import { canReviewAnnual, localPrice } from '@/config/storefront';
import { useAccountStorageCurrent } from '@/hooks/useAccountStorageCurrent';
import { getAuthSessionGeneration, isAuthSessionCurrent, useAuthStore } from '@/store/authStore';
import { formatNumber } from '@/utils/format';
import { isCalendarDate, isSeoulTimestamp, nextBillingDate } from '@/utils/purchaseReturn';
import styles from './PaymentOperationsPage.module.css';

// Compare with the fixed stage 16 purchase fixture, never the editable plan catalog.
function matches(
  quote: AnnualRefundQuote,
  payment: AdminSubscriptionPayment,
  review: AnnualRefundReview,
) {
  if (
    !isCalendarDate(quote.start) ||
    quote.received !== review.receivedKst.slice(0, 10) ||
    quote.received < quote.start ||
    quote.received > nextBillingDate('YEARLY', new Date(quote.start)) ||
    quote.paid !== payment.amount ||
    quote.monthly !== localPrice('MONTHLY') ||
    quote.usedExtras !== review.usedExtras ||
    !Number.isSafeInteger(quote.alreadyReturned) ||
    quote.alreadyReturned < 0 ||
    quote.alreadyReturned > quote.paid
  )
    return false;

  // Clamp each anniversary to its own month end, keeping the original purchase day.
  const start = new Date(quote.start);
  const receipt = new Date(quote.received);
  const year = receipt.getUTCFullYear();
  const month = receipt.getUTCMonth();
  const lastDay = new Date(Date.UTC(year, month + 1, 0)).getUTCDate();
  let months = (year - start.getUTCFullYear()) * 12 + month - start.getUTCMonth();
  if (receipt.getUTCDate() < Math.min(start.getUTCDate(), lastDay)) months--;
  return (
    quote.months === months &&
    quote.amount ===
      Math.max(0, quote.paid - quote.monthly * months - quote.usedExtras - quote.alreadyReturned)
  );
}

export default function AnnualRefundPreview({
  payment,
  session,
  onClose,
}: {
  payment: AdminSubscriptionPayment;
  session: number;
  onClose: () => void;
}) {
  const current = useAccountStorageCurrent();
  const admin = useAuthStore(
    (state) =>
      state.role === 'ADMIN' &&
      state.user?.role === 'ADMIN' &&
      !!state.accessToken &&
      getAuthSessionGeneration() === session,
  );
  const pending = useRef<AbortController | null>(null);
  const [confirmed, setConfirmed] = useState(false);
  const [busy, setBusy] = useState(false);
  const [quote, setQuote] = useState<AnnualRefundQuote | null>(null);
  const [error, setError] = useState('');
  const valid = current && admin && isAuthSessionCurrent(session) && canReviewAnnual(payment);
  useEffect(() => {
    if (!valid) onClose();
    return () => pending.current?.abort();
  }, [valid, onClose]);
  if (!valid) return null;

  function invalidate() {
    pending.current?.abort();
    pending.current = null;
    setBusy(false);
    setError('');
    setQuote(null);
  }

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!confirmed || pending.current || !isAuthSessionCurrent(session)) return;
    invalidate();
    const fields = new FormData(event.currentTarget);
    const caseRef = String(fields.get('caseRef') ?? '').trim();
    const evidenceRef = String(fields.get('evidenceRef') ?? '').trim();
    const receivedKst = String(fields.get('receivedKst') ?? '');
    const extras = String(fields.get('usedExtras') ?? '');
    if (
      ![caseRef, evidenceRef].every((ref) => /^[A-Za-z0-9_-]{1,64}$/.test(ref)) ||
      !isSeoulTimestamp(receivedKst) ||
      !/^\d+$/.test(extras) ||
      !Number.isSafeInteger(Number(extras))
    ) {
      setError('참조 번호, 접수 시각과 사용 금액을 확인해 주세요.');
      return;
    }
    const review: AnnualRefundReview = {
      caseRef,
      evidenceRef,
      receivedKst,
      usedExtras: Number(extras),
      noSubsequentUseConfirmed: true,
    };
    const request = new AbortController();
    pending.current = request;
    setBusy(true);
    try {
      const response = await previewAnnualRefund(payment.id, review, request.signal);
      if (request.signal.aborted || !isAuthSessionCurrent(session)) return;
      if (!matches(response, payment, review)) {
        setError('주문과 환급 산출 근거가 일치하지 않습니다.');
        return;
      }
      setQuote(response);
    } catch {
      if (!request.signal.aborted && isAuthSessionCurrent(session))
        setError('환급액을 확인하지 못했습니다. 접수 시각과 접수 후 사용 내역을 확인해 주세요.');
    } finally {
      if (!request.signal.aborted) {
        pending.current = null;
        setBusy(false);
      }
    }
  }

  return (
    <form
      className={styles.operationPanel}
      onSubmit={submit}
      onChange={(event) => {
        invalidate();
        if ((event.target as HTMLInputElement).type !== 'checkbox') setConfirmed(false);
      }}
    >
      <div className={styles.panelHeader}>
        <div>
          <h2>연간 중도해지 예상 환급액</h2>
          <p>
            주문 {payment.orderId} · 접수일까지 채운 개월만 공제합니다. 실제 환불은 실행되지
            않습니다.
          </p>
        </div>
        <button type="button" className={styles.secondaryBtn} onClick={onClose}>
          닫기
        </button>
      </div>
      <div className={styles.formGrid}>
        <label className={styles.field}>
          사건 참조
          <input className={styles.textInput} name="caseRef" maxLength={64} required />
        </label>
        <label className={styles.field}>
          증빙 참조
          <input className={styles.textInput} name="evidenceRef" maxLength={64} required />
        </label>
        <label className={styles.field}>
          접수 시각 (한국)
          <input
            className={styles.textInput}
            name="receivedKst"
            type="datetime-local"
            step="1"
            required
          />
        </label>
        <label className={styles.field}>
          사용한 부가서비스 금액 (원)
          <input
            className={styles.textInput}
            name="usedExtras"
            type="number"
            min="0"
            defaultValue={0}
            required
          />
        </label>
        <label className={styles.checkField}>
          <input
            type="checkbox"
            checked={confirmed}
            onChange={(e) => setConfirmed(e.target.checked)}
          />
          접수 후 추가 사용 없음 확인
        </label>
        <button className={styles.saveBtn} type="submit" disabled={!confirmed || busy}>
          환급액 산출
        </button>
      </div>
      {error && (
        <p role="alert" className={styles.error}>
          {error}
        </p>
      )}
      {quote && (
        <div className={styles.previewBox} role="status" aria-label="연간 환급액 산출 결과">
          <div>
            이용 시작일 {quote.start} · 접수일 {quote.received}
          </div>
          <div>연간 결제액 {formatNumber(quote.paid)}원</div>
          <div>
            월 정상가 {formatNumber(quote.monthly)}원 × {quote.months}개월
          </div>
          <div>
            부가서비스 {formatNumber(quote.usedExtras)}원 · 기존 환급액{' '}
            {formatNumber(quote.alreadyReturned)}원
          </div>
          <strong>예상 환급액 {formatNumber(quote.amount)}원</strong>
        </div>
      )}
    </form>
  );
}
