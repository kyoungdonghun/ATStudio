import { render, screen } from '@testing-library/react';
import { afterEach, expect, it, vi } from 'vitest';
import SubscriptionManagePage from './SubscriptionManagePage';
import PricingConsentPanel from './PricingConsentPanel';
import { fetchPricingOffers } from '@/api/pricingConsent';

vi.mock('@/api/pricingConsent', () => ({ fetchPricingOffers: vi.fn(), decidePrice: vi.fn() }));
afterEach(() => {
  vi.unstubAllEnvs();
});

it('explains the paid boundary and the refund calculation without offering mutations', () => {
  vi.stubEnv('VITE_APP_MODE', 'sales-candidate');
  render(<SubscriptionManagePage />);
  expect(screen.getByText(/D\+3/)).toHaveTextContent('첫 시도 포함 최대 3회');
  expect(screen.getByText(/한국 시각으로 환불 신청/)).toHaveTextContent('구매 당시 월 정상가');
  expect(screen.getByText(/신청 후 추가 이용/)).toHaveTextContent('별도로 검토');
  expect(screen.getByText(/유예 없이/)).toHaveTextContent('화이트리스트는 유지되지 않습니다');
  expect(screen.getByText(/이용권 자체가 전액 환불/)).toHaveTextContent('파일을 삭제');
  expect(screen.queryByRole('button')).toBeNull();
});

it('keeps price choices on hold', () => {
  vi.stubEnv('VITE_APP_MODE', 'sales-candidate');
  render(<PricingConsentPanel />);
  expect(screen.getByText(/변경 요금으로 갱신되지 않습니다/)).toBeVisible();
  expect(fetchPricingOffers).not.toHaveBeenCalled();
  expect(screen.queryByRole('button')).toBeNull();
});
