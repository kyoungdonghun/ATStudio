import { storefront } from '@/config/storefront';
import { pcTest } from '@/salesRelease/pcTest';
import { useEffect, useRef, useState } from 'react';
import { Link, useLocation, useSearchParams } from 'react-router-dom';
import { resendVerification, verifyEmail } from '@/api/auth';
import { getEmailVerificationErrorMessage } from '@/api/authError';
import styles from './EmailVerifyPage.module.css';

interface EmailVerificationNavigationState {
  source?: string;
}

function isUnverifiedLoginNavigationState(state: unknown): boolean {
  return (
    typeof state === 'object' &&
    state !== null &&
    (state as EmailVerificationNavigationState).source === 'unverified-login'
  );
}

function ResendForm() {
  const [email, setEmail] = useState('');
  const [pending, setPending] = useState(false);
  const [message, setMessage] = useState('');

  return (
    <form
      className={styles.form}
      onSubmit={async (event) => {
        event.preventDefault();
        if (pending) return;
        setPending(true);
        setMessage('');
        try {
          await resendVerification(email.trim());
          setMessage(
            '인증 대기 중인 계정이면 메일을 받을 수 있습니다. 최근 요청했다면 1분 후 다시 시도해 주세요.',
          );
        } catch {
          setMessage('지금은 요청을 처리할 수 없습니다. 잠시 후 다시 시도해 주세요.');
        } finally {
          setPending(false);
        }
      }}
    >
      <label htmlFor="resend-email">가입한 이메일</label>
      <input
        className={styles.input}
        id="resend-email"
        type="email"
        autoComplete="email"
        required
        maxLength={254}
        value={email}
        onChange={(event) => setEmail(event.target.value)}
      />
      <button className={styles.link} type="submit" disabled={pending}>
        인증 메일 다시 요청
      </button>
      <span role="status">{message}</span>
    </form>
  );
}

export default function EmailVerifyPage() {
  const restricted = storefront || pcTest;
  const location = useLocation();
  const [searchParams] = useSearchParams();
  const rawToken = searchParams.get('token');
  const token =
    restricted &&
    (location.hash ||
      location.search !== '?token=' + rawToken ||
      !/^[a-f0-9]{8}-[a-f0-9]{4}-4[a-f0-9]{3}-[89ab][a-f0-9]{3}-[a-f0-9]{12}$/.test(rawToken ?? ''))
      ? null
      : rawToken;
  const fromUnverifiedLogin = isUnverifiedLoginNavigationState(location.state);

  const [status, setStatus] = useState<'loading' | 'success' | 'error' | 'no-token'>(
    token ? 'loading' : 'no-token',
  );
  const [errorMessage, setErrorMessage] = useState('');
  const [requested, setRequested] = useState(!restricted);
  useEffect(() => {
    if (restricted && (location.search || location.hash))
      history.replaceState(history.state, '', '/email-verify');
  }, [location.search, location.hash, restricted]);
  const verificationStartedRef = useRef(false);

  useEffect(() => {
    if (!requested || !token || verificationStartedRef.current) return;

    verificationStartedRef.current = true;
    verifyEmail(token)
      .then(() => setStatus('success'))
      .catch((verificationError: unknown) => {
        setStatus('error');
        setErrorMessage(getEmailVerificationErrorMessage(verificationError));
      });
  }, [token, requested]);
  if (token && !requested)
    return (
      <div className={styles.page}>
        <div className={styles.card}>
          <h1 className={styles.title}>이메일 인증</h1>
          <button type="button" className={styles.link} onClick={() => setRequested(true)}>
            메일 인증
          </button>
        </div>
      </div>
    );

  if (status === 'loading') {
    return (
      <div className={styles.page}>
        <div className={styles.card}>
          <div className={styles.icon} aria-hidden="true">
            &#9993;
          </div>
          <h1 className={styles.title}>이메일 인증 중...</h1>
          <p className={styles.description}>잠시만 기다려주세요.</p>
        </div>
      </div>
    );
  }

  if (status === 'success') {
    return (
      <div className={styles.page}>
        <div className={styles.card}>
          <div className={styles.icon} aria-hidden="true">
            &#10003;
          </div>
          <h1 className={styles.title}>인증 완료</h1>
          <p className={styles.successText}>이메일 인증이 완료되었습니다.</p>
          <div className={styles.links}>
            <Link to="/login" className={styles.link}>
              로그인하러 가기
            </Link>
          </div>
        </div>
      </div>
    );
  }

  if (status === 'error') {
    return (
      <div className={styles.page}>
        <div className={styles.card}>
          <div className={styles.icon} aria-hidden="true">
            &#10007;
          </div>
          <h1 className={styles.title}>인증 실패</h1>
          <p className={styles.errorText}>{errorMessage}</p>
          {!restricted && <ResendForm />}
          <div className={styles.links}>
            <Link to="/login" className={styles.link}>
              로그인으로 돌아가기
            </Link>
          </div>
        </div>
      </div>
    );
  }

  // no-token
  return (
    <div className={styles.page}>
      <div className={styles.card}>
        <div className={styles.icon} aria-hidden="true">
          &#9993;
        </div>
        <h1 className={styles.title}>이메일 인증</h1>
        <p className={styles.description}>
          {fromUnverifiedLogin
            ? '이메일 인증을 완료한 후 로그인할 수 있습니다. 가입할 때 받은 이메일의 인증 링크를 클릭해주세요.'
            : '이메일에서 인증 링크를 클릭해주세요.'}
        </p>
        {!restricted && <ResendForm />}
        <div className={styles.links}>
          <Link to="/login" className={styles.link}>
            로그인으로 돌아가기
          </Link>
        </div>
      </div>
    </div>
  );
}
