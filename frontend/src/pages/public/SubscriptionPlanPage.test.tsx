import { act, fireEvent, render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import SubscriptionPlanPage from '@/pages/public/SubscriptionPlanPage';

const navigateMock = vi.hoisted(() => vi.fn());
const toastShowMock = vi.hoisted(() => vi.fn());
const fetchSubscriptionPlansMock = vi.hoisted(() => vi.fn());
const fetchMySubscriptionMock = vi.hoisted(() => vi.fn());

const authState: {
  user: { id: number; userType: 'INDIVIDUAL' | 'BUSINESS' };
  isAuthenticated: () => boolean;
} = {
  user: {
    id: 1,
    userType: 'INDIVIDUAL',
  },
  isAuthenticated: () => true,
};

vi.mock('react-router-dom', async () => {
  const actual = await vi.importActual<typeof import('react-router-dom')>('react-router-dom');
  return {
    ...actual,
    useNavigate: () => navigateMock,
  };
});

vi.mock('@/store/authStore', () => ({
  useAuthStore: (selector: (state: typeof authState) => unknown) => selector(authState),
}));

vi.mock('@/store/toastStore', () => ({
  useToastStore: (selector: (state: { show: typeof toastShowMock }) => unknown) =>
    selector({ show: toastShowMock }),
}));

vi.mock('@/api/subscriptions', () => ({
  fetchSubscriptionPlans: (...args: unknown[]) => fetchSubscriptionPlansMock(...args),
}));

vi.mock('@/api/userSubscriptions', () => ({
  fetchMySubscription: (...args: unknown[]) => fetchMySubscriptionMock(...args),
  isNoActiveSubscriptionError: (error: unknown) =>
    (error as { response?: { status?: number; data?: { errorCode?: string } } })?.response
      ?.status === 403 &&
    (error as { response?: { data?: { errorCode?: string } } })?.response?.data?.errorCode ===
      'NO_ACTIVE_SUBSCRIPTION',
}));

function renderPage() {
  return render(
    <MemoryRouter>
      <SubscriptionPlanPage />
    </MemoryRouter>,
  );
}

function plan(id: number, name: string, userType: 'INDIVIDUAL' | 'BUSINESS') {
  return {
    id,
    name,
    description: name,
    userType,
    priceMonthly: id * 9900,
    priceYearly: id * 99000,
    downloadPerDay: 5,
    maxWhitelistChannels: 1,
    maxPlaylists: 3,
    isActive: true,
  };
}

function noActiveSubscriptionError() {
  return {
    response: {
      status: 403,
      data: { errorCode: 'NO_ACTIVE_SUBSCRIPTION' },
    },
  };
}

function deferred<T>() {
  let resolve!: (value: T) => void;
  const promise = new Promise<T>((next) => {
    resolve = next;
  });
  return { promise, resolve };
}

describe('SubscriptionPlanPage', () => {
  beforeEach(() => {
    authState.user.id = 1;
    authState.user.userType = 'INDIVIDUAL';
    navigateMock.mockReset();
    toastShowMock.mockReset();
    fetchSubscriptionPlansMock.mockReset();
    fetchMySubscriptionMock.mockReset();

    fetchSubscriptionPlansMock.mockResolvedValue([
      plan(1, 'STANDARD', 'INDIVIDUAL'),
      plan(2, 'DELUXE', 'INDIVIDUAL'),
    ]);
    fetchMySubscriptionMock.mockRejectedValue(noActiveSubscriptionError());
  });

  it('distinguishes existing placements from new usage and certification from paid rights', async () => {
    renderPage();
    await screen.findByRole('button', { name: /구독 취소 후에도/ });
    expect(screen.getByText(/적법하게 제작하고 처음 게시/)).toHaveTextContent(
      '신규 사용과 원본 다운로드·재다운로드는 중단',
    );
    fireEvent.click(screen.getByRole('button', { name: /상업 채널 라이선스/ }));
    expect(screen.getByText(/사업자 스탠다드/)).toHaveTextContent('고객 납품과 광고는 제외');
    fireEvent.click(screen.getByRole('button', { name: /기업 인증은 어떻게/ }));
    expect(screen.getByText(/기업용 구독을 처음 결제/)).toHaveTextContent('선택한 상품');
  });

  it('shows read-only candidate plans and no trial promotions', async ({ onTestFinished }) => {
    vi.stubEnv('VITE_APP_MODE', 'sales-candidate');
    onTestFinished(() => {
      vi.unstubAllEnvs();
    });
    renderPage();
    const buttons = await screen.findAllByRole('button', { name: '판매 준비 중' });
    expect(buttons).toHaveLength(2);
    expect(screen.getByText(/화이트리스트 신규 등록 요청/)).toBeVisible();
    expect(screen.getAllByText(/한도 예시/).length).toBeGreaterThan(1);
    expect(screen.queryByText('언제든 가능')).toBeNull();
    buttons.forEach((button) => expect(button).toBeDisabled());
    expect(screen.queryByText(/가오픈|무제한 사용/)).toBeNull();
    fireEvent.click(screen.getByRole('button', { name: /갱신 결제에 실패/ }));
    expect(screen.getByText(/첫 시도 포함 최대 3회/)).toHaveTextContent('D+3');
    fireEvent.click(screen.getByRole('button', { name: /정식 구독이 만료/ }));
    expect(screen.getByText(/유예 없이/)).toHaveTextContent('화이트리스트는 유지되지 않습니다');
    expect(screen.getByText(/실질적 재편집/)).toHaveTextContent('다른 채널이나 프로젝트');
    fireEvent.click(screen.getByRole('button', { name: /자동갱신을 해지/ }));
    expect(screen.getByText(/해지하면 다음 결제/)).toHaveTextContent('환불은 별도로 신청');
    fireEvent.click(screen.getByRole('button', { name: /기업 인증은 어떻게/ }));
    expect(screen.getByText(/기업용 구독을 처음 결제/)).toHaveTextContent('선택한 상품');
    fireEvent.click(screen.getByRole('button', { name: /이용권을 전액 환불/ }));
    expect(screen.getByText(/해당 파일을 삭제/)).toHaveTextContent('중복 청구액 반환');
    fireEvent.click(screen.getByRole('button', { name: /연간 구독의 중도해지/ }));
    expect(screen.getByText(/구매 당시 월 정상가/)).toHaveTextContent('별도로 검토');
    expect(navigateMock).not.toHaveBeenCalled();
  });

  it('shows the six candidate order scopes and separates annual equivalents from list prices', async ({
    onTestFinished,
  }) => {
    vi.stubEnv('VITE_APP_MODE', 'sales-candidate');
    onTestFinished(() => {
      vi.unstubAllEnvs();
    });
    fetchSubscriptionPlansMock.mockImplementation(async (type: 'INDIVIDUAL' | 'BUSINESS') => [
      plan(1, 'STANDARD', type),
      plan(2, 'DELUXE', type),
      plan(3, 'PREMIUM', type),
    ]);
    renderPage();
    expect(await screen.findAllByText(/개인 채널 일반 영상/)).toHaveLength(2);
    expect(screen.getAllByText(/개인 채널 콘텐츠 \(고객 광고 제외\)/)).toHaveLength(2);
    expect(screen.getAllByText(/프리랜서·소기업 작업 및 고객 납품 콘텐츠/)).toHaveLength(2);
    expect(screen.queryByText(/우선 지원|72시간|무제한 사용/)).toBeNull();
    expect(screen.getByText(/월 정상가 ₩9,900/)).toBeVisible();
    expect(screen.getAllByText(/월 환산액/).length).toBeGreaterThanOrEqual(3);
    fireEvent.click(screen.getByRole('button', { name: '기업' }));
    expect(await screen.findAllByText(/자사 채널 일반 영상만 허용 .*광고 제외/)).toHaveLength(2);
    expect(screen.getAllByText(/기업·브랜드·광고 콘텐츠/)).toHaveLength(2);
    expect(screen.getAllByText(/프리랜서·소기업 작업 및 고객 납품 콘텐츠/)).toHaveLength(2);
    expect(screen.queryByText(/개인 채널 일반 영상/)).toBeNull();
    fireEvent.click(screen.getByRole('button', { name: '연간 결제 선택됨' }));
    expect(screen.queryByText(/월 정상가 ₩9,900/)).toBeNull();
    for (const button of screen.getAllByRole('button', { name: '판매 준비 중' })) {
      expect(button).toBeDisabled();
    }
  });

  it.each([
    ['b2-test', 'false', true],
    ['sales-candidate', 'false', true],
    ['full', 'true', true],
    ['full', 'false', false],
  ] as const)('keeps quotas and reports the download hold in %s (%s)', async (mode, flag, held) => {
    vi.stubEnv('VITE_APP_MODE', mode);
    vi.stubEnv('VITE_AUDIO_DOWNLOADS_PAUSED', flag);
    try {
      renderPage();
      expect(await screen.findAllByText(/일 5곡 다운로드/)).toHaveLength(2);
      expect(screen.getAllByText('5곡')).toHaveLength(2);
      expect(Boolean(screen.queryByText(/표시된 다운로드 한도와 관계없이/))).toBe(held);
      if (held) expect(screen.getByRole('note')).toHaveTextContent('원본 다운로드·재다운로드');
    } finally {
      vi.unstubAllEnvs();
    }
  });

  it('disables plan changes during a protected pilot grant in B2', async ({ onTestFinished }) => {
    vi.stubEnv('VITE_APP_MODE', 'b2-test');
    onTestFinished(() => {
      vi.unstubAllEnvs();
    });
    fetchMySubscriptionMock.mockResolvedValue({
      subscription: plan(1, 'STANDARD', 'INDIVIDUAL'),
      status: 'CANCELLED',
      expiresAt: '2026-12-22T23:59:00',
      pilotGrantProtected: true,
    });
    renderPage();
    expect(await screen.findByText(/만료일 2026.12.22/)).toBeVisible();
    expect(screen.getByRole('button', { name: '현재 플랜' })).toBeDisabled();
    expect(screen.getByRole('button', { name: '이용권 만료 후 신청 가능' })).toBeDisabled();
    fireEvent.click(screen.getByRole('button', { name: /구독 관리/ }));
    expect(navigateMock.mock.calls).toEqual([['/subscriptions/manage']]);
  });

  it('discards the previous grant on a same-type account switch', async ({ onTestFinished }) => {
    vi.stubEnv('VITE_APP_MODE', 'b2-test');
    onTestFinished(() => {
      vi.unstubAllEnvs();
    });
    fetchMySubscriptionMock.mockResolvedValueOnce({
      subscription: plan(1, 'STANDARD', 'INDIVIDUAL'),
      status: 'CANCELLED',
      expiresAt: '2026-12-22T23:59:00',
      pilotGrantProtected: true,
    });
    const view = renderPage();
    expect(await screen.findByText(/만료일 2026.12.22/)).toBeVisible();
    authState.user.id = 2;
    view.rerender(
      <MemoryRouter>
        <SubscriptionPlanPage />
      </MemoryRouter>,
    );
    expect(screen.queryByText(/만료일 2026.12.22/)).not.toBeInTheDocument();
    expect(await screen.findByRole('button', { name: '지금 시작하기' })).toBeEnabled();
    expect(fetchMySubscriptionMock).toHaveBeenCalledTimes(2);
  });

  it('qualifies B2 license scope, expiry and all tiers without claiming support guarantees', async ({
    onTestFinished,
  }) => {
    vi.stubEnv('VITE_APP_MODE', 'b2-test');
    onTestFinished(() => {
      vi.unstubAllEnvs();
    });
    fetchSubscriptionPlansMock.mockResolvedValue([
      plan(1, 'STANDARD', 'INDIVIDUAL'),
      plan(2, 'DELUXE', 'INDIVIDUAL'),
      plan(3, 'PREMIUM', 'INDIVIDUAL'),
    ]);
    renderPage();
    expect(await screen.findAllByText('시험 제작·내부 확인 전용')).toHaveLength(3);
    expect(screen.getAllByText('시험 제작·내부 확인')).toHaveLength(3);
    expect(screen.queryByText(/우선 지원|72시간|상업 채널 라이선스/)).not.toBeInTheDocument();
    expect(screen.getByText(/가오픈 음원은 시험 제작/)).toHaveTextContent(
      '외부 게시·납품·광고에는 정식 이용권이 필요합니다.',
    );
    fireEvent.click(screen.getByRole('button', { name: /이용 기간이 끝나면/ }));
    expect(screen.getByText(/이전에 받은 곡도 다시 다운로드할 수 없습니다/)).toBeVisible();
    expect(screen.queryByRole('button', { name: /갱신 결제에 실패/ })).toBeNull();
    fireEvent.click(screen.getByRole('button', { name: /정식 판매 시 이용 범위/ }));
    expect(screen.getByText(/기업 인증을 받아도/)).toHaveTextContent('같은 시험용 조건');
    expect(screen.getByText(/기업 인증을 받아도/)).toHaveTextContent('회원 유형과 상품');
    fireEvent.click(screen.getByRole('button', { name: /정식 구독을 종료해도/ }));
    expect(screen.getByText(/적법하게 제작하고 처음 게시한/)).toHaveTextContent(
      '가오픈에는 적용되지 않습니다.',
    );
  });

  it('starts new subscriptions through Toss recurring billing after documented absence', async () => {
    renderPage();

    fireEvent.click(
      await screen.findByRole('button', {
        name: '\uC9C0\uAE08 \uC2DC\uC791\uD558\uAE30',
      }),
    );

    await waitFor(() => {
      expect(navigateMock).toHaveBeenCalledWith(
        '/subscriptions/checkout?planId=2&userType=INDIVIDUAL&billingCycle=YEARLY&purpose=SUBSCRIBE',
      );
    });
  });

  it('shows a localized loading state while reads are pending', async () => {
    const plans = deferred<ReturnType<typeof plan>[]>();
    fetchSubscriptionPlansMock.mockReturnValueOnce(plans.promise);

    renderPage();

    expect(
      screen.getByText(
        '\uAD6C\uB3C5 \uD50C\uB79C\uC744 \uBD88\uB7EC\uC624\uB294 \uC911\uC785\uB2C8\uB2E4.',
      ),
    ).toBeInTheDocument();

    await act(async () => {
      plans.resolve([plan(1, 'STANDARD', 'INDIVIDUAL')]);
    });

    expect(
      await screen.findByRole('button', { name: '\uC2DC\uC791\uD558\uAE30' }),
    ).toBeInTheDocument();
    expect(screen.getByRole('button', { name: '개인' })).toHaveAttribute('aria-pressed', 'true');
    expect(screen.getByRole('button', { name: '연간 결제 선택됨' })).toHaveAttribute(
      'aria-pressed',
      'true',
    );
  });

  it('keeps the empty state distinct and retries the complete read', async () => {
    fetchSubscriptionPlansMock
      .mockResolvedValueOnce([])
      .mockResolvedValueOnce([plan(1, 'STANDARD', 'INDIVIDUAL')]);

    renderPage();

    expect(
      await screen.findByText(
        '\uD604\uC7AC \uC120\uD0DD\uD560 \uC218 \uC788\uB294 \uAD6C\uB3C5 \uD50C\uB79C\uC774 \uC5C6\uC2B5\uB2C8\uB2E4.',
      ),
    ).toBeInTheDocument();
    fireEvent.click(screen.getByRole('button', { name: '\uB2E4\uC2DC \uC2DC\uB3C4' }));

    expect(
      await screen.findByRole('button', { name: '\uC2DC\uC791\uD558\uAE30' }),
    ).toBeInTheDocument();
    expect(fetchSubscriptionPlansMock).toHaveBeenCalledTimes(2);
    expect(fetchMySubscriptionMock).toHaveBeenCalledTimes(2);
  });

  it('shows a retryable error when plan loading fails', async () => {
    fetchSubscriptionPlansMock
      .mockRejectedValueOnce(new Error('plan service unavailable'))
      .mockResolvedValueOnce([plan(1, 'STANDARD', 'INDIVIDUAL')]);

    renderPage();

    expect(
      await screen.findByText(
        '\uD50C\uB79C \uC815\uBCF4\uB97C \uBD88\uB7EC\uC624\uC9C0 \uBABB\uD588\uC2B5\uB2C8\uB2E4. \uB2E4\uC2DC \uC2DC\uB3C4\uD574\uC8FC\uC138\uC694.',
      ),
    ).toBeInTheDocument();
    fireEvent.click(screen.getByRole('button', { name: '\uB2E4\uC2DC \uC2DC\uB3C4' }));

    expect(
      await screen.findByRole('button', { name: '\uC2DC\uC791\uD558\uAE30' }),
    ).toBeInTheDocument();
  });

  it.each([
    ['unauthorized', { response: { status: 401, data: { errorCode: 'UNAUTHORIZED' } } }],
    ['forbidden', { response: { status: 403, data: { errorCode: 'FORBIDDEN' } } }],
    ['server', { response: { status: 503, data: { errorCode: 'SERVER_ERROR' } } }],
    ['network', new Error('network unavailable')],
  ])('does not project a %s subscription read failure as unsubscribed', async (_label, error) => {
    fetchMySubscriptionMock.mockRejectedValueOnce(error);

    renderPage();

    expect(
      await screen.findByText(
        '\uAD6C\uB3C5 \uC815\uBCF4\uB97C \uBD88\uB7EC\uC624\uC9C0 \uBABB\uD588\uC2B5\uB2C8\uB2E4. \uB2E4\uC2DC \uC2DC\uB3C4\uD574\uC8FC\uC138\uC694.',
      ),
    ).toBeInTheDocument();
    expect(
      screen.queryByRole('button', { name: '\uC2DC\uC791\uD558\uAE30' }),
    ).not.toBeInTheDocument();
    expect(navigateMock).not.toHaveBeenCalled();
  });

  it('ignores late plan and subscription completions from a retired audience request', async () => {
    renderPage();

    expect(await screen.findAllByText('\uB514\uB7ED\uC2A4')).not.toHaveLength(0);
    const businessTab = screen.getByRole('button', { name: '\uAE30\uC5C5' });
    const stalePlans = deferred<ReturnType<typeof plan>[]>();
    const staleSubscription = deferred<Record<string, unknown>>();
    fetchSubscriptionPlansMock
      .mockReturnValueOnce(stalePlans.promise)
      .mockResolvedValueOnce([plan(2, 'DELUXE', 'INDIVIDUAL')]);
    fetchMySubscriptionMock
      .mockReturnValueOnce(staleSubscription.promise)
      .mockRejectedValueOnce(noActiveSubscriptionError());

    fireEvent.click(businessTab);
    fireEvent.click(screen.getByRole('button', { name: '\uAC1C\uC778' }));

    expect(await screen.findAllByText('\uB514\uB7ED\uC2A4')).not.toHaveLength(0);
    await waitFor(() => {
      expect(
        screen.queryByText(
          '\uAD6C\uB3C5 \uD50C\uB79C\uC744 \uBD88\uB7EC\uC624\uB294 \uC911\uC785\uB2C8\uB2E4.',
        ),
      ).not.toBeInTheDocument();
    });

    await act(async () => {
      stalePlans.resolve([plan(3, 'PREMIUM', 'BUSINESS')]);
      staleSubscription.resolve({
        id: 300,
        subscription: plan(3, 'PREMIUM', 'BUSINESS'),
        billingCycle: 'MONTHLY',
        status: 'ACTIVE',
        startedAt: '2026-08-01',
        expiresAt: '2026-09-01',
        pendingSubscriptionId: null,
        pendingBillingCycle: null,
      });
    });

    expect(screen.queryByText('\uD504\uB9AC\uBBF8\uC5C4')).not.toBeInTheDocument();
    expect(
      screen.queryByText(/\uD604\uC7AC .*\uD50C\uB79C\uC744 \uAD6C\uB3C5 \uC911\uC785\uB2C8\uB2E4/),
    ).not.toBeInTheDocument();
  });
});
