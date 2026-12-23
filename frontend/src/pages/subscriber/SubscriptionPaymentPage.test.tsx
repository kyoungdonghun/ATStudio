import { act, fireEvent, render, screen, waitFor } from '@testing-library/react';
import { StrictMode } from 'react';
import { MemoryRouter } from 'react-router-dom';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import SubscriptionPaymentPage from '@/pages/subscriber/SubscriptionPaymentPage';

import { cancellationMethod, purchaseConfirmations, renewalConsent } from '@/utils/purchaseTerms';
const recordConsent = vi.hoisted(() => vi.fn());
const quote = {
  quoteId: 'quote-1',
  planName: 'STANDARD',
  userType: 'INDIVIDUAL',
  downloadPerDay: 5,
  maxWhitelistChannels: 1,
  maxPlaylists: 3,
  termsVersion: 'terms-v1',
  rightsVersion: 'candidate-rights-20261219',
  priceVersion: 'price-v1',
  monthlyListPrice: 9900,
  nextAmount: 9900,
  rightsScope: '개인 채널 일반 영상',
  cancellationMethod,
  renewalConsent,
  confirmations: purchaseConfirmations,
};

const navigateMock = vi.hoisted(() => vi.fn());
const toastShowMock = vi.hoisted(() => vi.fn());
const fetchSubscriptionPlansMock = vi.hoisted(() => vi.fn());
const prepareBillingAgreementMock = vi.hoisted(() => vi.fn());
const confirmBillingAgreementMock = vi.hoisted(() => vi.fn());
const fetchPaymentCommandOutcomeMock = vi.hoisted(() => vi.fn());
const fetchMySubscriptionMock = vi.hoisted(() => vi.fn());
const fetchMyBillingAgreementMock = vi.hoisted(() => vi.fn());
const requestBillingAuthMock = vi.hoisted(() => vi.fn());
let currentSession = 1;
const storageKey = 'ats.checkout-prepare-attempt.v1.SUBSCRIBE.1.INDIVIDUAL.MONTHLY';
const firstAttemptKey = '11111111-1111-4111-8111-111111111111';
const replacementAttemptKey = '22222222-2222-4222-8222-222222222222';

const authState: {
  user: { id: number; userType: 'INDIVIDUAL' | 'BUSINESS' };
  accessToken: string;
} = {
  user: { id: 1, userType: 'INDIVIDUAL' },
  accessToken: 'synthetic-owner',
};

vi.mock('react-router-dom', async () => {
  const actual = await vi.importActual<typeof import('react-router-dom')>('react-router-dom');
  return {
    ...actual,
    useNavigate: () => navigateMock,
  };
});

vi.mock('@/store/toastStore', () => ({
  useToastStore: (selector: (state: { show: typeof toastShowMock }) => unknown) =>
    selector({ show: toastShowMock }),
}));

vi.mock('@/store/authStore', () => ({
  getAuthSessionGeneration: () => currentSession,
  isAuthSessionCurrent: (generation: number) => generation === currentSession,
  useAuthStore: Object.assign(
    (selector: (state: typeof authState) => unknown) => selector(authState),
    { getState: () => authState },
  ),
}));

vi.mock('@/api/subscriptions', () => ({
  fetchSubscriptionPlans: (...args: unknown[]) => fetchSubscriptionPlansMock(...args),
}));

vi.mock('@/api/payments', () => ({
  recordPurchaseConsent: recordConsent,
  prepareBillingAgreement: (...args: unknown[]) => prepareBillingAgreementMock(...args),
  confirmBillingAgreement: (...args: unknown[]) => confirmBillingAgreementMock(...args),
  fetchPaymentCommandOutcome: (...args: unknown[]) => fetchPaymentCommandOutcomeMock(...args),
  fetchMyBillingAgreement: (...args: unknown[]) => fetchMyBillingAgreementMock(...args),
}));

vi.mock('@/api/userSubscriptions', () => ({
  fetchMySubscription: (...args: unknown[]) => fetchMySubscriptionMock(...args),
}));

function renderPage(
  path = '/subscriptions/checkout?planId=1&userType=INDIVIDUAL&billingCycle=MONTHLY&purpose=SUBSCRIBE',
) {
  return render(
    <MemoryRouter initialEntries={[path]}>
      <SubscriptionPaymentPage />
    </MemoryRouter>,
  );
}

function preparedResponse(
  overrides: Record<string, unknown> = {},
  checkoutOverrides: Record<string, unknown> = {},
): Record<string, unknown> {
  const origin = overrides.purchaseQuote ? window.location.origin : 'http://localhost:5173';
  return {
    orderId: 'ATS-BILL-1',
    provider: 'TOSS',
    purpose: 'SUBSCRIBE',
    agreementStatus: 'READY',
    subscriptionId: 1,
    billingCycle: 'MONTHLY',
    amount: 9900,
    currency: 'KRW',
    expiresAt: '2026-05-16T23:10:00',
    expectedNextBillingDate: '2026-06-16',
    checkout: {
      type: 'TOSS_BILLING_AUTH',
      clientKey: 'test_ck_billing',
      customerKey: 'ats_billing_customer_1',
      successUrl: origin + '/subscriptions/checkout/success',
      failUrl: origin + '/subscriptions/checkout/fail',
      method: 'CARD',
      ...checkoutOverrides,
    },
    ...overrides,
  };
}

describe('SubscriptionPaymentPage', () => {
  afterEach(() => {
    vi.unstubAllEnvs();
    vi.restoreAllMocks();
  });

  beforeEach(() => {
    vi.restoreAllMocks();
    vi.spyOn(Date, 'now').mockReturnValue(Date.parse('2026-05-16T23:00:00+09:00'));
    currentSession = 1;
    sessionStorage.clear();
    authState.user.id = 1;
    localStorage.setItem('accessToken', authState.accessToken);
    authState.user.userType = 'INDIVIDUAL';
    recordConsent.mockReset().mockResolvedValue(quote.quoteId);
    navigateMock.mockReset();
    toastShowMock.mockReset();
    fetchSubscriptionPlansMock.mockReset();
    prepareBillingAgreementMock.mockReset();
    confirmBillingAgreementMock.mockReset();
    fetchPaymentCommandOutcomeMock.mockReset();
    fetchMySubscriptionMock.mockReset();
    fetchMyBillingAgreementMock.mockReset();
    requestBillingAuthMock.mockReset();
    requestBillingAuthMock.mockResolvedValue(undefined);
    window.TossPayments = vi.fn(() => ({
      widgets: vi.fn(),
      payment: () => ({
        requestBillingAuth: requestBillingAuthMock,
      }),
    }));

    fetchSubscriptionPlansMock.mockResolvedValue([
      {
        id: 1,
        name: 'STANDARD',
        description: 'Starter',
        userType: 'INDIVIDUAL',
        priceMonthly: 9900,
        priceYearly: 99000,
        downloadPerDay: 5,
        maxWhitelistChannels: 1,
        maxPlaylists: 3,
        isActive: true,
      },
    ]);
    prepareBillingAgreementMock.mockResolvedValue(preparedResponse());
    confirmBillingAgreementMock.mockResolvedValue({
      orderId: 'ATS-BILL-1',
      orderStatus: 'DONE',
      provider: 'TOSS',
      agreementStatus: 'ACTIVE',
      nextBillingAt: '2026-06-16',
      subscription: null,
    });
    fetchPaymentCommandOutcomeMock.mockResolvedValue({
      purpose: 'SUBSCRIBE',
      orderStatus: 'DONE',
      userSubscriptionId: 100,
      targetSubscriptionId: 1,
      targetBillingCycle: 'MONTHLY',
    });
    fetchMySubscriptionMock.mockResolvedValue({
      id: 100,
      userId: 1,
      subscription: { id: 1, name: 'STANDARD', userType: 'INDIVIDUAL' },
      billingCycle: 'MONTHLY',
      status: 'ACTIVE',
      startedAt: '2026-05-16',
      expiresAt: '2026-06-16',
      pendingSubscriptionId: null,
      pendingBillingCycle: null,
    });
    fetchMyBillingAgreementMock.mockResolvedValue({
      provider: 'TOSS',
      status: 'ACTIVE',
      payMethod: 'CARD',
      maskedMethod: '1234',
      nextBillingAt: '2026-06-16',
      lastChargedAt: '2026-05-16T00:00:00',
      cancelledAt: null,
      subscription: {
        id: 100,
        userId: 1,
        subscription: { id: 1, name: 'STANDARD', userType: 'INDIVIDUAL' },
        billingCycle: 'MONTHLY',
        status: 'ACTIVE',
      },
    });
  });

  it.each([
    ['SUBSCRIBE', 'MONTHLY', 9900],
    ['SUBSCRIBE', 'YEARLY', 99000],
    ['BILLING_AGREEMENT', 'MONTHLY', 0],
  ])(
    'rejects a LIVE key in B2 before Toss auth for %s %s',
    async (purpose, billingCycle, amount) => {
      vi.stubEnv('VITE_APP_MODE', 'b2-test');
      prepareBillingAgreementMock.mockResolvedValue(
        preparedResponse({ purpose, billingCycle, amount }, { clientKey: 'live_ck_fixture' }),
      );
      renderPage(
        `/subscriptions/checkout?planId=1&userType=INDIVIDUAL&billingCycle=${billingCycle}&purpose=${purpose}`,
      );
      expect(await screen.findByText(/가오픈 중에는 실제 결제/)).toBeInTheDocument();
      expect(screen.queryByRole('checkbox')).not.toBeInTheDocument();
      expect(window.TossPayments).not.toHaveBeenCalled();
      expect(requestBillingAuthMock).not.toHaveBeenCalled();
    },
  );

  it.each(['SUBSCRIBE', 'BILLING_AGREEMENT'])(
    'replaces the retry loop with expiry guidance after a protected grant denial (%s)',
    async (purpose) => {
      vi.stubEnv('VITE_APP_MODE', 'b2-test');
      prepareBillingAgreementMock.mockRejectedValue({
        response: { status: 409, data: { errorCode: 'TRIAL_GRANT_PROTECTED' } },
      });
      renderPage(
        `/subscriptions/checkout?planId=1&userType=INDIVIDUAL&billingCycle=MONTHLY&purpose=${purpose}`,
      );
      expect(await screen.findByText(/만료 후 새 구독/)).toBeVisible();
      expect(screen.queryByRole('button', { name: /다시 시도/ })).not.toBeInTheDocument();
      expect(screen.queryByRole('checkbox')).not.toBeInTheDocument();
      fireEvent.click(screen.getByRole('button', { name: '내 구독에서 만료일 확인' }));
      expect(navigateMock).toHaveBeenCalledWith('/subscriptions/manage');
      expect(prepareBillingAgreementMock).toHaveBeenCalledTimes(1);
      expect(requestBillingAuthMock).not.toHaveBeenCalled();
    },
  );

  it('discloses B2 expiration before all five required confirmations and TEST authorization', async () => {
    vi.stubEnv('VITE_APP_MODE', 'b2-test');
    renderPage();
    expect(await screen.findByText(/시험 구독과 라이선스는 초기화/)).toHaveTextContent(
      '정식 판매용 라이선스로 전환되지 않습니다.',
    );
    expect(screen.getByText(/정식 판매 조건의 기존 게시물/)).toHaveTextContent(
      '외부 게시·납품·광고에는 정식 이용권이 필요합니다.',
    );
    expect(screen.getByText(/테스트 환경에서 첫 결제/)).toHaveTextContent('실제 청구는 없습니다');
    expect(screen.getByRole('note')).toHaveTextContent('원본 다운로드·재다운로드는 중단');
    const submit = screen.getByRole('button', { name: '결제수단 등록 및 첫 결제하기' });
    const checks = screen.getAllByRole('checkbox');
    expect(checks).toHaveLength(5);
    for (const item of checks) {
      expect(submit).toBeDisabled();
      fireEvent.click(item);
    }
    fireEvent.click(submit);
    await waitFor(() => expect(requestBillingAuthMock).toHaveBeenCalledOnce());
    expect(window.TossPayments).toHaveBeenCalledWith('test_ck_billing');
  });

  it.each(['replacement', 'unmount'])(
    'does not start card authorization after %s while waiting for the SDK',
    async (change) => {
      const view = renderPage();
      const submit = await screen.findByRole('button', { name: '결제수단 등록 및 첫 결제하기' });
      for (const checkbox of screen.getAllByRole('checkbox')) fireEvent.click(checkbox);
      expect(submit).toBeEnabled();
      await act(async () => {
        fireEvent.click(submit);
        if (change === 'replacement') currentSession++;
        else view.unmount();
      });
      expect(window.TossPayments).not.toHaveBeenCalled();
      expect(requestBillingAuthMock).not.toHaveBeenCalled();
      expect(toastShowMock).not.toHaveBeenCalled();
    },
  );

  it('prepares recurring billing by default for checkout', async () => {
    renderPage();

    await waitFor(() => {
      expect(prepareBillingAgreementMock).toHaveBeenCalledWith(
        {
          subscriptionId: 1,
          billingCycle: 'MONTHLY',
          purpose: 'SUBSCRIBE',
        },
        expect.any(String),
      );
    });

    expect(screen.getByText('ATS-BILL-1')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: '결제수단 등록 및 첫 결제하기' })).toBeDisabled();
  });

  it('reuses one session-scoped attempt key across StrictMode remount and reload', async () => {
    const view = render(
      <StrictMode>
        <MemoryRouter
          initialEntries={[
            '/subscriptions/checkout?planId=1&userType=INDIVIDUAL&billingCycle=MONTHLY&purpose=SUBSCRIBE',
          ]}
        >
          <SubscriptionPaymentPage />
        </MemoryRouter>
      </StrictMode>,
    );

    await waitFor(() => expect(prepareBillingAgreementMock).toHaveBeenCalled());
    const attemptKey = prepareBillingAgreementMock.mock.calls[0][1];
    expect(prepareBillingAgreementMock.mock.calls.every(([, key]) => key === attemptKey)).toBe(
      true,
    );
    const callsBeforeReload = prepareBillingAgreementMock.mock.calls.length;
    screen.getAllByRole('checkbox').forEach((item) => fireEvent.click(item));
    expect(screen.getByRole('button', { name: '결제수단 등록 및 첫 결제하기' })).toBeEnabled();

    view.unmount();
    renderPage();

    await waitFor(() =>
      expect(prepareBillingAgreementMock.mock.calls.length).toBeGreaterThan(callsBeforeReload),
    );
    const reloadedAttemptKey =
      prepareBillingAgreementMock.mock.calls[
        prepareBillingAgreementMock.mock.calls.length - 1
      ]?.[1];
    expect(reloadedAttemptKey).toBe(attemptKey);
    expect(screen.getByRole('button', { name: '결제수단 등록 및 첫 결제하기' })).toBeDisabled();
    screen.getAllByRole('checkbox').forEach((item) => expect(item).not.toBeChecked());
  });

  it('reuses the same attempt key for a network retry', async () => {
    prepareBillingAgreementMock
      .mockRejectedValueOnce({ code: 'ERR_NETWORK' })
      .mockResolvedValueOnce(preparedResponse());

    renderPage();

    await screen.findByText('결제 준비를 완료하지 못했습니다. 다시 시도해주세요.');
    expect(screen.getByText('오류')).toBeInTheDocument();
    expect(screen.getByText('결제 주문 준비에 실패했습니다.')).toBeInTheDocument();
    expect(screen.queryByText('결제 주문을 준비 중입니다.')).not.toBeInTheDocument();
    expect(screen.queryByRole('button', { name: '새 결제 시도 시작' })).not.toBeInTheDocument();
    const firstAttemptKey = prepareBillingAgreementMock.mock.calls[0][1];
    fireEvent.click(screen.getByRole('button', { name: '결제 준비 다시 시도' }));

    await waitFor(() => expect(prepareBillingAgreementMock).toHaveBeenCalledTimes(2));
    expect(prepareBillingAgreementMock.mock.calls[1][1]).toBe(firstAttemptKey);
    expect(await screen.findByText('준비 완료')).toBeInTheDocument();
  });

  it.each([
    ['PAYMENT_PREPARE_IDEMPOTENCY_KEY_INVALID', 400],
    ['PAYMENT_ORDER_EXPIRED', 400],
    ['PAYMENT_ORDER_TERMINAL', 409],
  ])('offers explicit replacement for %s only after the user clicks', async (errorCode, status) => {
    vi.spyOn(globalThis.crypto, 'randomUUID')
      .mockReturnValueOnce(firstAttemptKey)
      .mockReturnValueOnce(replacementAttemptKey);
    prepareBillingAgreementMock
      .mockRejectedValueOnce({ response: { status, data: { errorCode } } })
      .mockResolvedValueOnce(preparedResponse());

    renderPage();

    await screen.findByText('새 결제 시도 시작');
    expect(prepareBillingAgreementMock).toHaveBeenCalledTimes(1);
    expect(prepareBillingAgreementMock.mock.calls[0][1]).toBe(firstAttemptKey);
    expect(sessionStorage.getItem(storageKey)).toContain(firstAttemptKey);

    fireEvent.click(screen.getByRole('button', { name: '새 결제 시도 시작' }));

    await waitFor(() => expect(prepareBillingAgreementMock).toHaveBeenCalledTimes(2));
    expect(prepareBillingAgreementMock.mock.calls[1][1]).toBe(replacementAttemptKey);
  });

  it.each([
    [
      'tuple conflict',
      { response: { status: 409, data: { errorCode: 'PAYMENT_PREPARE_ATTEMPT_CONFLICT' } } },
    ],
    [
      'invalid state',
      { response: { status: 400, data: { errorCode: 'PAYMENT_ORDER_INVALID_STATE' } } },
    ],
    ['arbitrary 409', { response: { status: 409, data: { errorCode: 'UNRELATED_CONFLICT' } } }],
    [
      'Provider error',
      { response: { status: 503, data: { errorCode: 'PAYMENT_PROVIDER_UNAVAILABLE' } } },
    ],
    ['network error', { code: 'ERR_NETWORK' }],
  ])('keeps the same attempt and hides replacement for a %s', async (_label, error) => {
    prepareBillingAgreementMock
      .mockRejectedValueOnce(error)
      .mockResolvedValueOnce(preparedResponse());

    renderPage();

    await screen.findByText('결제 준비 다시 시도');
    expect(screen.queryByRole('button', { name: '새 결제 시도 시작' })).not.toBeInTheDocument();
    const originalAttemptKey = prepareBillingAgreementMock.mock.calls[0][1];
    fireEvent.click(screen.getByRole('button', { name: '결제 준비 다시 시도' }));

    await waitFor(() => expect(prepareBillingAgreementMock).toHaveBeenCalledTimes(2));
    expect(prepareBillingAgreementMock.mock.calls[1][1]).toBe(originalAttemptKey);
  });

  it('recovers an uppercase stored UUID only after the explicit click', async () => {
    const uppercaseRecord = JSON.stringify({
      version: 1,
      context: {
        purpose: 'SUBSCRIBE',
        planId: 1,
        userType: 'INDIVIDUAL',
        billingCycle: 'MONTHLY',
      },
      idempotencyKey: 'AAAAAAAA-AAAA-4AAA-8AAA-AAAAAAAAAAAA',
    });
    sessionStorage.setItem(storageKey, uppercaseRecord);
    const randomUUID = vi
      .spyOn(globalThis.crypto, 'randomUUID')
      .mockReturnValue(replacementAttemptKey);

    renderPage();

    await screen.findByText('새 결제 시도 시작');
    expect(screen.queryByRole('button', { name: '결제 준비 다시 시도' })).not.toBeInTheDocument();
    expect(prepareBillingAgreementMock).not.toHaveBeenCalled();
    expect(randomUUID).not.toHaveBeenCalled();
    expect(sessionStorage.getItem(storageKey)).toBe(uppercaseRecord);

    fireEvent.click(screen.getByRole('button', { name: '새 결제 시도 시작' }));

    await waitFor(() => expect(prepareBillingAgreementMock).toHaveBeenCalledTimes(1));
    expect(randomUUID).toHaveBeenCalledTimes(1);
    expect(prepareBillingAgreementMock.mock.calls[0][1]).toBe(replacementAttemptKey);
    expect(sessionStorage.length).toBe(1);
    expect(JSON.parse(sessionStorage.getItem(storageKey) ?? '{}')).toMatchObject({
      version: 1,
      idempotencyKey: replacementAttemptKey,
    });
  });

  it.each([
    ['MONTHLY', 9900, '₩9,900', '매월'],
    ['YEARLY', 99000, '₩99,000', '매년'],
  ])(
    'discloses a LIVE %s first charge before billing auth',
    async (cycle, amount, price, period) => {
      vi.stubEnv('VITE_APP_MODE', 'full');
      prepareBillingAgreementMock.mockResolvedValue(
        preparedResponse(
          { billingCycle: cycle, amount, purchaseQuote: { ...quote, nextAmount: 12345 } },
          { clientKey: 'live_ck_fixture' },
        ),
      );
      renderPage(
        `/subscriptions/checkout?planId=1&userType=INDIVIDUAL&billingCycle=${cycle}&purpose=SUBSCRIBE`,
      );
      const notice = await screen.findByText(/실제 첫 결제가 진행됩니다/);
      expect(screen.getByText('월 정상가')).toBeVisible();
      expect(screen.getByText(/하루 5곡/)).toHaveTextContent('화이트리스트 채널 1개');
      expect(screen.getByText(/하루 5곡/)).toHaveTextContent('재생목록 3개');
      expect(Boolean(screen.queryByText(/월 환산액은 가격 비교용/))).toBe(cycle === 'YEARLY');
      expect(screen.getByText(/실패가 확인된 경우에만/)).toHaveTextContent('실제 승인일부터');
      expect(screen.getByText(/마지막 유료 이용일/)).toHaveTextContent('유예 없이');
      if (cycle === 'YEARLY') {
        expect(screen.getByText(/한국 시각으로 환불 신청/)).toHaveTextContent('온전히 지난 개월');
        expect(screen.getByText(/한국 시각으로 환불 신청/)).toHaveTextContent('원래 갱신일부터');
      }
      expect(screen.getByText('다음 결제 예정액')).toBeVisible();
      expect(screen.getByText(/요금 인상/)).toHaveTextContent('별도로 동의');
      expect(screen.getByText(/해지하면 다음 결제/)).toHaveTextContent('환불은 별도로 신청');
      expect(notice).not.toHaveTextContent('자동결제됩니다.');
      expect(screen.getByText('₩12,345')).toBeVisible();
      expect(screen.getByText(/개인 채널/)).toBeVisible();
      expect(notice).toHaveTextContent(String(price));
      expect(notice).toHaveTextContent(String(period));
      expect(screen.queryByText(/테스트 환경/)).not.toBeInTheDocument();
      expect(screen.getByRole('button', { name: '결제수단 등록 및 첫 결제하기' })).toBeDisabled();
      expect(window.TossPayments).not.toHaveBeenCalled();
      expect(screen.queryByText(/live_ck_fixture/)).not.toBeInTheDocument();
    },
  );

  it.each([
    undefined,
    { ...quote, confirmations: quote.confirmations.slice(1) },
    { ...quote, renewalConsent: quote.confirmations[0] },
    { ...quote, nextAmount: -1 },
    { ...quote, monthlyListPrice: 1 },
    { ...quote, priceVersion: '' },
    { ...quote, planName: 'PREMIUM' },
    { ...quote, userType: 'BUSINESS' },
    { ...quote, rightsScope: '기업·브랜드·광고 콘텐츠' },
    { ...quote, downloadPerDay: -1 },
    { ...quote, maxWhitelistChannels: 2 },
    { ...quote, maxPlaylists: 4 },
  ])('rejects missing or inconsistent LIVE quote %#', async (purchaseQuote) => {
    vi.stubEnv('VITE_APP_MODE', 'full');
    prepareBillingAgreementMock.mockResolvedValue(
      preparedResponse({ purchaseQuote }, { clientKey: 'live_ck_fixture' }),
    );
    renderPage();
    await waitFor(() =>
      expect(toastShowMock).toHaveBeenCalledWith('error', expect.stringContaining('준비 응답')),
    );
    expect(screen.queryByRole('checkbox')).not.toBeInTheDocument();
    expect(recordConsent).not.toHaveBeenCalled();
    expect(requestBillingAuthMock).not.toHaveBeenCalled();
  });

  it.each([
    ['expired KST', { expiresAt: '2026-05-16T23:00:00' }, {}],
    ['invalid calendar', { expiresAt: '2027-02-29T23:10:00' }, {}],
    ['past renewal', { expectedNextBillingDate: '2026-05-16' }, {}],
    [
      'foreign callback',
      {},
      { successUrl: 'https://other.invalid/subscriptions/checkout/success' },
    ],
    [
      'callback with purpose',
      {},
      {
        failUrl: window.location.origin + '/subscriptions/checkout/fail?purpose=BILLING_AGREEMENT',
      },
    ],
  ] as const)('rejects a quoted checkout with %s', async (_label, fields, checkout) => {
    prepareBillingAgreementMock.mockResolvedValue(
      preparedResponse({ purchaseQuote: quote, ...fields }, checkout),
    );
    renderPage();
    await screen.findByText('오류');
    expect(toastShowMock).toHaveBeenCalledWith('error', expect.stringContaining('준비 응답'));
    expect(screen.queryByRole('checkbox')).not.toBeInTheDocument();
    expect(recordConsent).not.toHaveBeenCalled();
    expect(requestBillingAuthMock).not.toHaveBeenCalled();
  });

  it.each(['before consent', 'during consent', 'other tab'])(
    'abandons stale authorization %s',
    async (change) => {
      prepareBillingAgreementMock.mockResolvedValue(preparedResponse({ purchaseQuote: quote }));
      const expire = () =>
        vi.mocked(Date.now).mockReturnValue(Date.parse('2026-05-16T23:10:00+09:00'));
      recordConsent.mockImplementationOnce(async () => {
        if (change === 'during consent') expire();
        return quote.quoteId;
      });
      renderPage();
      for (const box of await screen.findAllByRole('checkbox')) fireEvent.click(box);
      if (change === 'before consent') expire();
      if (change === 'other tab') localStorage.setItem('accessToken', 'other-member');
      await act(async () => fireEvent.click(screen.getByRole('button', { name: /첫 결제하기/ })));
      expect(recordConsent).toHaveBeenCalledTimes(change === 'during consent' ? 1 : 0);
      expect(requestBillingAuthMock).not.toHaveBeenCalled();
      expect(screen.queryByRole('checkbox')).not.toBeInTheDocument();
    },
  );

  it.each([
    'match',
    'other order',
    'other member',
    'amount',
    'duplicate marker',
    'missing marker',
    'lost storage',
    'expired return',
    'cancelled',
  ])(
    'binds the authentication return to the current member and accepted order quote (%s)',
    async (scenario) => {
      prepareBillingAgreementMock.mockResolvedValue(preparedResponse({ purchaseQuote: quote }));
      const page = renderPage();
      for (const box of await screen.findAllByRole('checkbox')) fireEvent.click(box);
      await act(async () => fireEvent.click(screen.getByRole('button', { name: /첫 결제하기/ })));
      expect(requestBillingAuthMock).toHaveBeenCalledOnce();
      const url = new URL(requestBillingAuthMock.mock.calls[0][0].successUrl);
      expect(url.toString()).not.toContain(quote.quoteId);
      expect(url.searchParams.get('purchase')).toBe('1');
      page.unmount();
      url.searchParams.set('authKey', 'auth-fixture');
      url.searchParams.set('customerKey', 'customer-fixture');
      if (scenario === 'other order') url.searchParams.set('orderId', 'order-2');
      if (scenario === 'other member') authState.user.id = 2;
      if (scenario === 'amount') url.searchParams.set('amount', '10000');
      if (scenario === 'duplicate marker') url.searchParams.append('purchase', '1');
      if (scenario === 'missing marker') url.searchParams.delete('purchase');
      if (scenario === 'lost storage') sessionStorage.clear();
      if (scenario === 'expired return') {
        vi.mocked(Date.now).mockReturnValue(Date.parse('2026-05-16T23:10:00+09:00'));
      }
      if (scenario === 'cancelled') {
        fetchPaymentCommandOutcomeMock.mockResolvedValueOnce({
          purpose: 'SUBSCRIBE',
          orderStatus: 'CANCELLED',
        });
        const failure = renderPage('/subscriptions/checkout/fail' + url.search);
        await screen.findByRole('alert');
        expect(confirmBillingAgreementMock).not.toHaveBeenCalled();
        failure.unmount();
      }
      renderPage(url.pathname + url.search);
      if (scenario === 'match') {
        expect(confirmBillingAgreementMock).toHaveBeenCalledExactlyOnceWith({
          orderId: 'ATS-BILL-1',
          authKey: 'auth-fixture',
          customerKey: 'customer-fixture',
          amount: 9900,
          quoteId: quote.quoteId,
        });
        await waitFor(() => expect(fetchPaymentCommandOutcomeMock).toHaveBeenCalledOnce());
      } else {
        expect(await screen.findByRole('alert')).toHaveTextContent('인증 정보가 올바르지 않습니다');
        if (['other member', 'lost storage', 'expired return'].includes(scenario)) {
          fireEvent.click(screen.getByRole('button', { name: '상태 다시 확인' }));
          await waitFor(() => expect(fetchMyBillingAgreementMock).toHaveBeenCalledOnce());
          if (scenario === 'other member') {
            expect(await screen.findByRole('alert')).toHaveTextContent('작업을 다시 실행하지');
            expect(navigateMock).not.toHaveBeenCalledWith('/subscriptions/manage', {
              replace: true,
            });
          } else {
            await waitFor(() =>
              expect(navigateMock).toHaveBeenCalledWith('/subscriptions/manage', { replace: true }),
            );
          }
        }
        expect(confirmBillingAgreementMock).not.toHaveBeenCalled();
      }
    },
  );

  it('rejects a paid quote in B2 before consent or provider authorization', async () => {
    vi.stubEnv('VITE_APP_MODE', 'b2-test');
    prepareBillingAgreementMock.mockResolvedValue(preparedResponse({ purchaseQuote: quote }));
    renderPage();
    await screen.findByText('오류');
    expect(screen.queryByRole('checkbox')).not.toBeInTheDocument();
    expect(recordConsent).not.toHaveBeenCalled();
    expect(requestBillingAuthMock).not.toHaveBeenCalled();
  });

  it.each(['success', 'mismatch', 'session change', 'failure'])(
    'waits for matching order consent before card auth (%s)',
    async (result) => {
      vi.stubEnv('VITE_APP_MODE', 'full');
      prepareBillingAgreementMock.mockResolvedValue(preparedResponse({ purchaseQuote: quote }));
      let finish!: (value: string) => void;
      const pending = new Promise<string>((resolve) => {
        finish = resolve;
      });
      recordConsent.mockImplementation(async () => {
        const value = await pending;
        if (result === 'failure') throw new Error('failed');
        return value;
      });
      renderPage();
      const boxes = await screen.findAllByRole('checkbox');
      expect(boxes).toHaveLength(6);
      const submit = screen.getByRole('button', { name: '결제수단 등록 및 첫 결제하기' });
      for (const box of boxes) {
        expect(submit).toBeDisabled();
        fireEvent.click(box);
      }
      fireEvent.click(submit);
      fireEvent.click(submit);
      expect(recordConsent).toHaveBeenCalledExactlyOnceWith({
        orderId: 'ATS-BILL-1',
        quoteId: quote.quoteId,
        confirmations: [true, true, true, true, true],
        renewalAccepted: true,
      });
      expect(window.TossPayments).not.toHaveBeenCalled();
      if (result === 'session change') currentSession++;
      await act(async () => finish(result === 'mismatch' ? 'another' : quote.quoteId));
      expect(requestBillingAuthMock).toHaveBeenCalledTimes(result === 'success' ? 1 : 0);
    },
  );

  it('discloses LIVE card re-registration without an immediate charge', async () => {
    vi.stubEnv('VITE_APP_MODE', 'full');
    prepareBillingAgreementMock.mockResolvedValue(
      preparedResponse(
        { purpose: 'BILLING_AGREEMENT', amount: 0 },
        { clientKey: 'live_ck_fixture' },
      ),
    );
    renderPage(
      '/subscriptions/checkout?planId=1&userType=INDIVIDUAL&billingCycle=MONTHLY&purpose=BILLING_AGREEMENT',
    );
    expect(await screen.findByText(/실제 정기결제 카드를 다시 등록합니다/)).toHaveTextContent(
      '0원',
    );
    expect(screen.queryByText(/테스트 환경|실제 첫 결제가 진행됩니다/)).not.toBeInTheDocument();
    expect(screen.getByRole('button', { name: '카드 등록하기' })).toBeEnabled();
    expect(screen.queryByRole('checkbox')).not.toBeInTheDocument();
    expect(screen.queryByText('다음 결제 예정일')).not.toBeInTheDocument();
    expect(window.TossPayments).not.toHaveBeenCalled();
  });

  it('opens Toss billing auth without one-time payment confirm', async () => {
    renderPage();

    await screen.findByText('ATS-BILL-1');
    expect(screen.getByText(/테스트 환경에서 첫 결제/)).toHaveTextContent('실제 청구는 없습니다');
    const submit = screen.getByRole('button', { name: '결제수단 등록 및 첫 결제하기' });
    const checks = screen.getAllByRole('checkbox');
    expect(checks).toHaveLength(5);
    expect(screen.getByText('2026-06-16')).toHaveAttribute('datetime', '2026-06-16');
    expect(screen.getByText('내 구독 → 구독 취소 → 취소 확정')).toBeInTheDocument();
    for (const item of checks) {
      expect(submit).toBeDisabled();
      expect(item).not.toBeChecked();
      fireEvent.click(item);
    }
    for (const item of checks) {
      fireEvent.click(item);
      expect(submit).toBeDisabled();
      fireEvent.click(submit);
      expect(window.TossPayments).not.toHaveBeenCalled();
      fireEvent.click(item);
    }
    expect(submit).toBeEnabled();
    fireEvent.click(submit);

    await waitFor(() => {
      expect(requestBillingAuthMock).toHaveBeenCalledWith({
        method: 'CARD',
        successUrl:
          'http://localhost:5173/subscriptions/checkout/success?orderId=ATS-BILL-1&amount=9900',
        failUrl: 'http://localhost:5173/subscriptions/checkout/fail?orderId=ATS-BILL-1&amount=9900',
      });
    });
  });

  it('prepares payment-method re-registration without an immediate charge label', async () => {
    prepareBillingAgreementMock.mockResolvedValue({
      orderId: 'ATS-BILL-REAUTH',
      provider: 'TOSS',
      purpose: 'BILLING_AGREEMENT',
      agreementStatus: 'READY',
      subscriptionId: 1,
      billingCycle: 'MONTHLY',
      amount: 0,
      currency: 'KRW',
      expiresAt: '2026-05-16T23:10:00',
      checkout: {
        type: 'TOSS_BILLING_AUTH',
        clientKey: 'test_ck_billing',
        customerKey: 'ats_billing_customer_1',
        successUrl: 'http://localhost:5173/subscriptions/checkout/success',
        failUrl: 'http://localhost:5173/subscriptions/checkout/fail',
        method: 'CARD',
      },
    });
    fetchSubscriptionPlansMock.mockResolvedValue([
      {
        id: 1,
        name: 'STANDARD',
        description: 'Starter',
        userType: 'INDIVIDUAL',
        priceMonthly: 9900,
        priceYearly: 99000,
        downloadPerDay: 5,
        maxWhitelistChannels: 1,
        maxPlaylists: 3,
        isActive: true,
      },
      {
        id: 2,
        name: 'PREMIUM',
        description: 'Premium',
        userType: 'INDIVIDUAL',
        priceMonthly: 29900,
        priceYearly: 299000,
        downloadPerDay: 50,
        maxWhitelistChannels: 10,
        maxPlaylists: 20,
        isActive: true,
      },
    ]);

    renderPage(
      '/subscriptions/checkout?planId=1&userType=INDIVIDUAL&billingCycle=MONTHLY&purpose=BILLING_AGREEMENT',
    );

    await waitFor(() => {
      expect(prepareBillingAgreementMock).toHaveBeenCalledWith(
        {
          subscriptionId: 1,
          billingCycle: 'MONTHLY',
          purpose: 'BILLING_AGREEMENT',
        },
        expect.any(String),
      );
    });

    await screen.findByText('결제수단 등록');
    expect(screen.getByText(/테스트 환경에서 카드 재등록/)).toHaveTextContent(
      '실제 청구는 없습니다',
    );
    expect(screen.getByText('즉시 결제 없음')).toBeInTheDocument();

    fireEvent.click(screen.getByRole('button', { name: '카드 등록하기' }));

    await waitFor(() => {
      expect(requestBillingAuthMock).toHaveBeenCalledWith({
        method: 'CARD',
        successUrl:
          'http://localhost:5173/subscriptions/checkout/success?orderId=ATS-BILL-REAUTH&amount=0&purpose=BILLING_AGREEMENT',
        failUrl:
          'http://localhost:5173/subscriptions/checkout/fail?orderId=ATS-BILL-REAUTH&amount=0&purpose=BILLING_AGREEMENT',
      });
    });
  });

  it('keeps upgrade context visible while re-registering a payment method', async () => {
    fetchSubscriptionPlansMock.mockResolvedValue([
      {
        id: 1,
        name: 'STANDARD',
        description: 'Starter',
        userType: 'INDIVIDUAL',
        priceMonthly: 9900,
        priceYearly: 99000,
        downloadPerDay: 5,
        maxWhitelistChannels: 1,
        maxPlaylists: 3,
        isActive: true,
      },
      {
        id: 2,
        name: 'PREMIUM',
        description: 'Premium',
        userType: 'INDIVIDUAL',
        priceMonthly: 29900,
        priceYearly: 299000,
        downloadPerDay: 50,
        maxWhitelistChannels: 10,
        maxPlaylists: 20,
        isActive: true,
      },
    ]);
    prepareBillingAgreementMock.mockResolvedValue({
      orderId: 'ATS-BILL-REAUTH',
      provider: 'TOSS',
      purpose: 'BILLING_AGREEMENT',
      agreementStatus: 'READY',
      subscriptionId: 1,
      billingCycle: 'MONTHLY',
      amount: 0,
      currency: 'KRW',
      expiresAt: '2026-05-16T23:10:00',
      checkout: {
        type: 'TOSS_BILLING_AUTH',
        clientKey: 'test_ck_billing',
        customerKey: 'ats_billing_customer_1',
        successUrl: 'http://localhost:5173/subscriptions/checkout/success',
        failUrl: 'http://localhost:5173/subscriptions/checkout/fail',
        method: 'CARD',
      },
    });

    renderPage(
      '/subscriptions/checkout?planId=1&userType=INDIVIDUAL&billingCycle=MONTHLY&purpose=BILLING_AGREEMENT&returnPlanId=2&returnUserType=INDIVIDUAL&returnBillingCycle=YEARLY&returnAmount=99726',
    );

    await screen.findByText('등록 후 이어갈 플랜 변경');
    expect(screen.getByText('즉시 결제 없음')).toBeInTheDocument();
    expect(screen.getByText('PREMIUM')).toBeInTheDocument();
    expect(screen.getByText('연간')).toBeInTheDocument();
    expect(screen.getByText('₩99,726')).toBeInTheDocument();

    fireEvent.click(screen.getByRole('button', { name: '카드 등록하기' }));

    await waitFor(() => {
      expect(requestBillingAuthMock).toHaveBeenCalledWith({
        method: 'CARD',
        successUrl:
          'http://localhost:5173/subscriptions/checkout/success?orderId=ATS-BILL-REAUTH&amount=0&purpose=BILLING_AGREEMENT&returnPlanId=2&returnUserType=INDIVIDUAL&returnBillingCycle=YEARLY&returnAmount=99726',
        failUrl:
          'http://localhost:5173/subscriptions/checkout/fail?orderId=ATS-BILL-REAUTH&amount=0&purpose=BILLING_AGREEMENT&returnPlanId=2&returnUserType=INDIVIDUAL&returnBillingCycle=YEARLY&returnAmount=99726',
      });
    });
  });

  it.each([
    [
      'missing plan ID',
      '/subscriptions/checkout?userType=INDIVIDUAL&billingCycle=MONTHLY&purpose=SUBSCRIBE',
    ],
    [
      'malformed plan ID',
      '/subscriptions/checkout?planId=not-a-number&userType=INDIVIDUAL&billingCycle=MONTHLY&purpose=SUBSCRIBE',
    ],
    ['missing audience', '/subscriptions/checkout?planId=1&billingCycle=MONTHLY&purpose=SUBSCRIBE'],
    [
      'unsupported audience',
      '/subscriptions/checkout?planId=1&userType=ADMIN&billingCycle=MONTHLY&purpose=SUBSCRIBE',
    ],
    [
      'missing billing cycle',
      '/subscriptions/checkout?planId=1&userType=INDIVIDUAL&purpose=SUBSCRIBE',
    ],
    [
      'unsupported billing cycle',
      '/subscriptions/checkout?planId=1&userType=INDIVIDUAL&billingCycle=WEEKLY&purpose=SUBSCRIBE',
    ],
    [
      'missing purpose',
      '/subscriptions/checkout?planId=1&userType=INDIVIDUAL&billingCycle=MONTHLY',
    ],
    [
      'unsupported purpose',
      '/subscriptions/checkout?planId=1&userType=INDIVIDUAL&billingCycle=MONTHLY&purpose=UPGRADE',
    ],
    [
      'duplicate plan ID',
      '/subscriptions/checkout?planId=1&planId=2&userType=INDIVIDUAL&billingCycle=MONTHLY&purpose=SUBSCRIBE',
    ],
    [
      'duplicate audience',
      '/subscriptions/checkout?planId=1&userType=INDIVIDUAL&userType=BUSINESS&billingCycle=MONTHLY&purpose=SUBSCRIBE',
    ],
    [
      'duplicate billing cycle',
      '/subscriptions/checkout?planId=1&userType=INDIVIDUAL&billingCycle=MONTHLY&billingCycle=YEARLY&purpose=SUBSCRIBE',
    ],
    [
      'duplicate purpose',
      '/subscriptions/checkout?planId=1&userType=INDIVIDUAL&billingCycle=MONTHLY&purpose=SUBSCRIBE&purpose=BILLING_AGREEMENT',
    ],
  ])('rejects a %s route before prepare', async (_label, path) => {
    renderPage(path);

    await waitFor(() => expect(toastShowMock).toHaveBeenCalled());
    expect(fetchSubscriptionPlansMock).not.toHaveBeenCalled();
    expect(prepareBillingAgreementMock).not.toHaveBeenCalled();
    expect(requestBillingAuthMock).not.toHaveBeenCalled();
  });

  it.each([
    ['INDIVIDUAL', 'BUSINESS'],
    ['BUSINESS', 'INDIVIDUAL'],
  ] as const)(
    'rejects authenticated %s against route audience %s before prepare',
    async (authenticatedUserType, routeUserType) => {
      authState.user.userType = authenticatedUserType;

      renderPage(
        `/subscriptions/checkout?planId=1&userType=${routeUserType}&billingCycle=MONTHLY&purpose=SUBSCRIBE`,
      );

      await waitFor(() => expect(toastShowMock).toHaveBeenCalled());
      expect(fetchSubscriptionPlansMock).not.toHaveBeenCalled();
      expect(prepareBillingAgreementMock).not.toHaveBeenCalled();
      expect(requestBillingAuthMock).not.toHaveBeenCalled();
    },
  );

  it('resolves an exact plan ID instead of a duplicate cross-audience name', async () => {
    fetchSubscriptionPlansMock.mockResolvedValue([
      {
        id: 2,
        name: 'STANDARD',
        description: 'Business duplicate',
        userType: 'BUSINESS',
        priceMonthly: 19900,
        priceYearly: 199000,
        downloadPerDay: 10,
        maxWhitelistChannels: 2,
        maxPlaylists: 5,
        isActive: true,
      },
      {
        id: 1,
        name: 'STANDARD',
        description: 'Individual exact plan',
        userType: 'INDIVIDUAL',
        priceMonthly: 9900,
        priceYearly: 99000,
        downloadPerDay: 5,
        maxWhitelistChannels: 1,
        maxPlaylists: 3,
        isActive: true,
      },
    ]);

    renderPage();

    await waitFor(() => {
      expect(fetchSubscriptionPlansMock).toHaveBeenCalledWith('INDIVIDUAL');
      expect(prepareBillingAgreementMock).toHaveBeenCalledWith(
        {
          subscriptionId: 1,
          billingCycle: 'MONTHLY',
          purpose: 'SUBSCRIBE',
        },
        expect.any(String),
      );
    });
  });

  it('rejects a missing exact plan ID before prepare', async () => {
    renderPage(
      '/subscriptions/checkout?planId=99&userType=INDIVIDUAL&billingCycle=MONTHLY&purpose=SUBSCRIBE',
    );

    await waitFor(() => expect(toastShowMock).toHaveBeenCalled());
    expect(fetchSubscriptionPlansMock).toHaveBeenCalledWith('INDIVIDUAL');
    expect(prepareBillingAgreementMock).not.toHaveBeenCalled();
    expect(requestBillingAuthMock).not.toHaveBeenCalled();
  });

  it('rejects an exact plan whose audience disagrees with the route', async () => {
    fetchSubscriptionPlansMock.mockResolvedValue([
      {
        id: 1,
        name: 'STANDARD',
        description: 'Business duplicate',
        userType: 'BUSINESS',
        priceMonthly: 19900,
        priceYearly: 199000,
        downloadPerDay: 10,
        maxWhitelistChannels: 2,
        maxPlaylists: 5,
        isActive: true,
      },
    ]);

    renderPage();

    await waitFor(() => expect(toastShowMock).toHaveBeenCalled());
    expect(prepareBillingAgreementMock).not.toHaveBeenCalled();
    expect(requestBillingAuthMock).not.toHaveBeenCalled();
  });

  it.each([
    [
      'missing return plan ID',
      '/subscriptions/checkout?planId=1&userType=INDIVIDUAL&billingCycle=MONTHLY&purpose=BILLING_AGREEMENT&returnUserType=INDIVIDUAL&returnBillingCycle=YEARLY',
    ],
    [
      'malformed return plan ID',
      '/subscriptions/checkout?planId=1&userType=INDIVIDUAL&billingCycle=MONTHLY&purpose=BILLING_AGREEMENT&returnPlanId=invalid&returnUserType=INDIVIDUAL&returnBillingCycle=YEARLY',
    ],
    [
      'unknown return plan ID',
      '/subscriptions/checkout?planId=1&userType=INDIVIDUAL&billingCycle=MONTHLY&purpose=BILLING_AGREEMENT&returnPlanId=99&returnUserType=INDIVIDUAL&returnBillingCycle=YEARLY',
    ],
    [
      'missing return billing cycle',
      '/subscriptions/checkout?planId=1&userType=INDIVIDUAL&billingCycle=MONTHLY&purpose=BILLING_AGREEMENT&returnPlanId=1&returnUserType=INDIVIDUAL',
    ],
    [
      'unsupported return billing cycle',
      '/subscriptions/checkout?planId=1&userType=INDIVIDUAL&billingCycle=MONTHLY&purpose=BILLING_AGREEMENT&returnPlanId=1&returnUserType=INDIVIDUAL&returnBillingCycle=WEEKLY',
    ],
    [
      'mismatched return audience',
      '/subscriptions/checkout?planId=1&userType=INDIVIDUAL&billingCycle=MONTHLY&purpose=BILLING_AGREEMENT&returnPlanId=1&returnUserType=BUSINESS&returnBillingCycle=YEARLY',
    ],
    [
      'negative return amount',
      '/subscriptions/checkout?planId=1&userType=INDIVIDUAL&billingCycle=MONTHLY&purpose=BILLING_AGREEMENT&returnPlanId=1&returnUserType=INDIVIDUAL&returnBillingCycle=YEARLY&returnAmount=-1',
    ],
    [
      'duplicate return amount',
      '/subscriptions/checkout?planId=1&userType=INDIVIDUAL&billingCycle=MONTHLY&purpose=BILLING_AGREEMENT&returnPlanId=1&returnUserType=INDIVIDUAL&returnBillingCycle=YEARLY&returnAmount=1&returnAmount=2',
    ],
    [
      'return context for initial subscription',
      '/subscriptions/checkout?planId=1&userType=INDIVIDUAL&billingCycle=MONTHLY&purpose=SUBSCRIBE&returnPlanId=1&returnUserType=INDIVIDUAL&returnBillingCycle=YEARLY',
    ],
  ])('rejects %s before prepare', async (_label, path) => {
    renderPage(path);

    await waitFor(() => expect(toastShowMock).toHaveBeenCalled());
    expect(prepareBillingAgreementMock).not.toHaveBeenCalled();
    expect(requestBillingAuthMock).not.toHaveBeenCalled();
  });

  it.each([
    ['blank order ID', () => preparedResponse({ orderId: ' ' })],
    ['plan ID', () => preparedResponse({ subscriptionId: 2 })],
    ['billing cycle', () => preparedResponse({ billingCycle: 'YEARLY' })],
    ['purpose', () => preparedResponse({ purpose: 'BILLING_AGREEMENT' })],
    ['amount', () => preparedResponse({ amount: 0 })],
    ['non-number amount', () => preparedResponse({ amount: '9900' })],
    ['fractional amount', () => preparedResponse({ amount: 9900.5 })],
    ['unsafe amount', () => preparedResponse({ amount: Number.MAX_SAFE_INTEGER + 1 })],
    ['negative amount', () => preparedResponse({ amount: -9900 })],
    ['provider', () => preparedResponse({ provider: 'OTHER' })],
    ['currency', () => preparedResponse({ currency: 'USD' })],
    [
      'missing expiry',
      () => {
        const response = preparedResponse();
        delete response.expiresAt;
        return response;
      },
    ],
    ['blank expiry', () => preparedResponse({ expiresAt: ' ' })],
    ['missing renewal date', () => preparedResponse({ expectedNextBillingDate: null })],
    ['impossible renewal date', () => preparedResponse({ expectedNextBillingDate: '2027-02-29' })],
    ['malformed expiry', () => preparedResponse({ expiresAt: 'not-a-timestamp' })],
    ['checkout type', () => preparedResponse({}, { type: 'OTHER' })],
    ['checkout method', () => preparedResponse({}, { method: 'TRANSFER' })],
    ['client key', () => preparedResponse({}, { clientKey: ' ' })],
    ['unrecognized mode', () => preparedResponse({}, { clientKey: 'demo_ck_fixture' })],
    ['server key role', () => preparedResponse({}, { clientKey: 'live_sk_fixture' })],
    ['missing client key body', () => preparedResponse({}, { clientKey: 'test_ck_' })],
    ['embedded whitespace', () => preparedResponse({}, { clientKey: 'live_ck_bad value' })],
    ['missing checkout', () => preparedResponse({ checkout: null })],
    ['inactive agreement', () => preparedResponse({ agreementStatus: 'SUSPENDED' })],
    ['customer key', () => preparedResponse({}, { customerKey: '' })],
    ['success URL', () => preparedResponse({}, { successUrl: '' })],
    ['fail URL', () => preparedResponse({}, { failUrl: '' })],
    [
      'non-http success URL',
      () => preparedResponse({}, { successUrl: 'ftp://callback.test/success' }),
    ],
    ['invalid success URL', () => preparedResponse({}, { successUrl: 'not an absolute URL' })],
    ['non-http fail URL', () => preparedResponse({}, { failUrl: 'javascript:alert(1)' })],
    ['invalid fail URL', () => preparedResponse({}, { failUrl: '://invalid' })],
  ])('disables billing auth when the prepare response has invalid %s', async (_label, response) => {
    prepareBillingAgreementMock.mockResolvedValue(response());

    renderPage();

    await waitFor(() => expect(toastShowMock).toHaveBeenCalled());
    const buttons = screen.getAllByRole('button');
    const billingAuthButton = buttons[buttons.length - 1];
    expect(billingAuthButton).toBeDisabled();
    expect(
      screen.queryByText(/테스트 환경|실제 첫 결제가 진행됩니다|실제 정기결제 카드/),
    ).not.toBeInTheDocument();
    fireEvent.click(billingAuthButton);
    expect(window.TossPayments).not.toHaveBeenCalled();
    expect(requestBillingAuthMock).not.toHaveBeenCalled();
  });

  it('rejects a nonzero billing-agreement response amount before SDK auth', async () => {
    prepareBillingAgreementMock.mockResolvedValue(
      preparedResponse({
        orderId: 'ATS-BILL-REAUTH',
        purpose: 'BILLING_AGREEMENT',
        amount: 1,
      }),
    );

    renderPage(
      '/subscriptions/checkout?planId=1&userType=INDIVIDUAL&billingCycle=MONTHLY&purpose=BILLING_AGREEMENT',
    );

    await waitFor(() => expect(toastShowMock).toHaveBeenCalled());
    const buttons = screen.getAllByRole('button');
    expect(buttons[buttons.length - 1]).toBeDisabled();
    expect(requestBillingAuthMock).not.toHaveBeenCalled();
  });

  it('does not prepare checkout for upgrade route', async () => {
    renderPage(
      '/subscriptions/checkout?planId=1&userType=INDIVIDUAL&billingCycle=MONTHLY&purpose=UPGRADE',
    );

    await screen.findByText('플랜 변경은 내 구독 화면에서 변경 내역을 확인한 뒤 진행해주세요.');
    expect(prepareBillingAgreementMock).not.toHaveBeenCalled();
  });

  it.each([
    [
      'missing order ID',
      '/subscriptions/checkout/success?authKey=auth-key&customerKey=customer&amount=9900',
    ],
    [
      'blank order ID',
      '/subscriptions/checkout/success?orderId=%20&authKey=auth-key&customerKey=customer&amount=9900',
    ],
    [
      'partial authentication keys',
      '/subscriptions/checkout/success?orderId=order&authKey=auth-key&amount=9900',
    ],
    [
      'duplicate authentication key',
      '/subscriptions/checkout/success?orderId=order&authKey=first&authKey=second&customerKey=customer&amount=9900',
    ],
    [
      'unsupported purpose',
      '/subscriptions/checkout/success?orderId=order&authKey=auth-key&customerKey=customer&amount=9900&purpose=UPGRADE',
    ],
  ])('rejects %s callback state without API invocation', async (_label, path) => {
    renderPage(path);

    expect(await screen.findByText('자동결제 인증 정보가 올바르지 않습니다.')).toBeInTheDocument();
    expect(screen.queryByRole('button', { name: '상태 다시 확인' })).not.toBeInTheDocument();
    expect(fetchSubscriptionPlansMock).not.toHaveBeenCalled();
    expect(prepareBillingAgreementMock).not.toHaveBeenCalled();
    expect(confirmBillingAgreementMock).not.toHaveBeenCalled();
    expect(fetchPaymentCommandOutcomeMock).not.toHaveBeenCalled();
    expect(fetchMySubscriptionMock).not.toHaveBeenCalled();
    expect(fetchMyBillingAgreementMock).not.toHaveBeenCalled();
  });

  it('confirms Toss billing success redirect with authKey', async () => {
    renderPage(
      '/subscriptions/checkout/success?authKey=auth-key&customerKey=ats_billing_customer_1&orderId=ATS-BILL-1&amount=9900',
    );

    await waitFor(() => {
      expect(confirmBillingAgreementMock).toHaveBeenCalledWith({
        orderId: 'ATS-BILL-1',
        authKey: 'auth-key',
        customerKey: 'ats_billing_customer_1',
        amount: 9900,
      });
    });
    expect(navigateMock).toHaveBeenCalledWith('/subscriptions/manage', { replace: true });
    expect(confirmBillingAgreementMock).toHaveBeenCalledTimes(1);
    expect(fetchMySubscriptionMock).toHaveBeenCalledTimes(1);
    expect(fetchMyBillingAgreementMock).toHaveBeenCalledTimes(1);
  });

  it('keeps a successful confirm as RELOAD_FAILED until canonical reads succeed', async () => {
    fetchMySubscriptionMock.mockRejectedValueOnce(new Error('reload unavailable'));

    renderPage(
      '/subscriptions/checkout/success?authKey=auth-key&customerKey=ats_billing_customer_1&orderId=ATS-BILL-1&amount=9900',
    );

    expect(
      await screen.findByText(
        '\uC694\uCCAD\uC740 \uC644\uB8CC\uB418\uC5C8\uC9C0\uB9CC \uCD5C\uC2E0 \uAD6C\uB3C5 \uC815\uBCF4\uB97C \uBD88\uB7EC\uC624\uC9C0 \uBABB\uD588\uC2B5\uB2C8\uB2E4.',
      ),
    ).toBeInTheDocument();
    expect(navigateMock).not.toHaveBeenCalledWith('/subscriptions/manage', { replace: true });
    expect(confirmBillingAgreementMock).toHaveBeenCalledTimes(1);

    fetchMySubscriptionMock.mockResolvedValueOnce({
      id: 100,
      userId: 1,
      subscription: { id: 1, name: 'STANDARD', userType: 'INDIVIDUAL' },
      billingCycle: 'MONTHLY',
      status: 'ACTIVE',
    });
    fireEvent.click(screen.getByRole('button', { name: '\uC0C1\uD0DC \uB2E4\uC2DC \uD655\uC778' }));

    await waitFor(() => {
      expect(navigateMock).toHaveBeenCalledWith('/subscriptions/manage', { replace: true });
    });
    expect(confirmBillingAgreementMock).toHaveBeenCalledTimes(1);
  });

  it('recovers a lost confirm response through DONE outcome and canonical reads only', async () => {
    confirmBillingAgreementMock.mockRejectedValueOnce(new Error('response lost'));

    renderPage(
      '/subscriptions/checkout/success?authKey=auth-key&customerKey=ats_billing_customer_1&orderId=ATS-BILL-1&amount=9900',
    );

    await waitFor(() => {
      expect(navigateMock).toHaveBeenCalledWith('/subscriptions/manage', { replace: true });
    });
    expect(confirmBillingAgreementMock).toHaveBeenCalledTimes(1);
    expect(fetchPaymentCommandOutcomeMock).toHaveBeenCalledTimes(1);
    expect(fetchMySubscriptionMock).toHaveBeenCalledTimes(1);
    expect(fetchMyBillingAgreementMock).toHaveBeenCalledTimes(1);
  });

  it('recovers a refreshed sanitized callback through reads without secret query keys', async () => {
    renderPage('/subscriptions/checkout/success?orderId=ATS-BILL-1&amount=9900');

    await waitFor(() => {
      expect(navigateMock).toHaveBeenCalledWith('/subscriptions/manage', { replace: true });
    });
    expect(confirmBillingAgreementMock).not.toHaveBeenCalled();
    expect(fetchPaymentCommandOutcomeMock).toHaveBeenCalledTimes(1);
    expect(fetchMySubscriptionMock).toHaveBeenCalledTimes(1);
    expect(fetchMyBillingAgreementMock).toHaveBeenCalledTimes(1);
  });

  it.each(['FAILED', 'CANCELLED', 'EXPIRED'] as const)(
    'proves a fail callback as FAILED only from terminal %s outcome',
    async (orderStatus) => {
      fetchPaymentCommandOutcomeMock.mockResolvedValueOnce({
        purpose: 'SUBSCRIBE',
        orderStatus,
        userSubscriptionId: null,
        targetSubscriptionId: 1,
        targetBillingCycle: 'MONTHLY',
      });

      renderPage(
        '/subscriptions/checkout/fail?authKey=secret-auth&customerKey=secret-customer&orderId=ATS-BILL-1&amount=9900&message=untrusted-message',
      );

      expect(
        await screen.findByText(
          '\uC694\uCCAD\uC774 \uC644\uB8CC\uB418\uC9C0 \uC54A\uC558\uC2B5\uB2C8\uB2E4.',
        ),
      ).toBeInTheDocument();
      expect(screen.queryByText('untrusted-message')).not.toBeInTheDocument();
      expect(fetchPaymentCommandOutcomeMock).toHaveBeenCalledWith('ATS-BILL-1');
      expect(confirmBillingAgreementMock).not.toHaveBeenCalled();
      expect(fetchMySubscriptionMock).not.toHaveBeenCalled();
      expect(fetchMyBillingAgreementMock).not.toHaveBeenCalled();
      expect(navigateMock).toHaveBeenCalledWith(expect.not.stringContaining('authKey'), {
        replace: true,
      });
      expect(navigateMock).toHaveBeenCalledWith(expect.not.stringContaining('customerKey'), {
        replace: true,
      });
    },
  );

  it('explains a reported unsupported card without authorizing a replay', async () => {
    fetchPaymentCommandOutcomeMock.mockResolvedValue({
      purpose: 'SUBSCRIBE',
      orderStatus: 'IN_PROGRESS',
    });
    renderPage(
      '/subscriptions/checkout/fail?orderId=ATS-BILL-1&code=NOT_SUPPORTED_CARD_TYPE&message=untrusted-message',
    );
    expect(await screen.findByText(/이 상점에서 지원하지 않는 카드 종류/)).toBeInTheDocument();
    expect(screen.getByRole('alert')).toHaveTextContent('작업을 다시 실행하지 말고');
    expect(screen.queryByText(/untrusted-message/)).not.toBeInTheDocument();
    expect(confirmBillingAgreementMock).not.toHaveBeenCalled();
    expect(prepareBillingAgreementMock).not.toHaveBeenCalled();
  });

  it.each(['DONE', 'IN_PROGRESS'])(
    'suppresses the card hint if the %s outcome belongs to another purpose',
    async (orderStatus) => {
      fetchPaymentCommandOutcomeMock.mockResolvedValueOnce({ purpose: 'SUBSCRIBE', orderStatus });
      renderPage(
        '/subscriptions/checkout/fail?orderId=ATS-BILL-1&code=NOT_SUPPORTED_CARD_TYPE&purpose=BILLING_AGREEMENT',
      );
      expect(await screen.findByRole('alert')).toHaveTextContent('작업을 다시 실행하지 말고');
      expect(screen.queryByText(/지원하지 않는 카드 종류/)).not.toBeInTheDocument();
      expect(fetchMySubscriptionMock).not.toHaveBeenCalled();
      expect(confirmBillingAgreementMock).not.toHaveBeenCalled();
      expect(navigateMock).not.toHaveBeenCalled();
    },
  );

  it.each(['orderId=first&orderId=second', 'orderId=first&purpose=invalid'])(
    'never offers a status lookup for malformed failure context %s',
    async (query) => {
      renderPage('/subscriptions/checkout/fail?code=NOT_SUPPORTED_CARD_TYPE&' + query);
      expect(await screen.findByRole('alert')).toHaveTextContent('인증 정보가 올바르지 않습니다');
      expect(screen.queryByRole('button', { name: '상태 다시 확인' })).not.toBeInTheDocument();
      expect(screen.queryByText(/지원하지 않는 카드 종류/)).not.toBeInTheDocument();
      expect(fetchPaymentCommandOutcomeMock).not.toHaveBeenCalled();
    },
  );

  it('rechecks a valid pending failure redirect without sending another approval', async () => {
    fetchPaymentCommandOutcomeMock.mockResolvedValueOnce({
      purpose: 'SUBSCRIBE',
      orderStatus: 'IN_PROGRESS',
    });
    renderPage('/subscriptions/checkout/fail?orderId=ATS-BILL-1&code=NOT_SUPPORTED_CARD_TYPE');
    fireEvent.click(await screen.findByRole('button', { name: '상태 다시 확인' }));
    await waitFor(() =>
      expect(navigateMock).toHaveBeenCalledWith('/subscriptions/manage', { replace: true }),
    );
    expect(fetchPaymentCommandOutcomeMock).toHaveBeenCalledTimes(2);
    expect(prepareBillingAgreementMock).not.toHaveBeenCalled();
    expect(confirmBillingAgreementMock).not.toHaveBeenCalled();
  });

  it.each(['READY', 'PROCESSING', 'FAILED', 'UNREADABLE', 'NO_ORDER'])(
    'shows an unverified card hint without changing the %s outcome or replaying mutations',
    async (status) => {
      fetchPaymentCommandOutcomeMock.mockResolvedValue({
        purpose: 'SUBSCRIBE',
        orderStatus: status,
      });
      if (status === 'UNREADABLE') {
        fetchPaymentCommandOutcomeMock.mockRejectedValue(new Error('unavailable'));
      }
      renderPage(
        `/subscriptions/checkout/fail?code=INVALID_CARD_NUMBER&message=raw-provider-message${
          status === 'NO_ORDER' ? '' : '&orderId=ATS-BILL-1'
        }&planId=1&userType=INDIVIDUAL&billingCycle=MONTHLY&purpose=SUBSCRIBE`,
      );

      expect(
        await screen.findByText(/카드 등록 화면에서 카드번호 오류가 전달되었습니다/),
      ).toHaveTextContent('결제 완료 여부는 상태 확인이 필요합니다.');
      expect(screen.queryByText('raw-provider-message')).not.toBeInTheDocument();
      expect(screen.getByRole('alert')).toHaveTextContent(
        status === 'FAILED' ? '요청이 완료되지 않았습니다.' : '작업을 다시 실행하지 말고',
      );
      if (status !== 'FAILED' && status !== 'NO_ORDER') {
        fireEvent.click(screen.getByRole('button', { name: '상태 다시 확인' }));
        await waitFor(() => expect(fetchPaymentCommandOutcomeMock).toHaveBeenCalledTimes(2));
      }
      fireEvent.click(await screen.findByRole('button', { name: '플랜 선택으로 돌아가기' }));
      expect(navigateMock).toHaveBeenCalledWith('/subscriptions');
      expect(prepareBillingAgreementMock).not.toHaveBeenCalled();
      expect(confirmBillingAgreementMock).not.toHaveBeenCalled();
      expect(requestBillingAuthMock).not.toHaveBeenCalled();
      expect(sessionStorage.length).toBe(0);
    },
  );

  it.each([
    '',
    'code=',
    'code=UNRECOGNIZED',
    'code=NOT_SUPPORTED_CARD_TYPE&code=INVALID_CARD_NUMBER',
    'code=%20NOT_SUPPORTED_CARD_TYPE',
    'code=INVALID_CARD_NUMBER&code=INVALID_CARD_NUMBER',
    'code=INVALID_CARD_NUMBER&code=',
    'code=%20INVALID_CARD_NUMBER',
    'code=INVALID_CARD_NUMBER%00',
    'code=%E0%A4%A',
    'code=__proto__',
  ])('ignores non-allowlisted or malformed failure code query: %s', async (query) => {
    fetchPaymentCommandOutcomeMock.mockResolvedValue({
      purpose: 'SUBSCRIBE',
      orderStatus: 'PROCESSING',
    });
    renderPage(`/subscriptions/checkout/fail?orderId=ATS-BILL-1&${query}`);
    expect(await screen.findByRole('alert')).toHaveTextContent('작업을 다시 실행하지 말고');
    expect(screen.queryByText(/이 상점에서 지원하지 않는 카드 종류/)).not.toBeInTheDocument();
    expect(
      screen.queryByText(/카드 등록 화면에서 카드번호 오류가 전달되었습니다/),
    ).not.toBeInTheDocument();
    expect(confirmBillingAgreementMock).not.toHaveBeenCalled();
    expect(prepareBillingAgreementMock).not.toHaveBeenCalled();
  });

  it.each([
    ['INVALID_CARD_NUMBER', true],
    ['INVALID_CARD_NUMBER', false],
    ['NOT_SUPPORTED_CARD_TYPE', true],
    ['NOT_SUPPORTED_CARD_TYPE', false],
  ])('prioritizes DONE over the %s hint with canonical match %s', async (code, matches) => {
    if (!matches) fetchMySubscriptionMock.mockRejectedValue(new Error('reload failed'));
    renderPage(`/subscriptions/checkout/fail?orderId=ATS-BILL-1&code=${code}`);
    if (matches) {
      await waitFor(() =>
        expect(navigateMock).toHaveBeenCalledWith('/subscriptions/manage', { replace: true }),
      );
    } else {
      expect(await screen.findByRole('alert')).toHaveTextContent('작업을 다시 실행하지 말고');
    }
    expect(screen.queryByText(/카드번호 오류|지원하지 않는 카드 종류/)).not.toBeInTheDocument();
    expect(confirmBillingAgreementMock).not.toHaveBeenCalled();
    expect(prepareBillingAgreementMock).not.toHaveBeenCalled();
  });

  it('uses bounded failure copy when the provider message is blank', async () => {
    fetchPaymentCommandOutcomeMock.mockResolvedValueOnce({
      purpose: 'SUBSCRIBE',
      orderStatus: 'FAILED',
      userSubscriptionId: null,
      targetSubscriptionId: 1,
      targetBillingCycle: 'MONTHLY',
    });

    renderPage('/subscriptions/checkout/fail?orderId=ATS-BILL-1&message=');

    expect(
      await screen.findByText(
        '\uC694\uCCAD\uC774 \uC644\uB8CC\uB418\uC9C0 \uC54A\uC558\uC2B5\uB2C8\uB2E4.',
      ),
    ).toBeInTheDocument();
    expect(screen.queryByText('message')).not.toBeInTheDocument();
    expect(confirmBillingAgreementMock).not.toHaveBeenCalled();
    expect(prepareBillingAgreementMock).not.toHaveBeenCalled();
  });

  it('does not invoke APIs for a fail callback without an order ID', async () => {
    renderPage('/subscriptions/checkout/fail?message=provider-failure');
    expect(await screen.findByRole('alert')).toHaveTextContent('내 구독');
    expect(screen.queryByRole('button', { name: '상태 다시 확인' })).not.toBeInTheDocument();

    expect(screen.queryByText('provider-failure')).not.toBeInTheDocument();
    expect(fetchSubscriptionPlansMock).not.toHaveBeenCalled();
    expect(prepareBillingAgreementMock).not.toHaveBeenCalled();
    expect(confirmBillingAgreementMock).not.toHaveBeenCalled();
    expect(fetchPaymentCommandOutcomeMock).not.toHaveBeenCalled();
    expect(fetchMySubscriptionMock).not.toHaveBeenCalled();
    expect(fetchMyBillingAgreementMock).not.toHaveBeenCalled();
  });

  it('keeps a fail callback UNKNOWN for a nonterminal outcome', async () => {
    fetchPaymentCommandOutcomeMock.mockResolvedValueOnce({
      purpose: 'SUBSCRIBE',
      orderStatus: 'PROCESSING',
      userSubscriptionId: null,
      targetSubscriptionId: 1,
      targetBillingCycle: 'MONTHLY',
    });

    renderPage('/subscriptions/checkout/fail?orderId=ATS-BILL-1&message=untrusted-message');

    expect(
      await screen.findByText(
        '\uCC98\uB9AC\uAC00 \uC774\uBBF8 \uC644\uB8CC\uB418\uC5C8\uC744 \uC218 \uC788\uC2B5\uB2C8\uB2E4. \uC791\uC5C5\uC744 \uB2E4\uC2DC \uC2E4\uD589\uD558\uC9C0 \uB9D0\uACE0 \uC0C1\uD0DC\uB97C \uB2E4\uC2DC \uD655\uC778\uD574\uC8FC\uC138\uC694.',
      ),
    ).toBeInTheDocument();
    expect(screen.queryByText('untrusted-message')).not.toBeInTheDocument();
    expect(confirmBillingAgreementMock).not.toHaveBeenCalled();
    expect(fetchMySubscriptionMock).not.toHaveBeenCalled();
    expect(fetchMyBillingAgreementMock).not.toHaveBeenCalled();
  });

  it('commits a fail callback from DONE outcome and matching canonical reads without mutation', async () => {
    fetchPaymentCommandOutcomeMock.mockResolvedValueOnce({
      purpose: 'SUBSCRIBE',
      orderStatus: 'DONE',
      userSubscriptionId: 100,
      targetSubscriptionId: 1,
      targetBillingCycle: 'MONTHLY',
    });

    renderPage('/subscriptions/checkout/fail?orderId=ATS-BILL-1&message=untrusted-message');

    await waitFor(() => {
      expect(navigateMock).toHaveBeenCalledWith('/subscriptions/manage', { replace: true });
    });
    expect(fetchPaymentCommandOutcomeMock).toHaveBeenCalledWith('ATS-BILL-1');
    expect(fetchMySubscriptionMock).toHaveBeenCalledTimes(1);
    expect(fetchMyBillingAgreementMock).toHaveBeenCalledTimes(1);
    expect(confirmBillingAgreementMock).not.toHaveBeenCalled();
  });

  it.each([null, 999])(
    'keeps a DONE callback UNKNOWN when outcome aggregate ID is %s',
    async (userSubscriptionId) => {
      fetchPaymentCommandOutcomeMock.mockResolvedValueOnce({
        purpose: 'SUBSCRIBE',
        orderStatus: 'DONE',
        userSubscriptionId,
        targetSubscriptionId: 1,
        targetBillingCycle: 'MONTHLY',
      });

      renderPage('/subscriptions/checkout/fail?orderId=ATS-BILL-1');

      expect(
        await screen.findByText(
          '\uCC98\uB9AC\uAC00 \uC774\uBBF8 \uC644\uB8CC\uB418\uC5C8\uC744 \uC218 \uC788\uC2B5\uB2C8\uB2E4. \uC791\uC5C5\uC744 \uB2E4\uC2DC \uC2E4\uD589\uD558\uC9C0 \uB9D0\uACE0 \uC0C1\uD0DC\uB97C \uB2E4\uC2DC \uD655\uC778\uD574\uC8FC\uC138\uC694.',
        ),
      ).toBeInTheDocument();
      expect(navigateMock).not.toHaveBeenCalledWith('/subscriptions/manage', { replace: true });
      expect(confirmBillingAgreementMock).not.toHaveBeenCalled();
    },
  );

  it('keeps a DONE callback UNKNOWN when the agreement omits subscription identity', async () => {
    fetchMyBillingAgreementMock.mockResolvedValueOnce({
      provider: 'TOSS',
      status: 'ACTIVE',
      payMethod: 'CARD',
      maskedMethod: '1234',
      nextBillingAt: '2026-06-16',
      lastChargedAt: '2026-05-16T00:00:00',
      cancelledAt: null,
      subscription: null,
    });

    renderPage('/subscriptions/checkout/fail?orderId=ATS-BILL-1');

    expect(
      await screen.findByText(
        '\uCC98\uB9AC\uAC00 \uC774\uBBF8 \uC644\uB8CC\uB418\uC5C8\uC744 \uC218 \uC788\uC2B5\uB2C8\uB2E4. \uC791\uC5C5\uC744 \uB2E4\uC2DC \uC2E4\uD589\uD558\uC9C0 \uB9D0\uACE0 \uC0C1\uD0DC\uB97C \uB2E4\uC2DC \uD655\uC778\uD574\uC8FC\uC138\uC694.',
      ),
    ).toBeInTheDocument();
    expect(navigateMock).not.toHaveBeenCalledWith('/subscriptions/manage', { replace: true });
    expect(confirmBillingAgreementMock).not.toHaveBeenCalled();
  });

  it('keeps a failed outcome read UNKNOWN and retries reads without confirming', async () => {
    fetchPaymentCommandOutcomeMock
      .mockRejectedValueOnce(new Error('outcome unavailable'))
      .mockResolvedValueOnce({
        purpose: 'SUBSCRIBE',
        orderStatus: 'PROCESSING',
        userSubscriptionId: null,
        targetSubscriptionId: 1,
        targetBillingCycle: 'MONTHLY',
      });

    renderPage('/subscriptions/checkout/fail?orderId=ATS-BILL-1&message=untrusted-message');

    const retryButton = await screen.findByRole('button', {
      name: '\uC0C1\uD0DC \uB2E4\uC2DC \uD655\uC778',
    });
    fireEvent.click(retryButton);

    await waitFor(() => expect(fetchPaymentCommandOutcomeMock).toHaveBeenCalledTimes(2));
    expect(confirmBillingAgreementMock).not.toHaveBeenCalled();
    expect(fetchMySubscriptionMock).not.toHaveBeenCalled();
    expect(fetchMyBillingAgreementMock).not.toHaveBeenCalled();
  });

  it('keeps a callback UNKNOWN when the agreement points to another subscription intent', async () => {
    fetchMyBillingAgreementMock.mockResolvedValueOnce({
      provider: 'TOSS',
      status: 'ACTIVE',
      payMethod: 'CARD',
      maskedMethod: '1234',
      nextBillingAt: '2026-06-16',
      lastChargedAt: '2026-05-16T00:00:00',
      cancelledAt: null,
      subscription: {
        id: 999,
        subscription: { id: 2, name: 'DELUXE' },
        billingCycle: 'YEARLY',
        status: 'ACTIVE',
      },
    });

    renderPage('/subscriptions/checkout/success?orderId=ATS-BILL-1&amount=9900');

    expect(
      await screen.findByText(
        '\uCC98\uB9AC\uAC00 \uC774\uBBF8 \uC644\uB8CC\uB418\uC5C8\uC744 \uC218 \uC788\uC2B5\uB2C8\uB2E4. \uC791\uC5C5\uC744 \uB2E4\uC2DC \uC2E4\uD589\uD558\uC9C0 \uB9D0\uACE0 \uC0C1\uD0DC\uB97C \uB2E4\uC2DC \uD655\uC778\uD574\uC8FC\uC138\uC694.',
      ),
    ).toBeInTheDocument();
    expect(navigateMock).not.toHaveBeenCalledWith('/subscriptions/manage', { replace: true });
    expect(confirmBillingAgreementMock).not.toHaveBeenCalled();
  });

  it('shows UNKNOWN for an in-flight command and retries reads without confirming again', async () => {
    confirmBillingAgreementMock.mockRejectedValueOnce(new Error('response lost'));
    let resolveRetryOutcome!: (value: Record<string, unknown>) => void;
    const retryOutcome = new Promise<Record<string, unknown>>((resolve) => {
      resolveRetryOutcome = resolve;
    });
    fetchPaymentCommandOutcomeMock.mockResolvedValueOnce({
      purpose: 'SUBSCRIBE',
      orderStatus: 'PROCESSING',
      userSubscriptionId: null,
      targetSubscriptionId: 1,
      targetBillingCycle: 'MONTHLY',
    });
    fetchPaymentCommandOutcomeMock.mockReturnValueOnce(retryOutcome);

    renderPage(
      '/subscriptions/checkout/success?authKey=auth-key&customerKey=ats_billing_customer_1&orderId=ATS-BILL-1&amount=9900',
    );

    expect(
      await screen.findByText(
        '\uCC98\uB9AC\uAC00 \uC774\uBBF8 \uC644\uB8CC\uB418\uC5C8\uC744 \uC218 \uC788\uC2B5\uB2C8\uB2E4. \uC791\uC5C5\uC744 \uB2E4\uC2DC \uC2E4\uD589\uD558\uC9C0 \uB9D0\uACE0 \uC0C1\uD0DC\uB97C \uB2E4\uC2DC \uD655\uC778\uD574\uC8FC\uC138\uC694.',
      ),
    ).toBeInTheDocument();
    const retryButton = screen.getByRole('button', {
      name: '\uC0C1\uD0DC \uB2E4\uC2DC \uD655\uC778',
    });
    fireEvent.click(retryButton);
    fireEvent.click(retryButton);
    expect(fetchPaymentCommandOutcomeMock).toHaveBeenCalledTimes(2);
    resolveRetryOutcome({
      purpose: 'SUBSCRIBE',
      orderStatus: 'DONE',
      userSubscriptionId: 100,
      targetSubscriptionId: 1,
      targetBillingCycle: 'MONTHLY',
    });

    await waitFor(() => {
      expect(navigateMock).toHaveBeenCalledWith('/subscriptions/manage', { replace: true });
    });
    expect(confirmBillingAgreementMock).toHaveBeenCalledTimes(1);
    expect(fetchPaymentCommandOutcomeMock).toHaveBeenCalledTimes(2);
  });

  it('returns to the selected upgrade preview after payment-method registration succeeds', async () => {
    fetchPaymentCommandOutcomeMock.mockResolvedValueOnce({
      purpose: 'BILLING_AGREEMENT',
      orderStatus: 'DONE',
      userSubscriptionId: 100,
      targetSubscriptionId: 1,
      targetBillingCycle: 'MONTHLY',
    });
    renderPage(
      '/subscriptions/checkout/success?authKey=auth-key&customerKey=ats_billing_customer_1&orderId=ATS-BILL-1&amount=0&purpose=BILLING_AGREEMENT&returnPlanId=2&returnUserType=INDIVIDUAL&returnBillingCycle=YEARLY&returnAmount=99726',
    );

    await waitFor(() => {
      expect(confirmBillingAgreementMock).toHaveBeenCalledWith({
        orderId: 'ATS-BILL-1',
        authKey: 'auth-key',
        customerKey: 'ats_billing_customer_1',
        amount: 0,
      });
    });
    expect(navigateMock).toHaveBeenCalledWith(
      '/subscriptions/manage?planId=2&userType=INDIVIDUAL&billingCycle=YEARLY',
      { replace: true },
    );
  });

  it.each([
    ['missing', ''],
    ['empty', '&amount='],
    ['nonzero card registration', '&amount=9900&purpose=BILLING_AGREEMENT'],
    ['negative', '&amount=-1'],
    ['fractional', '&amount=1.5'],
    ['duplicate', '&amount=9900&amount=9901'],
  ])('rejects a %s callback amount before confirmation', async (_label, amountQuery) => {
    renderPage(
      `/subscriptions/checkout/success?authKey=auth-key&customerKey=customer&orderId=order${amountQuery}`,
    );

    expect(await screen.findByText('자동결제 인증 정보가 올바르지 않습니다.')).toBeInTheDocument();
    expect(fetchSubscriptionPlansMock).not.toHaveBeenCalled();
    expect(prepareBillingAgreementMock).not.toHaveBeenCalled();
    expect(confirmBillingAgreementMock).not.toHaveBeenCalled();
    expect(fetchPaymentCommandOutcomeMock).not.toHaveBeenCalled();
    expect(fetchMySubscriptionMock).not.toHaveBeenCalled();
    expect(fetchMyBillingAgreementMock).not.toHaveBeenCalled();
  });
});
