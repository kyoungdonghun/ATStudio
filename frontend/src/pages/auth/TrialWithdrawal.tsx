import { type FormEvent, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { withdrawTrial } from '@/api/auth';
import { getApiErrorCode } from '@/api/client';
import { removeWithdrawnPilotSessions } from '@/store/pilotSession';
import { getAuthSessionGeneration, isAuthSessionCurrent, useAuthStore } from '@/store/authStore';
import { useToastStore } from '@/store/toastStore';
import Button from '@/components/ui/Button';
import styles from './SignupPage.module.css';

export default function TrialWithdrawal({
  onBusy,
  disabled,
}: {
  onBusy?: (busy: boolean) => void;
  disabled?: boolean;
}) {
  const navigate = useNavigate();
  const [confirmed, setConfirmed] = useState(false);
  const [password, setPassword] = useState('');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  async function submit(event: FormEvent) {
    event.preventDefault();
    if (disabled || busy || !confirmed || !password) return;
    const generation = getAuthSessionGeneration();
    const user = useAuthStore.getState().user;
    if (!isAuthSessionCurrent(generation) || user?.role !== 'USER') return;
    setBusy(true);
    onBusy?.(true);
    setError('');
    setPassword('');
    setConfirmed(false);
    try {
      await withdrawTrial(password);
      removeWithdrawnPilotSessions(user.id);
      if (!isAuthSessionCurrent(generation)) return;
      useAuthStore.getState().clearSession();
      useToastStore.getState().show('success', '가오픈 회원 탈퇴가 완료되었습니다.');
      void navigate('/tracks', { replace: true });
    } catch (err) {
      const code = await getApiErrorCode(err);
      if (code === 'TRIAL_ERASURE_PENDING') removeWithdrawnPilotSessions(user.id);
      if (isAuthSessionCurrent(generation)) {
        if (code === 'TRIAL_ERASURE_PENDING') {
          useAuthStore.getState().clearSession();
          useToastStore
            .getState()
            .show('warning', '계정 이용은 중지되었습니다. 남은 정보의 파기를 확인하고 있습니다.');
          void navigate('/tracks', { replace: true });
          return;
        }
        setError('탈퇴 완료를 확인하지 못했습니다. 현재 비밀번호와 계정 상태를 확인해 주세요.');
      }
    } finally {
      setBusy(false);
      onBusy?.(false);
    }
  }

  return (
    <details
      className={styles.policyText}
      onToggle={(event) => {
        if (!event.currentTarget.open) {
          setPassword('');
          setConfirmed(false);
          setError('');
        }
      }}
    >
      <summary>가오픈 회원 탈퇴</summary>
      <form className={styles.form} onSubmit={submit}>
        <p>탈퇴하면 시험 계정과 이용권, 다운로드 기록, 체험용 라이선스를 복구할 수 없습니다.</p>
        <label className={styles.fieldGroup}>
          현재 비밀번호
          <input
            className={styles.input}
            type="password"
            autoComplete="current-password"
            disabled={disabled || busy}
            value={password}
            onChange={(event) => setPassword(event.target.value)}
            required
          />
        </label>
        <label className={styles.consentOption}>
          <input
            type="checkbox"
            disabled={disabled || busy}
            checked={confirmed}
            onChange={(event) => setConfirmed(event.target.checked)}
            required
          />
          가오픈 회원 탈퇴와 시험 정보 삭제를 확인했습니다.
        </label>
        {error && (
          <p role="alert" className={styles.errorText}>
            {error}
          </p>
        )}
        <Button
          type="submit"
          variant="danger"
          loading={busy}
          disabled={disabled || !password || !confirmed}
        >
          탈퇴 확정
        </Button>
      </form>
    </details>
  );
}
