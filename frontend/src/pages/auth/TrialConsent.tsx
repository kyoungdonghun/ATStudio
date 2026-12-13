import { type FormEvent, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { acceptTrialConsent, type SignupPolicy } from '@/api/auth';
import { getApiErrorCode } from '@/api/client';
import Button from '@/components/ui/Button';
import { B2_RETENTION_NOTICE, B2_USAGE_NOTICE } from '@/config/appMode';
import TrialPolicyLinks from '@/components/TrialPolicyLinks';
import { usePublicCapabilities } from '@/hooks/usePublicCapabilities';
import {
  getAuthSessionGeneration,
  isAuthSessionCurrent,
  UNCONFIRMED_LOGOUT_WARNING,
  useAuthStore,
} from '@/store/authStore';
import { useToastStore } from '@/store/toastStore';
import TrialWithdrawal from './TrialWithdrawal';
import styles from './SignupPage.module.css';

function Policy({ title, policy }: { title: string; policy: SignupPolicy }) {
  return (
    <details className={styles.policyText}>
      <summary>
        {title} 원문 ({policy.version.split('@')[0]})
      </summary>
      <p>{policy.text}</p>
    </details>
  );
}

const unchecked = {
  ageConfirmed: false,
  termsAgreed: false,
  privacyAgreed: false,
  marketingAgreed: false,
};

export default function TrialConsent() {
  const navigate = useNavigate();
  const { capabilities, loading, retry } = usePublicCapabilities();
  const policies = capabilities?.signupPolicies;
  const ready =
    policies &&
    [policies.terms, policies.privacy, policies.marketing].every(
      (policy) => policy?.version?.trim() && policy?.text?.trim(),
    );
  const [choices, setChoices] = useState(unchecked);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const required = choices.ageConfirmed && choices.termsAgreed && choices.privacyAgreed;

  function choice(key: keyof typeof choices, label: string) {
    return (
      <label className={styles.consentOption}>
        <input
          type="checkbox"
          checked={choices[key]}
          required={key !== 'marketingAgreed'}
          onChange={(event) => setChoices({ ...choices, [key]: event.target.checked })}
        />
        {label}
      </label>
    );
  }

  async function leave(destination: string) {
    const generation = getAuthSessionGeneration();
    if (busy || !isAuthSessionCurrent(generation)) return;
    setBusy(true);
    await navigate(destination, { replace: true });
    if (!isAuthSessionCurrent(generation)) return;
    const result = await useAuthStore.getState().logout();
    if (!result.serverConfirmed)
      useToastStore.getState().show('warning', UNCONFIRMED_LOGOUT_WARNING);
  }

  async function submit(event: FormEvent) {
    event.preventDefault();
    const generation = getAuthSessionGeneration();
    if (busy || !ready || !policies || !required) return;
    if (!isAuthSessionCurrent(generation)) {
      setError('다른 창의 로그인 상태가 바뀌었습니다. 새로고침해 주세요.');
      return;
    }
    setError('');
    setBusy(true);
    try {
      const me = await acceptTrialConsent({
        ...choices,
        termsVersion: policies.terms.version,
        privacyVersion: policies.privacy.version,
        ...(choices.marketingAgreed && { marketingVersion: policies.marketing.version }),
      });
      if (!isAuthSessionCurrent(generation)) return;
      if (
        me.id !== useAuthStore.getState().user?.id ||
        me.role !== 'USER' ||
        me.trialConsentRequired !== false
      ) {
        throw new Error('Invalid trial acceptance response');
      }
      // Replace any suspended payment callback before mounting member routes again.
      await navigate('/tracks', { replace: true });
      if (!isAuthSessionCurrent(generation)) return;
      if (!useAuthStore.getState().updateUser(me)) throw new Error('Could not update session');
      useAuthStore.setState({ trialStatus: 'accepted' });
    } catch (err) {
      const code = await getApiErrorCode(err);
      if (!isAuthSessionCurrent(generation)) return;
      if (code === 'CONSENT_VERSION_CHANGED') {
        setChoices(unchecked);
        setError('이용 조건이 변경되었습니다. 새 원문을 확인하고 다시 선택해 주세요.');
        await retry();
      } else {
        setError('동의 결과를 확인할 수 없습니다. 새로고침해 이용 상태를 확인해 주세요.');
      }
    } finally {
      setBusy(false);
    }
  }

  return (
    <main className={styles.page}>
      <div className={styles.card}>
        <h1 className={styles.title}>가오픈 이용 조건 확인</h1>
        <p className={styles.subtitle}>기존 이용권의 만료일과 사용 횟수는 그대로 유지됩니다.</p>
        <div className={styles.form}>
          <div className={styles.noticeText}>
            <p>{B2_USAGE_NOTICE}</p>
            <p>{B2_RETENTION_NOTICE}</p>
            <TrialPolicyLinks label="재동의 전 정책 및 사업자 정보" />
          </div>
          {loading ? (
            <p role="status">이용 조건을 불러오고 있습니다.</p>
          ) : ready && policies ? (
            <form className={styles.form} onSubmit={submit}>
              <fieldset disabled={busy} className={styles.consentGroup}>
                <legend className={styles.consentLegend}>필수 확인</legend>
                {choice('ageConfirmed', '만 14세 이상입니다 (필수)')}
                <Policy title="이용약관" policy={policies.terms} />
                {choice('termsAgreed', '이용약관 동의 (필수)')}
                <Policy title="개인정보 수집·이용 동의" policy={policies.privacy} />
                {choice('privacyAgreed', '개인정보 수집·이용 동의 (필수)')}
              </fieldset>
              <fieldset disabled={busy} className={styles.consentGroup}>
                <legend className={styles.consentLegend}>선택 사항</legend>
                <Policy title="마케팅 정보 수신" policy={policies.marketing} />
                {choice('marketingAgreed', '마케팅 정보 수신 동의 (선택)')}
                <p className={styles.label}>
                  선택하지 않아도 이용할 수 있습니다. 선택하지 않고 저장하면 기존 수신 동의도
                  철회됩니다.
                </p>
              </fieldset>
              <Button type="submit" disabled={!required || busy}>
                동의하고 계속하기
              </Button>
            </form>
          ) : (
            <>
              <p role="alert">이용 조건 원문을 불러오지 못했습니다.</p>
              <Button disabled={busy} onClick={retry}>
                다시 시도
              </Button>
            </>
          )}
          {error && (
            <p className={styles.errorText} role="alert">
              {error}
            </p>
          )}
          <Button variant="outline" disabled={busy} onClick={() => leave('/tracks')}>
            동의하지 않고 로그아웃 후 공개 음원 듣기
          </Button>
          <Button variant="ghost" disabled={busy} onClick={() => leave('/login')}>
            로그아웃
          </Button>
          <TrialWithdrawal disabled={busy} onBusy={setBusy} />
        </div>
      </div>
    </main>
  );
}
