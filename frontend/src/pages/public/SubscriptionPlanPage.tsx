import {
  annualStorefront,
  pricingStorefront,
  storefront,
  localBuyerBlocked,
  isLocalPlan,
  isLocalSubscription,
} from '@/config/storefront';
/** Screen 16-1: Subscription plan comparison */
import { useEffect, useState, useCallback, useRef } from 'react';
import { useNavigate } from 'react-router-dom';
import { fetchSubscriptionPlans, type SubscriptionPlan } from '@/api/subscriptions';
import {
  audioDownloadsPaused,
  B2_USAGE_NOTICE,
  isB2TestMode,
  isSalesCandidate,
  PILOT_GRANT_NOTICE,
} from '@/config/appMode';
import {
  fetchMySubscription,
  isNoActiveSubscriptionError,
  type MySubscription,
} from '@/api/userSubscriptions';
import {
  annualRefundNotice,
  downloadHoldNotice,
  expiryNotice,
  fullRefundNotice,
  planScope,
  renewalRetryNotice,
  renewalTermsNotice,
} from '@/utils/purchaseTerms';
import { useAuthStore } from '@/store/authStore';
import { useToastStore } from '@/store/toastStore';
import { formatDate, formatPrice } from '@/utils/format';
import type { UserType } from '@/types';
import Button from '@/components/ui/Button';
import styles from './SubscriptionPlanPage.module.css';

const PLAN_LOAD_ERROR_MESSAGE =
  '\uD50C\uB79C \uC815\uBCF4\uB97C \uBD88\uB7EC\uC624\uC9C0 \uBABB\uD588\uC2B5\uB2C8\uB2E4. \uB2E4\uC2DC \uC2DC\uB3C4\uD574\uC8FC\uC138\uC694.';
const SUBSCRIPTION_LOAD_ERROR_MESSAGE =
  '\uAD6C\uB3C5 \uC815\uBCF4\uB97C \uBD88\uB7EC\uC624\uC9C0 \uBABB\uD588\uC2B5\uB2C8\uB2E4. \uB2E4\uC2DC \uC2DC\uB3C4\uD574\uC8FC\uC138\uC694.';

/* ── Display name mapping ── */

function getDisplayName(name: string): string {
  switch (name) {
    case 'STANDARD':
      return '스탠다드';
    case 'DELUXE':
      return '\uB514\uB7ED\uC2A4';
    case 'PREMIUM':
      return '\uD504\uB9AC\uBBF8\uC5C4';
    default:
      return name;
  }
}

function getTierFeatures(plan: SubscriptionPlan) {
  return [
    plan.downloadPerDay === -1 ? '무제한 다운로드' : `일 ${plan.downloadPerDay}곡 다운로드`,
    `재생목록 ${plan.maxPlaylists}개`,
    `화이트리스트 채널 ${plan.maxWhitelistChannels}개${isSalesCandidate() ? ' (한도 예시)' : ''}`,
    '모든 장르 접근',
    isB2TestMode() ? '시험 제작·내부 확인 전용' : (planScope(plan) ?? '이용 범위 확인 필요'),
  ];
}

/* ── FAQ ── */

interface FaqItem {
  question: string;
  answer: string;
}

const salesPolicyFaq: FaqItem[] = [
  {
    question: '기업 인증은 어떻게 진행되나요?',
    answer:
      '기업용 구독을 처음 결제하려면 사업자등록증을 제출해 관리자 승인을 받아야 합니다. 인증 후에도 이용 범위는 선택한 상품에 따릅니다.',
  },
  {
    question: '플랜을 중간에 업그레이드하거나 다운그레이드할 수 있나요?',
    answer:
      '상향 변경은 차액 결제 또는 0원 변경이 확정되면 적용됩니다. 하향 변경과 결제 주기 변경은 다음 갱신 결제가 성공하면 적용됩니다.',
  },
  { question: '자동갱신을 해지하면 바로 환불되나요?', answer: renewalTermsNotice },
  { question: '이용권을 전액 환불받아도 영상을 유지할 수 있나요?', answer: fullRefundNotice },
  { question: '갱신 결제에 실패하면 어떻게 되나요?', answer: renewalRetryNotice },
  { question: '연간 구독의 중도해지 환급액은 어떻게 계산하나요?', answer: annualRefundNotice },
];

const FAQ_ITEMS: FaqItem[] = [
  {
    question:
      '\uAD6C\uB3C5 \uCDE8\uC18C \uD6C4\uC5D0\uB3C4 \uB2E4\uC6B4\uB85C\uB4DC\uD55C \uC74C\uC6D0\uC744 \uC0AC\uC6A9\uD560 \uC218 \uC788\uB098\uC694?',
    answer: expiryNotice,
  },
  {
    question:
      '\uC0C1\uC5C5 \uCC44\uB110 \uB77C\uC774\uC120\uC2A4\uB780 \uBB34\uC5C7\uC778\uAC00\uC694?',
    answer:
      '기업이나 브랜드 채널에서 사용할 수 있는 범위는 상품마다 다릅니다. 사업자 스탠다드는 자사 채널의 일반 영상에만 사용할 수 있으며 고객 납품과 광고는 제외됩니다.',
  },
  {
    question:
      '\uC77C \uB2E4\uC6B4\uB85C\uB4DC \uD69F\uC218\uB294 \uC5B8\uC81C \uCD08\uAE30\uD654\uB418\uB098\uC694?',
    answer:
      '\uC77C \uB2E4\uC6B4\uB85C\uB4DC \uD69F\uC218\uB294 \uB9E4\uC77C \uC790\uC815\uC5D0 \uC790\uB3D9 \uCD08\uAE30\uD654\uB429\uB2C8\uB2E4.',
  },
  ...salesPolicyFaq,
];

const B2_FAQ: FaqItem[] = [
  {
    question: '가오픈에서 받은 음원을 어디에 쓸 수 있나요?',
    answer: B2_USAGE_NOTICE,
  },
  {
    question: '이용 기간이 끝나면 다시 받을 수 있나요?',
    answer: '이용권이 만료되면 이전에 받은 곡도 다시 다운로드할 수 없습니다.',
  },
  {
    question: '정식 판매 시 이용 범위는 어떻게 달라지나요?',
    answer:
      '정식 판매 시 이용 범위는 회원 유형과 상품에 따라 달라집니다. 가오픈에서는 기업 인증을 받아도 모든 플랜에 같은 시험용 조건이 적용됩니다.',
  },
  {
    question: '정식 구독을 종료해도 기존 게시물은 유지할 수 있나요?',
    answer:
      '정식 이용 기간 안에 적법하게 제작하고 처음 게시한 콘텐츠만 정상 만료 후에도 원래 허용된 범위에서 유지할 수 있습니다. 만료 후 새 콘텐츠에는 사용할 수 없습니다. 이 조건은 외부 게시가 허용되지 않는 가오픈에는 적용되지 않습니다.',
  },
  {
    question: '구독하거나 플랜을 바꾸면 요금이 청구되나요?',
    answer: '가오픈의 구독·플랜 변경·자동 갱신은 모두 시험 결제입니다. 실제 청구는 없습니다.',
  },
];

function formatMonthlyFromYearly(yearly: number): string {
  return formatPrice(Math.floor(yearly / 12));
}

export default function SubscriptionPlanPage() {
  const owner = useAuthStore((s) => s.user?.id);
  return <AccountPlans key={owner} />;
}

function AccountPlans() {
  const navigate = useNavigate();
  const isAuthenticated = useAuthStore((s) => s.isAuthenticated());
  const buyerBlocked = useAuthStore(localBuyerBlocked);
  const loggedInUserType = useAuthStore((s) => s.user?.userType);

  const [plans, setPlans] = useState<SubscriptionPlan[]>([]);
  const [mySub, setMySub] = useState<MySubscription | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [isYearly, setIsYearly] = useState(true);
  const [openFaq, setOpenFaq] = useState<number>(0);
  const [viewType, setViewType] = useState<UserType>(loggedInUserType ?? 'INDIVIDUAL');
  const requestVersionRef = useRef(0);
  const requestAbortRef = useRef<AbortController | null>(null);

  const loadPlans = useCallback(
    async (userType: UserType) => {
      requestAbortRef.current?.abort();
      const controller = new AbortController();
      requestAbortRef.current = controller;
      const requestVersion = ++requestVersionRef.current;

      setLoading(true);
      setError(null);
      setMySub(null);

      try {
        const plansPromise = fetchSubscriptionPlans(userType, controller.signal).catch(
          (cause: unknown) => Promise.reject({ source: 'plans', cause }),
        );
        const subscriptionPromise = isAuthenticated
          ? fetchMySubscription(controller.signal).catch((cause: unknown) => {
              if (isNoActiveSubscriptionError(cause)) return null;
              return Promise.reject({ source: 'subscription', cause });
            })
          : Promise.resolve(null);
        const [fetched, subscription] = await Promise.all([plansPromise, subscriptionPromise]);
        if (requestVersion !== requestVersionRef.current || controller.signal.aborted) return;
        if (
          storefront &&
          subscription &&
          !isLocalSubscription(subscription, useAuthStore.getState().user?.id)
        )
          throw Object.assign(new Error(SUBSCRIPTION_LOAD_ERROR_MESSAGE), {
            source: 'subscription',
          });
        setPlans(fetched);
        setMySub(subscription);
      } catch (failure: unknown) {
        if (requestVersion !== requestVersionRef.current || controller.signal.aborted) return;
        const source = (failure as { source?: string })?.source;
        setError(
          source === 'subscription' ? SUBSCRIPTION_LOAD_ERROR_MESSAGE : PLAN_LOAD_ERROR_MESSAGE,
        );
      } finally {
        if (requestVersion === requestVersionRef.current) {
          setLoading(false);
          requestAbortRef.current = null;
        }
      }
    },
    [isAuthenticated],
  );

  useEffect(() => {
    void loadPlans(viewType);
    return () => {
      requestVersionRef.current += 1;
      requestAbortRef.current?.abort();
      requestAbortRef.current = null;
    };
  }, [viewType, loadPlans]);

  const toastShow = useToastStore((s) => s.show);
  const protectedGrant = isB2TestMode() && mySub?.pilotGrantProtected === true;

  const handleSubscribe = (plan: SubscriptionPlan) => {
    if (
      isSalesCandidate() &&
      !(storefront && !buyerBlocked && (!isYearly || annualStorefront) && isLocalPlan(plan))
    )
      return;
    if (loading || protectedGrant) return;
    if (!isAuthenticated) {
      toastShow('warning', '로그인 후 구독을 진행할 수 있습니다.');
      navigate('/login');
      return;
    }
    if (
      plan.userType !== viewType ||
      (loggedInUserType && (loggedInUserType !== viewType || loggedInUserType !== plan.userType))
    ) {
      const label = loggedInUserType === 'INDIVIDUAL' ? '개인' : '기업';
      toastShow('warning', `현재 ${label} 회원입니다. ${label} 회원용 플랜을 선택해주세요.`);
      return;
    }
    const cycle = isYearly ? 'YEARLY' : 'MONTHLY';
    const params = new URLSearchParams({
      planId: String(plan.id),
      userType: plan.userType,
      billingCycle: cycle,
    });
    if (mySub && (mySub.status === 'ACTIVE' || mySub.status === 'CANCELLED')) {
      navigate(`/subscriptions/manage?${params.toString()}`);
    } else {
      params.set('purpose', 'SUBSCRIBE');
      navigate(`/subscriptions/checkout?${params.toString()}`);
    }
  };

  const toggleFaq = (idx: number) => {
    setOpenFaq(openFaq === idx ? -1 : idx);
  };

  if (loading && plans.length === 0) {
    return (
      <div className={styles.page}>
        <div className={styles.loading} role="status">
          {'\uAD6C\uB3C5 \uD50C\uB79C\uC744 \uBD88\uB7EC\uC624\uB294 \uC911\uC785\uB2C8\uB2E4.'}
        </div>
      </div>
    );
  }

  if (error) {
    return (
      <div className={styles.page}>
        <div className={styles.error} role="alert">
          <p>{error}</p>
          <Button variant="primary" onClick={() => void loadPlans(viewType)}>
            {'\uB2E4\uC2DC \uC2DC\uB3C4'}
          </Button>
        </div>
      </div>
    );
  }

  /* Sort plans by priceMonthly for consistent ordering */
  const sortedPlans = [...plans]
    .filter((p) => p.isActive && p.userType === viewType)
    .sort((a, b) => a.priceMonthly - b.priceMonthly);

  if (!loading && sortedPlans.length === 0) {
    return (
      <div className={styles.page}>
        <div className={styles.error} role="status">
          <p>
            {
              '\uD604\uC7AC \uC120\uD0DD\uD560 \uC218 \uC788\uB294 \uAD6C\uB3C5 \uD50C\uB79C\uC774 \uC5C6\uC2B5\uB2C8\uB2E4.'
            }
          </p>
          <Button variant="primary" onClick={() => void loadPlans(viewType)}>
            {'\uB2E4\uC2DC \uC2DC\uB3C4'}
          </Button>
        </div>
      </div>
    );
  }

  /* Build dynamic compare rows */
  const compareRows: Array<{ label: string; values: string[] }> = [
    {
      label: '\uC77C \uB2E4\uC6B4\uB85C\uB4DC \uD55C\uB3C4',
      values: sortedPlans.map((p) =>
        p.downloadPerDay === -1 ? '\uBB34\uC81C\uD55C' : `${p.downloadPerDay}\uACE1`,
      ),
    },
    {
      label: '\uC7AC\uC0DD\uBAA9\uB85D',
      values: sortedPlans.map((p) => `${p.maxPlaylists}\uAC1C`),
    },
    {
      label: '\uD654\uC774\uD2B8\uB9AC\uC2A4\uD2B8 \uCC44\uB110',
      values: sortedPlans.map(
        (p) => `${p.maxWhitelistChannels}개${isSalesCandidate() ? ' (한도 예시)' : ''}`,
      ),
    },
    {
      label: '\uBAA8\uB4E0 \uC7A5\uB974 \uC811\uADFC',
      values: sortedPlans.map(() => '\u2713'),
    },
    isB2TestMode()
      ? { label: '가오픈 이용 범위', values: sortedPlans.map(() => '시험 제작·내부 확인') }
      : {
          label: '이용 범위',
          values: sortedPlans.map((p) => planScope(p) ?? '이용 범위 확인 필요'),
        },
    {
      label: isSalesCandidate() ? '자동갱신 해지' : '\uAD6C\uB3C5 \uCDE8\uC18C',
      values: sortedPlans.map((p) =>
        !isSalesCandidate()
          ? '언제든 가능'
          : pricingStorefront && p.id === 1 && p.name === 'STANDARD' && p.userType === 'INDIVIDUAL'
            ? '시험 이용권만 가능'
            : '보류 중',
      ),
    },
  ];

  return (
    <div className={styles.page}>
      {/* Hero */}
      <div className={styles.hero}>
        <h1 className={styles.heroTitle}>
          {'\uC1FC\uCE20 \uD06C\uB9AC\uC5D0\uC774\uD130\uB97C \uC704\uD55C \uD50C\uB79C'}
        </h1>
        <p className={styles.heroDesc}>
          {storefront
            ? buyerBlocked
              ? '이메일 인증을 마친 시험 구매자만 개인 스탠다드 모의 결제를 진행할 수 있습니다.'
              : annualStorefront
                ? mySub
                  ? '아래 금액은 현재 판매가입니다. 기존 이용권은 구매 당시 조건으로 만료일까지 유지됩니다.'
                  : plans.some(isLocalPlan)
                    ? '개인 스탠다드 월간 또는 연간을 선택해 모의 결제할 수 있습니다.'
                    : '현재 표시된 가격으로는 새 모의 결제를 진행할 수 없습니다.'
                : '로컬 시험에서는 개인 스탠다드 월간만 모의 결제할 수 있습니다.'
            : isSalesCandidate()
              ? '판매 준비 중입니다. 표시된 가격과 혜택은 확정 전이며 결제할 수 없습니다.'
              : protectedGrant
                ? PILOT_GRANT_NOTICE
                : isB2TestMode()
                  ? '표시된 요금으로 시험 구독을 시작할 수 있습니다. 가오픈 종료 후 시험 구독은 초기화됩니다.'
                  : '플랜별 이용 범위와 다운로드 한도를 확인해 주세요.'}
          <br />
          {isSalesCandidate()
            ? '화이트리스트 신규 등록 요청, 기업 인증 신청, 플랜·결제 주기 변경과 환불 신청은 보류 중입니다.'
            : isB2TestMode()
              ? '모든 플랜은 시험 제작·내부 확인 전용입니다.'
              : '자동갱신 해지와 환불 신청은 별도입니다.'}
        </p>
      </div>

      {/* User Type Tabs */}
      <div aria-label="구독 플랜 대상 선택" className={styles.userTypeTabs} role="group">
        <button
          className={`${styles.userTypeTab} ${viewType === 'INDIVIDUAL' ? styles.userTypeTabActive : ''}`}
          onClick={() => setViewType('INDIVIDUAL')}
          aria-pressed={viewType === 'INDIVIDUAL'}
          type="button"
        >
          {'\uAC1C\uC778'}
        </button>
        <button
          className={`${styles.userTypeTab} ${viewType === 'BUSINESS' ? styles.userTypeTabActive : ''}`}
          onClick={() => setViewType('BUSINESS')}
          aria-pressed={viewType === 'BUSINESS'}
          type="button"
        >
          {'\uAE30\uC5C5'}
        </button>
      </div>

      {loading && (
        <div className={styles.loading} role="status">
          {'\uAD6C\uB3C5 \uD50C\uB79C\uC744 \uBD88\uB7EC\uC624\uB294 \uC911\uC785\uB2C8\uB2E4.'}
        </div>
      )}

      {/* Billing Toggle */}
      <div className={styles.billingToggle}>
        <span className={`${styles.toggleLabel} ${!isYearly ? styles.toggleOn : ''}`}>
          {'\uC6D4\uAC04 \uACB0\uC81C'}
        </span>
        <button
          className={styles.toggleTrack}
          onClick={() => setIsYearly(!isYearly)}
          aria-label={isYearly ? '연간 결제 선택됨' : '월간 결제 선택됨'}
          aria-pressed={isYearly}
          type="button"
        >
          <span className={styles.toggleThumb} style={{ [isYearly ? 'right' : 'left']: 3 }} />
        </button>
        <span className={`${styles.toggleLabel} ${isYearly ? styles.toggleOn : ''}`}>
          {'\uC5F0\uAC04 \uACB0\uC81C'}
        </span>
        {isB2TestMode() && isYearly && (
          <span className={styles.badgeSave}>{'2\uAC1C\uC6D4 \uBB34\uB8CC'}</span>
        )}
      </div>

      {/* Current subscription banner */}
      {mySub && (mySub.status === 'ACTIVE' || mySub.status === 'CANCELLED') && (
        <div className={styles.currentSubBanner}>
          {'\uD604\uC7AC '}
          <strong>{getDisplayName(mySub.subscription.name)}</strong>
          {protectedGrant
            ? ` 지인 시험 이용권 · 만료일 ${formatDate(mySub.expiresAt)}`
            : annualStorefront && mySub.status === 'CANCELLED'
              ? ` 자동 갱신 해지 · 만료일 ${mySub.expiresAt.replace(/-/g, '.')}까지 이용 가능`
              : ' 플랜을 구독 중입니다.'}
          <button className={styles.manageLink} onClick={() => navigate('/subscriptions/manage')}>
            {'\uAD6C\uB3C5 \uAD00\uB9AC \u2192'}
          </button>
        </div>
      )}

      {audioDownloadsPaused() && (
        <p className={styles.currentSubBanner} role="note">
          {downloadHoldNotice}
        </p>
      )}

      {/* Plan Cards */}
      <div className={styles.plans}>
        {sortedPlans.map((plan) => {
          const held =
            isSalesCandidate() &&
            !(storefront && !buyerBlocked && (!isYearly || annualStorefront) && isLocalPlan(plan));
          const isMiddle = plan.name === 'DELUXE';
          const features = getTierFeatures(plan);
          const isCurrentPlan =
            (mySub?.status === 'ACTIVE' || mySub?.status === 'CANCELLED') &&
            mySub.subscription.id === plan.id;

          const cardClass = [
            styles.planCard,
            isMiddle ? styles.popular : '',
            isCurrentPlan ? styles.currentPlan : '',
          ]
            .filter(Boolean)
            .join(' ');

          const price = isYearly
            ? formatMonthlyFromYearly(plan.priceYearly)
            : formatPrice(plan.priceMonthly);

          const yearlyTotal = formatPrice(plan.priceYearly);

          return (
            <div key={plan.id} className={cardClass}>
              {isCurrentPlan && (
                <div className={styles.currentBadge}>{'\uD604\uC7AC \uAD6C\uB3C5 \uC911'}</div>
              )}
              {!isCurrentPlan && isMiddle && (
                <div className={styles.popularBadge}>
                  {'\uAC00\uC7A5 \uC778\uAE30 \uC788\uC5B4\uC694'}
                </div>
              )}
              <div
                className={styles.planName}
                style={isMiddle ? { color: 'var(--accent)' } : undefined}
              >
                {getDisplayName(plan.name)}
              </div>
              <div className={styles.planPrice}>
                <span className={styles.priceNum}>{price}</span>
                <span className={styles.pricePeriod}>
                  {isYearly && !isB2TestMode() ? '월 환산액' : '/ 월'}
                </span>
              </div>
              {isYearly && (
                <div className={styles.priceAnnual}>
                  {'\uC5F0\uAC04 \uACB0\uC81C \uC2DC '}
                  <span>
                    {yearlyTotal}
                    {isB2TestMode()
                      ? ` (${formatMonthlyFromYearly(plan.priceYearly)}/월)`
                      : ` · 월 정상가 ${formatPrice(plan.priceMonthly)}`}
                  </span>
                </div>
              )}
              <hr
                className={styles.divider}
                style={isMiddle ? { borderColor: 'var(--accent-border)' } : undefined}
              />
              <ul className={styles.features}>
                {features.map((feature) => (
                  <li key={feature}>
                    <span className={styles.check}>✓</span>
                    {feature}
                  </li>
                ))}
              </ul>
              <button
                className={`${styles.btnPlan} ${isCurrentPlan ? styles.btnCurrent : isMiddle ? styles.btnFill : styles.btnGhost}`}
                onClick={() => handleSubscribe(plan)}
                disabled={held || loading || isCurrentPlan || protectedGrant}
              >
                {annualStorefront && isCurrentPlan
                  ? '현재 플랜'
                  : held
                    ? '판매 준비 중'
                    : isCurrentPlan
                      ? '현재 플랜'
                      : protectedGrant
                        ? '이용권 만료 후 신청 가능'
                        : isMiddle
                          ? '지금 시작하기'
                          : '시작하기'}
              </button>
            </div>
          );
        })}
      </div>

      {/* Compare Table */}
      <section className={styles.compareSection}>
        <h2 className={styles.compareTitle}>{'\uD50C\uB79C \uC0C1\uC138 \uBE44\uAD50'}</h2>
        <div className={styles.compareWrap}>
          <table className={styles.compareTable}>
            <thead>
              <tr>
                <th style={{ width: '36%' }}>{'\uAE30\uB2A5'}</th>
                {sortedPlans.map((p, i) => (
                  <th key={p.id} className={i === 1 ? styles.hl : undefined}>
                    {getDisplayName(p.name)}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {compareRows.map((row) => (
                <tr key={row.label}>
                  <td>{row.label}</td>
                  {row.values.map((val, i) => (
                    <td key={i} className={i === 1 ? styles.hl : undefined}>
                      {val}
                    </td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>

      {/* FAQ */}
      <section className={styles.faqSection}>
        <h2 className={styles.faqTitle}>{'\uC790\uC8FC \uBB3B\uB294 \uC9C8\uBB38'}</h2>
        {(isSalesCandidate()
          ? [
              {
                question: '지금 결제하거나 음원을 다운로드할 수 있나요?',
                answer: pricingStorefront
                  ? '합성 음원으로 모의 결제와 다운로드를 시험합니다. 해당 시험 이용권의 자동갱신 해지와 재개는 조건에 따라 내 구독에서 가능합니다.'
                  : storefront
                    ? '합성 음원으로만 모의 결제와 다운로드를 시험합니다.'
                    : '현재 결제와 다운로드는 중단되어 있습니다. 판매 시작 전에 요금과 이용 범위를 안내합니다.',
              },
              { question: '정식 구독이 만료되면 기존 영상은 어떻게 되나요?', answer: expiryNotice },
              ...salesPolicyFaq.map((item) => ({
                ...item,
                answer: `정식 판매 기준입니다. ${item.answer}`,
              })),
            ]
          : isB2TestMode()
            ? B2_FAQ
            : FAQ_ITEMS
        ).map((item, idx) => (
          <div
            key={item.question}
            className={`${styles.faqItem} ${openFaq === idx ? styles.faqOpen : ''}`}
          >
            <button className={styles.faqQ} onClick={() => toggleFaq(idx)}>
              {item.question}
              <span className={styles.faqIcon}>+</span>
            </button>
            {openFaq === idx && <div className={styles.faqA}>{item.answer}</div>}
          </div>
        ))}
      </section>
    </div>
  );
}
