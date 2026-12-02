import { fireEvent, render, screen, waitFor, within } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import * as api from '@/api/mailCampaigns';
import MailCampaignsPage from './MailCampaignsPage';
import MarketingPreferencesPage from '@/pages/subscriber/MarketingPreferencesPage';
import MarketingUnsubscribePage from '@/pages/public/MarketingUnsubscribePage';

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
describe('campaign entry points', () => {
  beforeEach(() => {
    vi.resetAllMocks();
    window.history.replaceState(null, '', '/');
  });
  it('previews a saved draft before a separate publish action and shows accepted versus unknown', async () => {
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
