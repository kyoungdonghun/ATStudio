import { fireEvent, render, screen, waitFor, within } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { fetchAdminSubscriptionPlans, type SubscriptionPlan } from '@/api/subscriptions';
import * as api from '@/api/mailCampaigns';
import MailCampaignsPage from './MailCampaignsPage';
import MarketingPreferencesPage from '@/pages/subscriber/MarketingPreferencesPage';
import MarketingUnsubscribePage from '@/pages/public/MarketingUnsubscribePage';

vi.mock('@/api/subscriptions', () => ({ fetchAdminSubscriptionPlans: vi.fn() }));

vi.mock('@/api/mailCampaigns', () => ({
  listCampaigns: vi.fn(),
  previewCampaign: vi.fn(),
  createCampaign: vi.fn(),
  publishCampaign: vi.fn(),
  readCampaignAudit: vi.fn(),
  getMarketing: vi.fn(),
  setMarketing: vi.fn(),
  unsubscribe: vi.fn(),
}));
const draft: api.Campaign = {
  id: 9,
  kind: 'ADVERSE_TERMS',
  audience: 'MEMBERS',
  title: '합성 변경',
  revision: 'demo1',
  sendOn: '2026-12-03',
  effectiveOn: '2027-01-03',
  planId: null,
  details: '변경 이유 및 해지 방법',
  state: 'DRAFT',
  eligibleNow: 2,
  audienceFixedAt: null,
  counts: {},
  noticeId: null,
};

function fillDraftFields(form: HTMLFormElement, expected: api.Campaign) {
  for (const [name, value] of Object.entries({
    title: expected.title,
    revision: expected.revision,
    reason: '예시',
    beforeText: '종전',
    afterText: '변경',
    options: '문의',
    sendOn: expected.sendOn,
    effectiveOn: expected.effectiveOn,
  })) {
    fireEvent.change(form.querySelector(`input[name="${name}"]`)!, { target: { value } });
  }
}

describe('campaign entry points', () => {
  beforeEach(() => {
    vi.resetAllMocks();
    window.history.replaceState(null, '', '/');
  });
  it.each([
    ['MARKETING', 'PRIVACY'],
    ['TERMS', 'MARKETING'],
  ] as const)('separates %s content and approvals from %s', async (from, to) => {
    const old = { ...draft, kind: from };
    vi.mocked(api.listCampaigns).mockResolvedValue([old]);
    vi.mocked(api.previewCampaign).mockResolvedValue(old);
    render(
      <MemoryRouter>
        <MailCampaignsPage />
      </MemoryRouter>,
    );
    const selectKind = (value: string) =>
      fireEvent.change(screen.getByRole('combobox', { name: '종류' }), { target: { value } });
    selectKind(from);
    for (const name of ['title', 'reason', 'revision', 'sendOn', 'effectiveOn']) {
      const value = name.endsWith('On') ? '2027-01-01' : 'old-content';
      fireEvent.change(document.querySelector(`input[name="${name}"]`)!, { target: { value } });
    }
    fireEvent.click(await screen.findByRole('button', { name: /합성 변경 · demo1/ }));
    expect(await screen.findByRole('button', { name: /발송 예약/ })).toBeEnabled();
    selectKind(to);
    expect(screen.queryAllByDisplayValue('old-content')).toHaveLength(0);
    expect(screen.queryAllByDisplayValue('2027-01-01')).toHaveLength(0);
    expect(screen.queryByRole('button', { name: /발송 예약/ })).toBeNull();
    expect(api.createCampaign).not.toHaveBeenCalled();
    expect(api.publishCampaign).not.toHaveBeenCalled();
  });
  it.each(['sales-candidate', 'sales-integrated'])('keeps writes held for %s', async (mode) => {
    vi.stubEnv('VITE_APP_MODE', mode);
    try {
      const ad: api.Campaign = { ...draft, id: 7, kind: 'MARKETING', title: '광고 초안' };
      const scheduled: api.Campaign = { ...ad, id: 8, state: 'PUBLISHED', title: '이전 예약' };
      vi.mocked(api.listCampaigns).mockResolvedValue([ad, draft, scheduled]);
      vi.mocked(api.previewCampaign)
        .mockResolvedValueOnce(ad)
        .mockResolvedValueOnce(draft)
        .mockResolvedValueOnce(scheduled);
      render(
        <MemoryRouter>
          <MailCampaignsPage />
        </MemoryRouter>,
      );
      expect(screen.queryByRole('button', { name: /초안 저장/ })).not.toBeInTheDocument();
      fireEvent.click(await screen.findByRole('button', { name: /광고 초안 · demo1/ }));
      expect(await screen.findByText(/광고 초안을 승인하거나/)).toBeVisible();
      expect(screen.queryByRole('button', { name: /발송 예약/ })).not.toBeInTheDocument();
      fireEvent.click(screen.getByRole('button', { name: /합성 변경 · demo1/ }));
      expect(await screen.findByRole('button', { name: /정책 공지 게시/ })).toBeDisabled();
      fireEvent.click(screen.getByRole('button', { name: /이전 예약 · demo1/ }));
      expect(await screen.findByRole('region', { name: '개별 발송 기록' })).toBeVisible();
      expect(screen.queryByText(/발송 시작일에 대상을 확정합니다/)).toBeNull();
      expect(screen.getByText(/판매 시험에서는 대상 확정과 메일 발송이 중지됩니다/)).toBeVisible();
      expect(api.publishCampaign).not.toHaveBeenCalled();
    } finally {
      vi.unstubAllEnvs();
    }
  });
  it('keeps policy publishing and blocks new and previously drafted B2 ads', async ({
    onTestFinished,
  }) => {
    vi.stubEnv('VITE_APP_MODE', 'b2-test');
    onTestFinished(() => {
      vi.unstubAllEnvs();
    });
    const ad: api.Campaign = { ...draft, id: 7, kind: 'MARKETING', title: '광고 초안' };
    vi.mocked(api.listCampaigns).mockResolvedValue([ad, draft]);
    vi.mocked(api.previewCampaign).mockResolvedValueOnce(ad).mockResolvedValueOnce(draft);
    vi.mocked(api.publishCampaign).mockResolvedValue({ ...draft, state: 'PUBLISHED' });
    render(
      <MemoryRouter>
        <MailCampaignsPage />
      </MemoryRouter>,
    );
    expect(screen.queryByRole('option', { name: '광고성 행사' })).not.toBeInTheDocument();
    expect(screen.getByText(/광고 메일은 보내지 않습니다/)).toBeVisible();
    fireEvent.click(await screen.findByRole('button', { name: /광고 초안 · demo1/ }));
    expect(await screen.findByText(/광고 초안을 승인하거나/)).toBeVisible();
    expect(screen.queryByRole('button', { name: /발송 예약/ })).not.toBeInTheDocument();
    expect(api.publishCampaign).not.toHaveBeenCalled();
    fireEvent.click(screen.getByRole('button', { name: /합성 변경 · demo1/ }));
    fireEvent.click(
      await screen.findByRole('button', { name: '정책 공지 게시 및 개별 발송 예약' }),
    );
    await waitFor(() => expect(api.publishCampaign).toHaveBeenCalledWith(draft.id));
  });
  it('disarms the prior draft when the next preview fails or returns the wrong ID', async () => {
    const next = { ...draft, id: 23, title: '새 대상' };
    vi.mocked(api.listCampaigns).mockResolvedValue([draft, next]);
    vi.mocked(api.previewCampaign)
      .mockResolvedValueOnce(draft)
      .mockRejectedValueOnce(new Error('preview unavailable'))
      .mockResolvedValueOnce(draft)
      .mockResolvedValueOnce(next);
    render(
      <MemoryRouter>
        <MailCampaignsPage />
      </MemoryRouter>,
    );

    fireEvent.click(await screen.findByRole('button', { name: /합성 변경 ·/ }));
    expect(await screen.findByRole('button', { name: /발송 예약/ })).toBeEnabled();
    const openNext = screen.getByRole('button', { name: /새 대상 ·/ });
    fireEvent.click(openNext);
    expect(screen.queryByRole('button', { name: /발송 예약/ })).toBeNull();
    expect(await screen.findByText(/처리 결과를 확인하지 못했습니다/)).toBeVisible();
    expect(screen.queryByRole('heading', { name: draft.title })).toBeNull();
    fireEvent.click(openNext);
    expect(await screen.findByText(/선택한 캠페인과 조회 결과가 달라/)).toBeVisible();
    expect(screen.queryByRole('button', { name: /발송 예약/ })).toBeNull();
    expect(api.publishCampaign).not.toHaveBeenCalled();
    fireEvent.click(openNext);
    expect(await screen.findByRole('heading', { name: next.title })).toBeVisible();
    vi.mocked(api.publishCampaign).mockResolvedValue({ ...next, state: 'PUBLISHED' });
    fireEvent.click(screen.getByRole('button', { name: /발송 예약/ }));
    await waitFor(() => expect(api.publishCampaign).toHaveBeenCalledExactlyOnceWith(23));
  });

  it.each(['timeout', 'other campaign', 'unchanged draft'])(
    'requires a fresh preview after a publish response with %s',
    async (outcome) => {
      const published = { ...draft, state: 'PUBLISHED' } as const;
      vi.mocked(api.listCampaigns).mockResolvedValueOnce([draft]).mockResolvedValue([published]);
      vi.mocked(api.previewCampaign).mockResolvedValueOnce(draft).mockResolvedValueOnce(published);
      if (outcome === 'timeout') {
        vi.mocked(api.publishCampaign).mockRejectedValueOnce(new Error('timeout'));
      } else {
        vi.mocked(api.publishCampaign).mockResolvedValueOnce(
          outcome === 'other campaign' ? { ...published, id: 30 } : draft,
        );
      }
      render(
        <MemoryRouter>
          <MailCampaignsPage />
        </MemoryRouter>,
      );
      fireEvent.click(await screen.findByRole('button', { name: /합성 변경 · demo1 · 초안/ }));
      fireEvent.click(await screen.findByRole('button', { name: /발송 예약/ }));
      await waitFor(() => expect(api.publishCampaign).toHaveBeenCalledExactlyOnceWith(9));
      expect(screen.queryByRole('region', { name: '캠페인 검토' })).toBeNull();
      expect(screen.queryByRole('button', { name: /발송 예약/ })).toBeNull();
      fireEvent.click(await screen.findByRole('button', { name: /합성 변경 · demo1 · 승인됨/ }));
      expect(await screen.findByRole('region', { name: '개별 발송 기록' })).toBeVisible();
      expect(api.publishCampaign).toHaveBeenCalledTimes(1);
    },
  );

  it('rejects a saved draft or preview that changes the requested recipients', async () => {
    const expected = { ...draft, kind: 'TERMS' } as const;
    const mismatch = { ...expected, audience: 'SUBSCRIBERS' } as const;
    vi.mocked(api.listCampaigns).mockResolvedValue([expected]);
    vi.mocked(api.createCampaign).mockResolvedValueOnce(mismatch).mockResolvedValueOnce(expected);
    vi.mocked(api.previewCampaign).mockResolvedValueOnce(mismatch);
    render(
      <MemoryRouter>
        <MailCampaignsPage />
      </MemoryRouter>,
    );
    const form = screen.getByRole('button', { name: /초안 저장/ }).closest('form')!;
    fillDraftFields(form, expected);
    fireEvent.submit(form);
    await waitFor(() => expect(api.createCampaign).toHaveBeenCalledTimes(1));
    expect(screen.queryByRole('button', { name: /발송 예약/ })).toBeNull();
    expect(await screen.findByText(/선택한 캠페인과 조회 결과가 달라/)).toBeVisible();
    fireEvent.click(await screen.findByRole('button', { name: /합성 변경 ·/ }));
    expect(await screen.findByText(/선택한 캠페인과 조회 결과가 달라/)).toBeVisible();
    expect(screen.queryByRole('button', { name: /발송 예약/ })).toBeNull();
    expect(api.publishCampaign).not.toHaveBeenCalled();
    fireEvent.submit(form);
    expect(await screen.findByRole('button', { name: /발송 예약/ })).toBeEnabled();
  });

  it.each(['', '   ', '변경된 본문'])(
    'blocks publication of a missing or changed body "%s"',
    async (details) => {
      vi.mocked(api.listCampaigns).mockResolvedValue([draft]);
      vi.mocked(api.previewCampaign)
        .mockResolvedValueOnce({ ...draft, details })
        .mockResolvedValueOnce(draft);
      render(
        <MemoryRouter>
          <MailCampaignsPage />
        </MemoryRouter>,
      );
      const item = await screen.findByRole('button', { name: /합성 변경 ·/ });
      fireEvent.click(item);
      await waitFor(() => expect(item).toBeEnabled());
      expect(screen.queryByRole('button', { name: /발송 예약/ })).toBeNull();
      fireEvent.click(item);
      expect(await screen.findByRole('button', { name: /발송 예약/ })).toBeEnabled();
      expect(api.publishCampaign).not.toHaveBeenCalled();
    },
  );

  it('removes stale recipients after failure and retries exactly the failed page', async () => {
    vi.mocked(api.listCampaigns).mockResolvedValue([draft]);
    vi.mocked(api.previewCampaign).mockResolvedValue({ ...draft, state: 'PUBLISHED' });
    const recipients = Array.from({ length: 30 }, (_, i) => ({
      attemptId: i + 100,
      status: 'UNKNOWN',
      memberId: 73,
      updatedAt: '2026-12-10T10:20:30',
    }));
    vi.mocked(api.readCampaignAudit)
      .mockResolvedValueOnce(recipients)
      .mockRejectedValueOnce(new Error('offline'))
      .mockResolvedValueOnce([{ ...recipients[0], attemptId: 999 }]);
    render(
      <MemoryRouter>
        <MailCampaignsPage />
      </MemoryRouter>,
    );
    fireEvent.click(await screen.findByRole('button', { name: /합성 변경 ·/ }));
    const audit = within(await screen.findByRole('region', { name: '개별 발송 기록' }));
    fireEvent.change(audit.getByRole('combobox'), { target: { value: 'UNKNOWN' } });
    fireEvent.click(await audit.findByRole('button', { name: '다음 기록' }));
    expect(await audit.findByRole('alert')).toHaveTextContent('발송 기록을 불러오지 못했습니다.');
    expect(audit.queryByText(/발송 #100/)).toBeNull();
    expect(audit.queryByRole('button', { name: /다음 기록|이전 기록/ })).toBeNull();
    fireEvent.click(audit.getByRole('button', { name: '2쪽 다시 조회' }));
    expect(await audit.findByText(/발송 #999/)).toBeVisible();
    expect(vi.mocked(api.readCampaignAudit).mock.calls.map((call) => call[2])).toEqual([0, 1, 1]);
  });

  it('resolves same-name plans by audience and ID before draft submission or publishing', async () => {
    const plan: SubscriptionPlan = {
      id: 6,
      name: 'STANDARD',
      userType: 'BUSINESS',
      description: '',
      priceMonthly: 900,
      priceYearly: 9000,
      downloadPerDay: 5,
      maxWhitelistChannels: 2,
      maxPlaylists: 1,
      isActive: true,
    };
    const targeted: api.Campaign = { ...draft, kind: 'TERMS', audience: 'PLAN', planId: 6 };
    vi.mocked(api.listCampaigns).mockResolvedValue([targeted]);
    vi.mocked(api.previewCampaign).mockResolvedValue(targeted);
    vi.mocked(api.createCampaign).mockResolvedValue(targeted);
    vi.mocked(fetchAdminSubscriptionPlans)
      .mockRejectedValueOnce(new Error('offline'))
      .mockResolvedValueOnce([{ ...plan, id: 1, userType: 'INDIVIDUAL' }, plan]);
    render(
      <MemoryRouter>
        <MailCampaignsPage />
      </MemoryRouter>,
    );
    fireEvent.change(screen.getByRole('combobox', { name: '적용 대상' }), {
      target: { value: 'PLAN' },
    });
    expect(await screen.findByText(/상품 목록을 불러오지 못했습니다/)).toBeVisible();
    const submit = screen.getByRole('button', { name: /초안 저장/ });
    expect(submit).toBeDisabled();
    fireEvent.click(await screen.findByRole('button', { name: /합성 변경 ·/ }));
    expect(await screen.findByRole('button', { name: /발송 예약/ })).toBeDisabled();
    fireEvent.click(screen.getByRole('button', { name: '상품 다시 조회' }));
    const business = await screen.findByRole('option', { name: 'STANDARD · 기업 · #6' });
    expect(screen.getByRole('option', { name: 'STANDARD · 개인 · #1' })).toBeVisible();
    expect(screen.getByRole('button', { name: /발송 예약/ })).toBeEnabled();
    expect(screen.getByRole('region', { name: '캠페인 검토' })).toHaveTextContent(
      'STANDARD · 기업 · #6',
    );
    fillDraftFields(submit.closest('form')!, targeted);
    fireEvent.submit(submit.closest('form')!);
    expect(api.createCampaign).not.toHaveBeenCalled();
    fireEvent.change(business.closest('select')!, { target: { value: '6' } });
    fireEvent.submit(submit.closest('form')!);
    await waitFor(() =>
      expect(api.createCampaign).toHaveBeenCalledWith(expect.objectContaining({ planId: 6 })),
    );
    expect(await screen.findByRole('button', { name: /발송 예약/ })).toBeEnabled();
    expect(api.publishCampaign).not.toHaveBeenCalled();
  });

  it('previews a saved draft before a separate publish action and shows accepted versus unknown', async ({
    onTestFinished,
  }) => {
    vi.stubEnv('VITE_APP_MODE', '');
    onTestFinished(() => {
      vi.unstubAllEnvs();
    });
    vi.mocked(api.listCampaigns).mockResolvedValue([draft]);
    vi.mocked(api.previewCampaign).mockResolvedValue(draft);
    vi.mocked(api.readCampaignAudit).mockResolvedValue([
      { attemptId: 222, memberId: 73, status: 'UNKNOWN', updatedAt: '2026-12-03T11:30:00' },
    ]);
    vi.mocked(api.publishCampaign).mockResolvedValue({
      ...draft,
      state: 'PUBLISHED',
      counts: { ACCEPTED: 1, UNKNOWN: 1 },
      noticeId: 88,
    });
    render(
      <MemoryRouter>
        <MailCampaignsPage />
      </MemoryRouter>,
    );
    fireEvent.click(await screen.findByRole('button', { name: /합성 변경 · demo1/ }));
    expect(screen.getByRole('option', { name: '광고성 행사' })).toBeInTheDocument();
    expect(await screen.findByText('현재 예상 수신자 2명')).toBeVisible();
    expect(api.publishCampaign).not.toHaveBeenCalled();
    fireEvent.click(screen.getByRole('button', { name: '정책 공지 게시 및 개별 발송 예약' }));
    expect(await screen.findByRole('link', { name: '게시한 정책 공지 보기' })).toHaveAttribute(
      'href',
      '/notices/88',
    );
    expect(screen.getByText(/결과 불명 1건 · 발송사 접수 1건/)).toBeVisible();
    fireEvent.change(
      within(screen.getByRole('region', { name: '개별 발송 기록' })).getByRole('combobox'),
      { target: { value: 'UNKNOWN' } },
    );
    expect(await screen.findByText(/발송 #222 · 회원 #73 · 결과 불명/)).toBeVisible();
  });
  it('does not revoke marketing on an email scanner GET and clears the private fragment', async () => {
    const token = 'a'.repeat(43);
    window.history.replaceState(null, '', '/marketing/unsubscribe#token=' + token);
    render(<MarketingUnsubscribePage />);
    expect(window.location.hash).toBe('');
    expect(api.unsubscribe).not.toHaveBeenCalled();
    fireEvent.click(screen.getByRole('button', { name: '무료 수신거부' }));
    expect(await screen.findByText('광고 이메일 수신거부를 처리했습니다.')).toBeVisible();
    expect(api.unsubscribe).toHaveBeenCalledExactlyOnceWith(token);
  });
  it('only offers opt-in against displayed text, and withdraws from the signed in account', async () => {
    vi.mocked(api.getMarketing).mockResolvedValue({ allowed: true, policy: null });
    vi.mocked(api.setMarketing).mockResolvedValue({ allowed: false, policy: null });
    render(<MarketingPreferencesPage />);
    fireEvent.click(await screen.findByRole('button', { name: '수신 동의 철회' }));
    await waitFor(() => expect(api.setMarketing).toHaveBeenCalledExactlyOnceWith(false, undefined));
    expect(await screen.findByText('현재 상태 · 수신 안 함')).toBeVisible();
    expect(screen.queryByRole('button', { name: /동의하고/ })).not.toBeInTheDocument();
  });
});
