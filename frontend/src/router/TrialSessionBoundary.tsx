import { useEffect, useState } from 'react';
import { Outlet, useNavigate } from 'react-router-dom';
import Button from '@/components/ui/Button';
import TrialConsent from '@/pages/auth/TrialConsent';
import styles from '@/pages/auth/SignupPage.module.css';
import {
  getAuthSessionGeneration,
  isAuthSessionCurrent,
  UNCONFIRMED_LOGOUT_WARNING,
  useAuthStore,
} from '@/store/authStore';
import { useToastStore } from '@/store/toastStore';
import { safeStorage } from '@/utils/safeStorage';

export default function TrialSessionBoundary() {
  const authenticated = useAuthStore((state) => !!state.accessToken);
  const status = useAuthStore((state) => state.trialStatus);
  const generation = useAuthStore(() => getAuthSessionGeneration());
  useEffect(() => {
    function syncSession(event: StorageEvent) {
      if (
        (event.key === null || event.key === 'accessToken') &&
        safeStorage.getItem('accessToken') !== useAuthStore.getState().accessToken
      ) {
        // A different tab now owns this session. Never reopen an in-flight order callback.
        window.location.replace('/tracks');
      }
    }
    window.addEventListener('storage', syncSession);
    return () => window.removeEventListener('storage', syncSession);
  }, []);
  if (!authenticated || status === 'accepted') return <Outlet />;
  if (status === 'required') return <TrialConsent key={generation} />;
  return <RestoreTrial key={generation} />;
}

function RestoreTrial() {
  const navigate = useNavigate();
  const [attempt, setAttempt] = useState(0);
  const [error, setError] = useState(false);
  const [leaving, setLeaving] = useState(false);
  useEffect(() => {
    const generation = getAuthSessionGeneration();
    let active = true;
    async function restore() {
      try {
        const me = await useAuthStore.getState().refreshCurrentUser();
        if (!active || !isAuthSessionCurrent(generation)) return;
        if (me.trialConsentRequired === false) {
          useAuthStore.setState({ trialStatus: 'accepted' });
        } else if (me.trialConsentRequired === true && me.role === 'USER') {
          useAuthStore.getState().requireTrialConsent();
        } else {
          setError(true);
        }
      } catch {
        if (active && isAuthSessionCurrent(generation)) setError(true);
      }
    }
    void restore();
    return () => {
      active = false;
    };
  }, [attempt]);

  async function leave() {
    const generation = getAuthSessionGeneration();
    setLeaving(true);
    await navigate('/tracks', { replace: true });
    if (!isAuthSessionCurrent(generation)) return;
    const result = await useAuthStore.getState().logout();
    if (!result.serverConfirmed)
      useToastStore.getState().show('warning', UNCONFIRMED_LOGOUT_WARNING);
  }

  return (
    <main className={styles.page}>
      <div className={styles.card}>
        {error ? (
          <div className={styles.form}>
            <p role="alert">가오픈 이용 상태를 확인할 수 없습니다.</p>
            <Button
              disabled={leaving}
              onClick={() => {
                setError(false);
                setAttempt(attempt + 1);
              }}
            >
              다시 시도
            </Button>
            <Button variant="outline" loading={leaving} onClick={leave}>
              로그아웃하고 공개 음원 듣기
            </Button>
          </div>
        ) : (
          <p role="status">가오픈 이용 상태를 확인하고 있습니다.</p>
        )}
      </div>
    </main>
  );
}
