import { useEffect, useLayoutEffect, useState } from 'react';
import { Link, useLocation } from 'react-router-dom';
import { fetchMe } from '@/api/auth';
import { getAuthSessionGeneration, isAuthSessionCurrent, useAuthStore } from '@/store/authStore';
import SubscriptionPaymentPage from '@/pages/subscriber/SubscriptionPaymentPage';
import { pcCheckout, pcMember, pcNotice } from './pcTest';
import styles from '../pages/auth/SignupPage.module.css';

export function Home() {
  const member = useAuthStore((s) => !!s.accessToken && pcMember(s.user));
  return (
    <main className={styles.page}>
      <section className={styles.card}>
        <h1 className={styles.title}>AT.M 결제 시험</h1>
        <p className={styles.subtitle}>{pcNotice}</p>
        <div className={styles.links}>
          {member ? (
            <Link className={styles.link} to={pcCheckout}>
              개인 STANDARD 월 9,900원 시험
            </Link>
          ) : (
            <>
              <Link className={styles.link} to="/signup">
                회원가입
              </Link>
              <Link className={styles.link} to="/login">
                로그인
              </Link>
            </>
          )}
        </div>
      </section>
    </main>
  );
}

export function Checkout() {
  const location = useLocation();
  const session = useAuthStore(() => getAuthSessionGeneration());
  const member = useAuthStore((s) => !!s.accessToken && pcMember(s.user));
  const [verified, setVerified] = useState<number | null>(null);
  useLayoutEffect(() => {
    // Strip provider secrets immediately. React Router retains the original in-memory location.
    if (location.pathname !== '/subscriptions/checkout' && location.search)
      history.replaceState(history.state, '', location.pathname);
  }, [location.pathname, location.search]);
  useEffect(() => {
    if (!member) return;
    let active = true;
    void fetchMe()
      .then((me) => {
        if (active && isAuthSessionCurrent(session) && pcMember(me)) setVerified(session);
      })
      .catch(() => {
        if (active) setVerified(-1);
      });
    return () => {
      active = false;
    };
  }, [member, session]);
  if (!member || verified === -1) return <p role="alert">지정된 시험 계정으로 로그인해 주세요.</p>;
  return verified === session ? (
    <SubscriptionPaymentPage />
  ) : (
    <p role="status">시험 계정을 확인하고 있습니다.</p>
  );
}
