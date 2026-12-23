import ProfilePage from '@/pages/subscriber/ProfilePage';
import { afterEach, expect, it, vi, beforeEach } from 'vitest';
import { act, render, screen, fireEvent } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import axios, { AxiosError } from 'axios';
import client from '@/api/client';
import { useAuthStore } from '@/store/authStore';
import type { User } from '@/types';
import type { MySubscription } from '@/api/userSubscriptions';
import type { PricingOffer } from '@/api/pricingConsent';
import PricingConsentPanel from '@/pages/subscriber/PricingConsentPanel';
import SubscriptionManagePage from '@/pages/subscriber/SubscriptionManagePage';
import { pricingStorefront } from '@/config/storefront';
import { expectHeldOperations, pricingRoutes } from '@/test/heldOperations';

vi.hoisted(() => {
  vi.stubEnv('MODE', 'sales-storefront');
  vi.stubEnv('VITE_APP_MODE', 'sales-integrated');
  vi.stubGlobal('__LOCAL_STOREFRONT__', true);
  vi.stubGlobal('__SALES_RELEASE_ID__', 'ats-local-18-20261220');
  vi.stubGlobal('__SALES_ROUTES__', [
    'GET /api/users/me',
    'POST /api/questions',
    'GET /api/questions/{questionId}',
    'GET /api/subscriptions',
    'GET /api/user-subscriptions/me',
    'DELETE /api/user-subscriptions/me',
    'POST /api/user-subscriptions/me/reactivate',
    'GET /api/user-subscriptions/me/price-changes',
    'POST /api/user-subscriptions/me/price-changes/{changeId}/decision',
  ]);
});
vi.mock('@/router', () => ({ router: { navigate: vi.fn() } }));
const original = client.defaults.adapter;
const buyer: User = {
  id: 8,
  userType: 'INDIVIDUAL',
  role: 'USER',
  email: 'buyer@example.invalid',
  nickname: 'Buyer14',
  isVerified: true,
  phonePersonal: null,
  phoneCompany: null,
  companyName: null,
  job: null,
  createdAt: '2026-12-20',
};
const plan: MySubscription['subscription'] = {
  id: 1,
  name: 'STANDARD',
  description: 'synthetic',
  userType: 'INDIVIDUAL',
  priceMonthly: 9900,
  priceYearly: 99000,
  isActive: true,
  downloadPerDay: 5,
  maxPlaylists: 1,
  maxWhitelistChannels: 1,
};
const sub: MySubscription = {
  id: 5,
  userId: buyer.id,
  subscription: plan,
  billingCycle: 'MONTHLY',
  status: 'ACTIVE',
  startedAt: '2026-12-20',
  expiresAt: '2027-01-20',
  pendingBillingCycle: null,
  pendingSubscriptionId: null,
};

const offer: PricingOffer = {
  id: 11,
  plan: 'STANDARD',
  cycle: 'MONTHLY',
  previousAmount: 9900,
  newAmount: 11900,
  effectiveOn: '2026-12-25',
  decision: null,
  decisionVersion: 0,
  canAccept: true,
};
let current: PricingOffer;
const calls: string[] = [];
const bodies: unknown[] = [];
let additional: PricingOffer[] = [];
let denied = false;
let stale = false;
beforeEach(() => {
  expect(pricingStorefront).toBe(true);
  vi.spyOn(Date, 'now').mockReturnValue(Date.parse('2026-12-20T10:00:00+09:00'));
  useAuthStore.getState().login('synthetic', buyer);
  calls.length = 0;
  bodies.length = 0;
  additional = [];
  denied = false;
  stale = false;
  current = { ...offer };
  client.defaults.adapter = async (config) => {
    calls.push(config.method + ' ' + config.url);
    const post = config.method === 'post';
    const headers = { 'x-atstudio-sales-mode': 'STOREFRONT ats-local-18-20261220' };
    if (
      config.url === '/user-subscriptions/me' ||
      (denied && config.url?.includes('price-changes'))
    ) {
      throw new AxiosError('Forbidden', undefined, config, undefined, {
        config,
        status: 403,
        statusText: 'Forbidden',
        headers,
        data: '',
      });
    }
    if (post) {
      const body = JSON.parse(config.data);
      bodies.push(body);
      current = {
        ...current,
        decision: body.choice,
        decisionVersion: (current.decisionVersion ?? 0) + 1,
      };
    }
    return {
      config,
      status: 200,
      statusText: 'OK',
      headers,
      data:
        config.url === '/subscriptions'
          ? { dataList: [plan] }
          : post
            ? { data: current }
            : { dataList: [stale ? offer : current, ...additional] },
    };
  };
});
afterEach(() => {
  client.defaults.adapter = original;
  useAuthStore.getState().clearSession();
  vi.restoreAllMocks();
});
it('stops all 37 held operations before pricing dispatch', async () => {
  const originalRoutes = Reflect.get(globalThis, '__SALES_ROUTES__');
  vi.stubGlobal('__SALES_ROUTES__', pricingRoutes());
  try {
    await expectHeldOperations('판매 통합 시험에서 중단된 작업입니다.');
  } finally {
    vi.stubGlobal('__SALES_ROUTES__', originalRoutes);
  }
});
it('reloads each recorded choice without duplicate submission', async () => {
  render(<PricingConsentPanel member={sub} />);
  for (const [action, result] of [
    ['동의하지 않음', '거절함'],
    ['변경 요금에 동의', '동의함'],
    ['동의 철회', '철회함'],
  ]) {
    const b = await screen.findByRole('button', { name: action });
    fireEvent.click(b);
    fireEvent.click(b);
    await screen.findByText('나의 선택 · ' + result);
  }
  expect(
    calls.filter((c) => c === 'post /user-subscriptions/me/price-changes/11/decision'),
  ).toHaveLength(3);
  expect(calls.filter((c) => c.startsWith('get'))).toHaveLength(7);
  expect(bodies).toEqual([
    { choice: 'DECLINE', decisionVersion: 0 },
    { choice: 'ACCEPT', decisionVersion: 1 },
    { choice: 'WITHDRAW', decisionVersion: 2 },
  ]);
});
it.each([{ decision: 'DECLINE' as const, decisionVersion: 1 }, { newAmount: 12500 }])(
  'does not overwrite another tab or revised terms %#',
  async (patch) => {
    render(<PricingConsentPanel member={sub} />);
    const button = await screen.findByRole('button', { name: '변경 요금에 동의' });
    current = { ...current, ...patch };
    fireEvent.click(button);
    await screen.findByRole('alert');
    expect(bodies).toHaveLength(0);
  },
);
it('stops a stale choice on the first second of the effective date in Korea', async () => {
  render(<PricingConsentPanel member={sub} />);
  const button = await screen.findByRole('button', { name: '변경 요금에 동의' });
  vi.mocked(Date.now).mockReturnValue(Date.parse('2026-12-24T15:00:00Z'));
  fireEvent.click(button);
  await screen.findByRole('alert');
  expect(bodies).toHaveLength(0);
});
const applied: PricingOffer = {
  ...offer,
  canAccept: false,
  decision: 'ACCEPT',
  decisionVersion: 15,
  effectiveOn: '2026-12-20',
};
it('requires the same decision version even when another tab re-accepted', async () => {
  current = applied;
  render(<PricingConsentPanel member={sub} />);
  const button = await screen.findByRole('button', { name: '동의 철회' });
  current = { ...applied, decisionVersion: 17 };
  fireEvent.click(button);
  await screen.findByRole('alert');
  expect(bodies).toHaveLength(0);
});
it('allows the anniversary price on the first day of the 30-day window', async () => {
  current = {
    ...offer,
    cycle: 'YEARLY',
    previousAmount: 99000,
    newAmount: 109000,
    effectiveOn: '2027-01-19',
  };
  render(
    <PricingConsentPanel member={{ ...sub, billingCycle: 'YEARLY', expiresAt: '2027-12-20' }} />,
  );
  expect(await screen.findByText(/매년 99,000원 → 109,000원/)).toBeVisible();
  fireEvent.click(screen.getByRole('button', { name: '변경 요금에 동의' }));
  await screen.findByText('나의 선택 · 동의함');
  expect(bodies).toEqual([{ choice: 'ACCEPT', decisionVersion: 0 }]);
});
it('does not send an in-flight selection after the account changes', async () => {
  render(<PricingConsentPanel member={sub} />);
  const button = await screen.findByRole('button', { name: '동의하지 않음' });
  await act(async () => {
    fireEvent.click(button);
    useAuthStore.getState().login('other', { ...buyer, id: 99 });
  });
  expect(screen.queryByRole('button')).toBeNull();
  expect(bodies).toHaveLength(0);
});
it('separates the current change from the next revision', async () => {
  current = applied;
  additional = [{ ...offer, id: 12, previousAmount: 11900, newAmount: 12500 }];
  render(<PricingConsentPanel member={sub} />);
  const withdraw = await screen.findByRole('button', { name: '동의 철회' });
  expect(withdraw.closest('section')).toHaveTextContent('2026-12-20');
  fireEvent.click(withdraw);
  await screen.findByText('나의 선택 · 철회함');
  expect(
    screen.getByRole('button', { name: '변경 요금에 동의' }).closest('section'),
  ).toHaveTextContent('2026-12-25');
  expect(bodies).toEqual([{ choice: 'WITHDRAW', decisionVersion: 15 }]);
});
it('permits withdrawal only for a retry after paid access ended', async () => {
  current = applied;
  render(
    <MemoryRouter>
      <SubscriptionManagePage />
    </MemoryRouter>,
  );
  const withdraw = await screen.findByRole('button', { name: '동의 철회' });
  expect(screen.getByText('현재 유효한 이용권을 확인할 수 없습니다.')).toBeVisible();
  expect(screen.getAllByRole('button')).toHaveLength(1);
  fireEvent.click(withdraw);
  await screen.findByText('나의 선택 · 철회함');
  expect(screen.queryByRole('button')).toBeNull();
  expect(bodies).toEqual([{ choice: 'WITHDRAW', decisionVersion: 15 }]);
});
it('never grants actions when both paid proof and retry proof are denied', async () => {
  denied = true;
  render(
    <MemoryRouter>
      <SubscriptionManagePage />
    </MemoryRouter>,
  );
  expect(await screen.findByRole('alert')).toHaveTextContent(
    '요금 변경 정보를 불러오지 못했습니다.',
  );
  expect(screen.queryByRole('button')).toBeNull();
  expect(screen.queryByRole('link')).toBeNull();
});
it('refuses new offers on the withdrawal-only path', async () => {
  render(<PricingConsentPanel member={null} />);
  await screen.findByRole('alert');
  expect(screen.queryByRole('button')).toBeNull();
});
it('hides decisions after account change', async () => {
  render(<PricingConsentPanel member={sub} />);
  await screen.findByText('나의 선택 · 미동의');
  act(() => useAuthStore.getState().login('other', { ...buyer, id: 99 }));
  expect(screen.queryByRole('button')).toBeNull();
});
it('fails closed on stale readback', async () => {
  render(<PricingConsentPanel member={sub} />);
  stale = true;
  fireEvent.click(await screen.findByRole('button', { name: '변경 요금에 동의' }));
  await screen.findByRole('alert');
  expect(screen.queryByRole('button')).toBeNull();
});
it.each([{ userId: 99 }, { status: 'CANCELLED' as const }, { expiresAt: '2026-12-19' }])(
  'does not load for invalid membership %#',
  (patch) => {
    render(<PricingConsentPanel member={{ ...sub, ...patch }} />);
    expect(calls).toHaveLength(0);
  },
);
it.each([
  { cycle: 'YEARLY' as const },
  { plan: 'DELUXE' },
  { newAmount: 1000 },
  { id: 0 },
  { decisionVersion: undefined },
  { decisionVersion: -1 },
  { decisionVersion: 1 },
  { decision: 'ACCEPT' as const },
  { canAccept: false },
  { effectiveOn: '2027-01-20' },
  { effectiveOn: '2026-02-30' },
])('rejects inconsistent offer %#', async (patch) => {
  current = { ...offer, ...patch };
  render(<PricingConsentPanel member={sub} />);
  await screen.findByRole('alert');
  expect(screen.queryByRole('button')).toBeNull();
});

function manage(
  initial: MySubscription,
  options: {
    offers?: PricingOffer[];
    stale?: boolean;
    reject?: boolean;
    unauthorized?: boolean;
    failReadback?: boolean;
  } = {},
) {
  let member = initial;
  let failReadback = false;
  client.defaults.adapter = async (config) => {
    calls.push(config.method + ' ' + config.url);
    const headers = { 'x-atstudio-sales-mode': 'STOREFRONT ats-local-18-20261220' };
    if (config.method !== 'get') {
      if (options.unauthorized)
        throw new AxiosError('Unauthorized', undefined, config, undefined, {
          config,
          status: 401,
          statusText: 'Unauthorized',
          headers,
          data: '',
        });
      if (options.reject) throw new Error('Lost response');
      if (!options.stale)
        member = { ...member, status: config.method === 'delete' ? 'CANCELLED' : 'ACTIVE' };
      failReadback = !!options.failReadback;
    } else if (failReadback && config.url === '/user-subscriptions/me') {
      failReadback = false;
      throw new Error('Readback unavailable');
    }
    return {
      config,
      headers,
      status: 200,
      statusText: 'OK',
      data:
        config.url === '/subscriptions'
          ? { dataList: [plan] }
          : config.url?.includes('price-changes')
            ? { dataList: options.offers ?? [] }
            : { data: member },
    };
  };
  render(
    <MemoryRouter>
      <SubscriptionManagePage />
    </MemoryRouter>,
  );
}

async function submitRenewal(resume = false) {
  fireEvent.click(
    await screen.findByRole('button', { name: resume ? '자동 갱신 재개' : '자동 갱신 해지' }),
  );
  expect(screen.getByText(/지금 추가 결제는 없으며/)).toBeVisible();
  const button = screen.getByRole('button', { name: resume ? '재개 확정' : '해지 확정' });
  fireEvent.click(button);
  expect(screen.getByRole('dialog')).toHaveAttribute('aria-busy', 'true');
  expect(button).toBeDisabled();
  fireEvent.keyDown(document, { key: 'Escape' });
  expect(screen.getByRole('dialog')).toBeVisible();
  fireEvent.click(button);
}

it.each(['MONTHLY', 'YEARLY'] as const)(
  'keeps paid %s dates and verifies each transition once',
  async (billingCycle) => {
    const expiresAt = billingCycle === 'MONTHLY' ? sub.expiresAt : '2027-12-20';
    manage({ ...sub, billingCycle, expiresAt });
    await submitRenewal();
    await submitRenewal(true);
    expect(await screen.findByRole('button', { name: '자동 갱신 해지' })).toBeVisible();
    expect(screen.getByText(/이용 중 · 만료일/)).toHaveTextContent(expiresAt.replace(/-/g, '.'));
    expect(calls.filter((c) => !c.startsWith('get '))).toEqual([
      'delete /user-subscriptions/me',
      'post /user-subscriptions/me/reactivate',
    ]);
  },
);
it.each([{ reject: true }, { stale: true }])(
  'does not replay or infer a cancellation %#',
  async (options) => {
    manage(sub, options);
    await submitRenewal();
    await screen.findByText(/자동 갱신 변경을 확인할 수 없습니다/);
    expect(calls.filter((c) => c.startsWith('delete '))).toHaveLength(1);
    expect(screen.queryByRole('button', { name: '자동 갱신 재개' })).toBeNull();
  },
);
it('holds reactivation with outstanding pricing offers', async () => {
  manage({ ...sub, status: 'CANCELLED' }, { offers: [offer] });
  await submitRenewal(true);
  await screen.findByText(/자동 갱신 변경을 확인할 수 없습니다/);
  expect(calls.every((c) => c.startsWith('get '))).toBe(true);
});
it.each([false, true])('does not refresh or replay a 401 on resume=%s', async (resume) => {
  useAuthStore.getState().login('synthetic', buyer, 'refresh');
  const refresh = vi.spyOn(axios, 'post').mockRejectedValue(new Error('Unexpected refresh'));
  manage({ ...sub, status: resume ? 'CANCELLED' : 'ACTIVE' }, { unauthorized: true });
  await submitRenewal(resume);
  await screen.findByText(/자동 갱신 변경을 확인할 수 없습니다/);
  expect(refresh).not.toHaveBeenCalled();
  expect(calls.filter((call) => !call.startsWith('get '))).toHaveLength(1);
  expect(screen.queryByRole('dialog')).toBeNull();
});
it.each([false, true])('recovers a failed readback with GET only on resume=%s', async (resume) => {
  manage({ ...sub, status: resume ? 'CANCELLED' : 'ACTIVE' }, { failReadback: true });
  await submitRenewal(resume);
  await screen.findByText(/자동 갱신 변경을 확인할 수 없습니다/);
  expect(screen.queryByRole('dialog')).toBeNull();
  const count = calls.length;
  fireEvent.click(screen.getByRole('button', { name: '다시 시도' }));
  await screen.findByRole('button', { name: resume ? '자동 갱신 해지' : '자동 갱신 재개' });
  expect(calls.slice(count)).toContain('get /user-subscriptions/me');
  expect(calls.slice(count).every((call) => call.startsWith('get '))).toBe(true);
  expect(calls.filter((call) => !call.startsWith('get '))).toHaveLength(1);
});
it('holds reactivation after a catalog change', async () => {
  manage({ ...sub, status: 'CANCELLED', subscription: { ...plan, monthlyPriceVersion: 1 } });
  await screen.findByText(/현재 요금 정보를 확인할 수 없어/);
  expect(screen.queryByRole('button', { name: '자동 갱신 재개' })).toBeNull();
});

const requestFields = {
  title: '회원 탈퇴 요청',
  content: '회원 탈퇴를 요청합니다. 미사용 기간과 환불 가능 여부를 확인한 뒤 처리해 주세요.',
  category: 'PRIVACY_DELETION',
  isPublic: 'false',
};
function openWithdrawal(scenario: string) {
  client.defaults.adapter = async (config) => {
    calls.push(config.method + ' ' + config.url);
    const ticket = { ...requestFields, id: 761, isPublic: false, status: 'OPEN' };
    let data: unknown;
    if (config.url === '/users/me') data = buyer;
    else if (config.url === '/user-subscriptions/me')
      data = {
        ...sub,
        status: scenario === 'cancelled' ? 'CANCELLED' : 'ACTIVE',
        userId: scenario === 'wrong subscription' ? 9 : buyer.id,
      };
    else if (config.url === '/questions') {
      bodies.push([Object.fromEntries(config.data.entries()), config.skipAuthReplay]);
      if (scenario === 'lost') throw new Error('lost');
      if (scenario === 'switched') useAuthStore.getState().login('synthetic2', { ...buyer, id: 9 });
      data = { ...ticket, isPublic: scenario === 'public' };
    } else if (config.url === '/questions/761')
      data = {
        ...ticket,
        status: 'IN_PROGRESS',
        user: { id: scenario === 'wrong owner' ? 9 : buyer.id },
      };
    else throw new Error('unexpected request');
    return {
      config,
      status: 200,
      statusText: 'OK',
      headers: { 'x-atstudio-sales-mode': 'STOREFRONT ats-local-18-20261220' },
      data: { data },
    };
  };
  render(
    <MemoryRouter>
      <ProfilePage />
    </MemoryRouter>,
  );
}
it.each(['active', 'cancelled', 'lost', 'public', 'wrong owner', 'switched'])(
  'requests a private review once, without billing or deletion (%s)',
  async (scenario) => {
    openWithdrawal(scenario);
    fireEvent.click(await screen.findByText('회원 탈퇴 요청'));
    const submit = screen.getByText('탈퇴 요청 접수');
    expect(submit).toBeDisabled();
    fireEvent.click(screen.getByLabelText(/탈퇴 요청을 비공개로/));
    fireEvent.click(submit);
    fireEvent.click(submit);
    if (scenario === 'active' || scenario === 'cancelled') {
      expect(await screen.findByText('비공개 접수 내역 #761')).toHaveAttribute(
        'href',
        '/questions/761',
      );
    } else if (scenario === 'switched') {
      await screen.findByText(/내 프로필을 확인할 수 없습니다/);
      expect(screen.queryByText(/#761/)).toBeNull();
    } else {
      await screen.findByText(/접수 여부를 확인하지 못했습니다/);
      expect(screen.queryByText('탈퇴 요청 접수')).toBeNull();
    }
    expect(bodies).toEqual([[requestFields, true]]);
    expect(calls.filter((c) => !c.startsWith('get '))).toEqual(['post /questions']);
  },
);
it('hides the request for a different subscriber', async () => {
  openWithdrawal('wrong subscription');
  await screen.findByText('회원 탈퇴 안내');
  expect(screen.queryByText('회원 탈퇴 요청')).toBeNull();
});
