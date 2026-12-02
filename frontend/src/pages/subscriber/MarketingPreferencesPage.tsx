import { useEffect, useState } from 'react';
import { getMarketing, setMarketing, type Preference } from '@/api/mailCampaigns';
import styles from '@/pages/admin/NoticeCreatePage.module.css';

export default function MarketingPreferencesPage() {
  const [preference, setPreference] = useState<Preference | null>(null);
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState('');
  useEffect(() => {
    const controller = new AbortController();
    getMarketing(controller.signal)
      .then(setPreference)
      .catch(() => {
        if (!controller.signal.aborted) setMessage('광고 수신 설정을 불러오지 못했습니다.');
      });
    return () => controller.abort();
  }, []);

  async function change(allow: boolean) {
    setBusy(true);
    try {
      setPreference(await setMarketing(allow, allow ? preference?.policy?.version : undefined));
      setMessage(allow ? '광고 이메일 수신에 동의했습니다.' : '광고 이메일 수신을 철회했습니다.');
    } catch {
      setMessage('저장 결과를 확인하지 못했습니다. 현재 설정을 다시 확인해 주세요.');
    } finally {
      setBusy(false);
    }
  }
  return (
    <main className={styles.page}>
      <h1 className={styles.title}>광고 이메일 수신 설정</h1>
      {preference && (
        <>
          <p>현재 상태 · {preference.allowed ? '수신 동의' : '수신 안 함'}</p>
          {preference.policy && <p style={{ whiteSpace: 'pre-wrap' }}>{preference.policy.text}</p>}
          {preference.allowed ? (
            <button type="button" disabled={busy} onClick={() => change(false)}>
              수신 동의 철회
            </button>
          ) : (
            preference.policy && (
              <button type="button" disabled={busy} onClick={() => change(true)}>
                위 내용에 동의하고 광고 이메일 받기
              </button>
            )
          )}
        </>
      )}
      <p role="status">{message}</p>
    </main>
  );
}
