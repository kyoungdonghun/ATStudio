import { useEffect, useState } from 'react';
import { unsubscribe } from '@/api/mailCampaigns';
import styles from '@/pages/admin/NoticeCreatePage.module.css';

export default function MarketingUnsubscribePage() {
  const [token] = useState(
    () => new URLSearchParams(window.location.hash.slice(1)).get('token') ?? '',
  );
  const [state, setState] = useState<'idle' | 'busy' | 'done' | 'error'>('idle');
  useEffect(() => {
    if (window.location.hash) {
      window.history.replaceState(
        window.history.state,
        '',
        window.location.pathname + window.location.search,
      );
    }
  }, []);
  async function submit() {
    setState('busy');
    try {
      await unsubscribe(token);
      setState('done');
    } catch {
      setState('error');
    }
  }
  return (
    <main className={styles.page}>
      <h1 className={styles.title}>광고 이메일 무료 수신거부</h1>
      {!/^[A-Za-z0-9_-]{43}$/.test(token) ? (
        <p>광고 이메일에 있는 수신거부 링크를 열어 주세요.</p>
      ) : state === 'done' ? (
        <p role="status">광고 이메일 수신거부를 처리했습니다.</p>
      ) : (
        <>
          <p>
            수신거부하면 이 이메일 주소로 행사와 신곡 홍보를 보내지 않습니다. 결제 및 정책 안내는
            계속 받을 수 있습니다.
          </p>
          <button type="button" onClick={submit} disabled={state === 'busy'}>
            무료 수신거부
          </button>
          {state === 'error' && (
            <p role="alert">처리 결과를 확인하지 못했습니다. 이메일 링크를 확인해 주세요.</p>
          )}
        </>
      )}
    </main>
  );
}
