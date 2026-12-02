import { fireEvent, render, screen } from '@testing-library/react';
import { afterEach, expect, it, vi } from 'vitest';
import * as api from '@/api/pricingConsent';
import PricingConsentPanel from '@/pages/subscriber/PricingConsentPanel';
import PlanPriceAnnouncement from '@/pages/admin/PlanPriceAnnouncement';
import type { SubscriptionPlan } from '@/api/subscriptions';

vi.mock('@/api/pricingConsent', () => ({
  fetchPricingOffers: vi.fn(),
  decidePrice: vi.fn(),
  announcePrice: vi.fn(),
}));
afterEach(() => vi.restoreAllMocks());
const offer: api.PricingOffer = {
  id: 17,
  plan: '프리미엄',
  cycle: 'MONTHLY',
  effectiveOn: '2026-12-30',
  previousAmount: 0,
  newAmount: 1000,
  decision: null,
  canAccept: true,
};

it('shows the new recurring terms and only changes the decision after an explicit response', async () => {
  vi.mocked(api.fetchPricingOffers).mockResolvedValue([offer]);
  vi.mocked(api.decidePrice)
    .mockResolvedValueOnce({ ...offer, decision: 'ACCEPT' })
    .mockResolvedValueOnce({ ...offer, decision: 'WITHDRAW' });
  render(<PricingConsentPanel />);
  expect(await screen.findByText(/매월 0원 → 1,000원/)).toBeInTheDocument();
  expect(api.decidePrice).not.toHaveBeenCalled();
  fireEvent.click(screen.getByRole('button', { name: '변경 요금에 동의' }));
  fireEvent.click(await screen.findByRole('button', { name: '동의 철회' }));
  expect(await screen.findByText('나의 선택 · 철회함')).toBeInTheDocument();
  expect(vi.mocked(api.decidePrice).mock.calls).toEqual([
    [17, 'ACCEPT'],
    [17, 'WITHDRAW'],
  ]);
});

it('displays the actual target and prices before the administrator schedules the change', async () => {
  const confirm = vi.spyOn(window, 'confirm').mockReturnValue(false);
  const plan: SubscriptionPlan = {
    id: 3,
    name: offer.plan,
    description: '',
    userType: 'INDIVIDUAL',
    priceMonthly: 0,
    priceYearly: 3000,
    downloadPerDay: 3,
    maxPlaylists: 1,
    maxWhitelistChannels: 1,
    isActive: true,
  };
  vi.mocked(api.announcePrice).mockResolvedValue(offer);
  render(<PlanPriceAnnouncement plans={[plan]} />);
  fireEvent.click(screen.getByText('요금 인상·무료 이용권의 유료 전환'));
  fireEvent.change(screen.getByLabelText('상품'), { target: { value: '3' } });
  fireEvent.change(screen.getByLabelText('변경 금액(원)'), { target: { value: '1000' } });
  fireEvent.change(screen.getByLabelText('시행일'), { target: { value: offer.effectiveOn } });
  fireEvent.click(screen.getByRole('button', { name: '변경 조건 확인' }));
  expect(confirm).toHaveBeenCalledWith(expect.stringContaining('0원 → 1,000원'));
  expect(api.announcePrice).not.toHaveBeenCalled();
  confirm.mockReturnValue(true);
  fireEvent.click(screen.getByRole('button', { name: '변경 조건 확인' }));
  expect(await screen.findByText(/요금 변경을 등록했습니다/)).toBeInTheDocument();
  expect(api.announcePrice).toHaveBeenCalledWith(3, 'MONTHLY', 1000, offer.effectiveOn);
});
