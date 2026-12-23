import { useState, useEffect, useRef } from 'react';
import { useParams, Link } from 'react-router-dom';
import { fetchLicenseDetail, type LicenseDetail, type LicensePeriod } from '@/api/licenses';
import { classifyLoadError } from '@/api/loadError';
import { isPilotMode } from '@/config/pilotMode';
import { B2_LICENSE_NOTICE, isB2TestMode, isSalesCandidate } from '@/config/appMode';
import { SalesRightsNotice } from './SalesMemberNotice';
import { useAccountStorageCurrent } from '@/hooks/useAccountStorageCurrent';
import { isCalendarDate, isSeoulTimestamp } from '@/utils/purchaseReturn';
import { useAuthStore } from '@/store/authStore';
import { useToastStore } from '@/store/toastStore';
import { formatDate } from '@/utils/format';
import { parsePositiveDecimalRouteID } from '@/utils/routeId';
import { createOwnerKey, createReadKey, getCurrentOwnerKey } from '@/utils/ownerProjection';
import styles from './LicenseDetailPage.module.css';

function validHistory(periods: LicensePeriod[]): boolean {
  const orders = new Set<string>();
  return (
    Array.isArray(periods) &&
    periods.every((period) => {
      if (!period || orders.has(period.orderId)) return false;
      orders.add(period.orderId);
      return (
        [
          period.orderId,
          period.planName,
          period.title,
          period.rightsScope,
          period.termsVersion,
          period.rightsVersion,
        ].every((value) => typeof value === 'string' && value.trim()) &&
        (period.userType === 'INDIVIDUAL' || period.userType === 'BUSINESS') &&
        isCalendarDate(period.startsOn) &&
        isCalendarDate(period.endsOn) &&
        (!isSalesCandidate() ||
          (isCalendarDate(period.validUntil) &&
            period.validUntil >= period.startsOn &&
            period.validUntil <= period.endsOn &&
            typeof period.revoked === 'boolean' &&
            (period.supersededAtKst == null ||
              (isSeoulTimestamp(period.supersededAtKst) &&
                period.supersededAtKst.slice(0, 10) >= period.startsOn)))) &&
        isSeoulTimestamp(period.recordedAt) &&
        period.startsOn <= period.recordedAt.slice(0, 10) &&
        period.recordedAt.slice(0, 10) <= period.endsOn &&
        Number.isSafeInteger(period.audioGeneration) &&
        period.audioGeneration >= 0 &&
        typeof period.audioSha256 === 'string' &&
        /^[0-9a-f]{64}$/i.test(period.audioSha256) &&
        typeof period.isrc === 'string' &&
        /^[A-Z]{2}[A-Z0-9]{3}[0-9]{7}$/.test(period.isrc)
      );
    })
  );
}

export default function LicenseDetailPage() {
  const { licenseId } = useParams<{ licenseId: string }>();
  const id = parsePositiveDecimalRouteID(licenseId);
  const userID = useAuthStore((s) => s.user?.id ?? null);
  const accessToken = useAuthStore((s) => s.accessToken);
  const storageCurrent = useAccountStorageCurrent();

  /* ── State ── */
  const [detail, setDetail] = useState<LicenseDetail | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const requestGeneration = useRef(0);
  const ownerKey = createOwnerKey(userID, accessToken);
  const readKey = createReadKey(ownerKey, 'license-detail', id);
  const currentReadKeyRef = useRef(readKey);
  const [projectionKey, setProjectionKey] = useState<string | null>(null);
  const [errorKey, setErrorKey] = useState<string | null>(null);
  currentReadKeyRef.current = readKey;
  const currentDetail = projectionKey === readKey ? detail : null;
  const currentError = errorKey === readKey ? error : null;
  const currentLoading = loading || (currentDetail === null && currentError === null);

  /* ── Fetch ── */
  useEffect(() => {
    if (id === null || !storageCurrent || readKey === null) {
      requestGeneration.current += 1;
      setDetail(null);
      setLoading(false);
      setError(null);
      return;
    }
    const licenseID = id;
    const requestKey = readKey;
    const requestOwnerKey = ownerKey;
    const generation = ++requestGeneration.current;
    const controller = new AbortController();
    const isCurrent = () =>
      requestKey !== null &&
      generation === requestGeneration.current &&
      currentReadKeyRef.current === requestKey &&
      getCurrentOwnerKey(requestOwnerKey) === requestOwnerKey;

    async function load() {
      try {
        setLoading(true);
        setError(null);
        setDetail(null);
        const data = await fetchLicenseDetail(licenseID, controller.signal);
        if (isCurrent()) {
          if (data.id !== licenseID || data.user.id !== userID) {
            setError('라이선스 정보를 불러오지 못했습니다.');
            setErrorKey(requestKey);
            return;
          }
          setDetail(data);
          setProjectionKey(requestKey);
        }
      } catch (loadError) {
        if (isCurrent() && classifyLoadError(loadError) !== 'cancelled') {
          setError('라이선스 정보를 불러오지 못했습니다.');
          setErrorKey(requestKey);
        }
      } finally {
        if (isCurrent()) setLoading(false);
      }
    }

    void load();
    return () => {
      controller.abort();
      if (requestGeneration.current === generation) requestGeneration.current += 1;
    };
  }, [id, ownerKey, readKey, storageCurrent, userID]);

  async function copyCode() {
    const generation = requestGeneration.current;
    const isCurrent = () =>
      readKey !== null &&
      readKey === currentReadKeyRef.current &&
      generation === requestGeneration.current &&
      getCurrentOwnerKey(ownerKey) === ownerKey;
    if (!currentDetail || !isCurrent()) return;

    try {
      await navigator.clipboard.writeText(currentDetail.licenseCode);
      if (isCurrent()) useToastStore.getState().show('success', '라이선스 코드가 복사되었습니다.');
    } catch {
      if (isCurrent()) useToastStore.getState().show('error', '복사에 실패했습니다.');
    }
  }

  /* ── Render ── */

  if (id === null) {
    return (
      <div className={styles.page}>
        <div className={styles.error}>{'라이선스 주소가 올바르지 않습니다.'}</div>
        <Link to="/licenses" className={styles.backLink}>
          {'라이선스 목록으로'}
        </Link>
      </div>
    );
  }

  if (!storageCurrent || readKey === null) {
    return <div role="alert">로그인 상태가 변경되었습니다. 다시 로그인해 주세요.</div>;
  }

  if (currentLoading) {
    return (
      <div className={styles.page}>
        <div className={styles.loading}>{'라이선스를 불러오는 중...'}</div>
      </div>
    );
  }

  if (currentError || !currentDetail) {
    return (
      <div className={styles.page}>
        <div className={styles.error}>{currentError ?? '라이선스를 찾을 수 없습니다.'}</div>
      </div>
    );
  }

  const history = isB2TestMode() || isPilotMode ? null : currentDetail.periods;
  const invalidHistory = history != null && !validHistory(history);
  return (
    <div className={styles.page}>
      <Link to="/licenses" className={styles.backLink}>
        {'\u2190 라이선스 목록으로'}
      </Link>

      <h1 className={styles.pageTitle}>
        {isB2TestMode() ? '시험용 라이선스 상세' : '라이선스 상세'}
      </h1>

      <div className={styles.card}>
        {isB2TestMode() && <p>{B2_LICENSE_NOTICE}</p>}
        {isSalesCandidate() && <SalesRightsNotice />}
        <div className={styles.infoRow}>
          <span className={styles.infoLabel}>{'곡명'}</span>
          <span className={styles.infoValue}>{currentDetail.track.title}</span>
        </div>
        {currentDetail.track.bpm !== undefined && (
          <div className={styles.infoRow}>
            <span className={styles.infoLabel}>BPM</span>
            <span className={styles.infoValue}>{currentDetail.track.bpm}</span>
          </div>
        )}
        {currentDetail.track.tonality && (
          <div className={styles.infoRow}>
            <span className={styles.infoLabel}>Key</span>
            <span className={styles.infoValue}>{currentDetail.track.tonality}</span>
          </div>
        )}
        <div className={styles.infoRow}>
          <span className={styles.infoLabel}>{'라이선스 코드'}</span>
          <span className={styles.licenseCode}>{currentDetail.licenseCode}</span>
          {isPilotMode && (
            <button type="button" className={styles.copyBtn} onClick={copyCode}>
              코드 복사
            </button>
          )}
        </div>
        <div className={styles.infoRow}>
          <span className={styles.infoLabel}>{'발급일'}</span>
          <span className={styles.infoValue}>{formatDate(currentDetail.issuedAt)}</span>
        </div>
        <div className={styles.infoRow}>
          <span className={styles.infoLabel}>{'소유자'}</span>
          <span className={styles.infoValue}>{currentDetail.user.nickname}</span>
        </div>
      </div>
      {invalidHistory && <p role="alert">기간별 증빙을 확인할 수 없습니다.</p>}
      {isSalesCandidate() && !invalidHistory && !history?.length && (
        <p>이 코드에 연결된 이용 기간 증빙이 없습니다.</p>
      )}
      {!invalidHistory && history && history.length > 0 && (
        <section className={styles.history}>
          <h2>이용 기간별 증빙</h2>
          {isSalesCandidate() ? (
            <p>
              최초 기록된 이용 기간과 이후 권리 변경 내역입니다. 만료 후 갱신된 경우 실제 승인일부터
              표시하며 재시도 중 이용할 수 없었던 기간은 포함하지 않습니다.
            </p>
          ) : (
            <p>
              각 기간에 기록한 이용 조건입니다. 현재 이용 가능 여부는 내 구독에서 확인해 주세요.
            </p>
          )}
          {history.map((period) => (
            <details key={period.orderId} className={styles.card}>
              <summary>
                {isSalesCandidate() && '최초 기록된 이용 기간 · '}
                {period.startsOn} ~ {period.endsOn} · {period.planName}
                {isSalesCandidate() && (
                  <>
                    {period.revoked && ' · 이용권 철회됨'}
                    {period.validUntil !== period.endsOn && ` · 정정 종료일 ${period.validUntil}`}
                    {period.supersededAtKst &&
                      ` · 다른 이용권으로 교체됨 (${period.supersededAtKst.replace('T', ' ')} 한국 시각)`}
                  </>
                )}
              </summary>
              <p>기록 시각 · {period.recordedAt.replace('T', ' ')} (한국 시각)</p>
              <p>회원 유형 · {period.userType === 'BUSINESS' ? '사업자' : '개인'}</p>
              <p>당시 곡명 · {period.title}</p>
              {period.isrc && <p>ISRC · {period.isrc}</p>}
              <p>이용 범위 · {period.rightsScope}</p>
              <p>
                약관 {period.termsVersion} · 이용 범위 {period.rightsVersion}
              </p>
              <p>주문 번호 · {period.orderId}</p>
              <p>녹음물 버전 · {period.audioGeneration}</p>
              <p>SHA-256 · {period.audioSha256}</p>
            </details>
          ))}
        </section>
      )}
    </div>
  );
}
