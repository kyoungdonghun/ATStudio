/** Screen K-10: Site settings (admin) */
import { useCallback, useEffect, useRef, useState } from 'react';
import { isB2TestMode, isSalesCandidate } from '@/config/appMode';
import { getSetting, updateSetting } from '@/api/settings';
import { useToastStore } from '@/store/toastStore';
import Button from '@/components/ui/Button';
import styles from './SiteSettingsPage.module.css';

const SETTING_KEY = 'COMPANY_CERT_GUIDE';

export default function SiteSettingsPage() {
  const [value, setValue] = useState('');
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const savePendingRef = useRef(false);
  const showToast = useToastStore((s) => s.show);

  const loadSetting = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const text = await getSetting(SETTING_KEY);
      setValue(text);
    } catch {
      setError('설정을 불러오는 데 실패했습니다.');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadSetting();
  }, [loadSetting]);

  async function handleSave() {
    if (isSalesCandidate()) return;
    if (savePendingRef.current) return;
    const submittedValue = value;
    let updateCompleted = false;
    savePendingRef.current = true;
    setSaving(true);
    try {
      await updateSetting(SETTING_KEY, submittedValue);
      updateCompleted = true;
      const canonicalValue = await getSetting(SETTING_KEY);
      setValue(canonicalValue);
      showToast('success', '설정이 저장되었습니다.');
    } catch {
      showToast(
        'error',
        updateCompleted
          ? '저장 결과를 확인하지 못했습니다. 초기화로 최신 값을 확인해 주세요.'
          : '설정 저장에 실패했습니다.',
      );
    } finally {
      savePendingRef.current = false;
      setSaving(false);
    }
  }

  if (loading) {
    return (
      <div className={styles.page}>
        <div className={styles.loading}>{'Loading...'}</div>
      </div>
    );
  }

  if (error) {
    return (
      <div className={styles.page}>
        <div className={styles.error}>{error}</div>
      </div>
    );
  }

  return (
    <div className={styles.page}>
      <div className={styles.pageHeader}>
        <h1 className={styles.title}>{'사이트 설정'}</h1>
      </div>

      <div className={styles.card}>
        <h2 className={styles.cardTitle}>{'기업 인증 가이드'}</h2>
        <p className={styles.cardDesc}>
          {isSalesCandidate()
            ? '판매 시험에서는 기업 인증 가이드를 조회만 할 수 있습니다.'
            : isB2TestMode()
              ? '가오픈 신청 화면에는 모의 서류 전용 안내만 표시됩니다. 아래에 저장한 문구는 정식 운영용입니다.'
              : '기업 인증 신청 페이지에 표시되는 안내 문구입니다. 줄바꿈으로 항목을 구분합니다.'}
        </p>
        <textarea
          className={styles.textarea}
          value={value}
          disabled={saving}
          readOnly={isSalesCandidate()}
          onChange={(e) => setValue(e.target.value)}
          placeholder={'예: 필요 서류 안내\n1. 사업자등록증 사본\n2. 법인인감증명서'}
        />
        <div className={styles.actions}>
          <Button variant="ghost" onClick={loadSetting} disabled={saving}>
            {isSalesCandidate() ? '다시 불러오기' : '초기화'}
          </Button>
          <Button disabled={isSalesCandidate()} onClick={handleSave} loading={saving}>
            {'저장'}
          </Button>
        </div>
      </div>
    </div>
  );
}
