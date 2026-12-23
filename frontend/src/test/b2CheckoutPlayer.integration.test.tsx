import { Profiler } from 'react';
import { act, fireEvent, render, screen, waitFor } from '@testing-library/react';
import { Link, MemoryRouter, Route, Routes } from 'react-router-dom';
import { afterEach, beforeEach, expect, it, vi } from 'vitest';
import PlayerBar from '@/layouts/PlayerBar';
import SubscriptionPaymentPage from '@/pages/subscriber/SubscriptionPaymentPage';
import { useAuthStore } from '@/store/authStore';
import { useLikeStore } from '@/store/likeStore';
import { usePlayerStore } from '@/store/playerStore';

const api = vi.hoisted(() => {
  vi.stubEnv('VITE_APP_MODE', 'b2-test');
  return { get: vi.fn(), post: vi.fn() };
});
vi.mock('@/api/client', () => ({
  default: api,
  getApiErrorCode: vi.fn(),
  toUploadUrl: () => null,
}));
vi.mock('@/components/player/WaveformCanvas', () => ({ default: () => null }));

const subscription = {
  id: 4,
  userId: 7,
  status: 'ACTIVE',
  billingCycle: 'MONTHLY',
  subscription: { id: 1, userType: 'INDIVIDUAL' },
};

function mountCallback(scenario: 'success' | 'fail', outcomeGate?: Promise<void>) {
  const success = scenario === 'success';
  const query = success ? 'authKey=fixture&customerKey=fixture' : 'code=NOT_SUPPORTED_CARD_TYPE';
  let active = false;
  const response = (data: unknown) => ({ data: { data } });
  api.get.mockImplementation(async (url: string) => {
    switch (url) {
      case '/user-subscriptions/me':
        if (!active || useAuthStore.getState().user?.id !== 7)
          throw { response: { status: 403, data: { errorCode: 'NO_ACTIVE_SUBSCRIPTION' } } };
        return response(subscription);
      case '/payments/orders/fixture/outcome':
        await outcomeGate;
        return response({
          purpose: 'SUBSCRIBE',
          orderStatus: active ? 'DONE' : 'IN_PROGRESS',
          userSubscriptionId: 4,
          targetSubscriptionId: 1,
          targetBillingCycle: 'MONTHLY',
        });
      case '/payments/billing-agreements/me':
        return response({ provider: 'TOSS', status: 'ACTIVE', subscription });
      default:
        throw new Error('unexpected request');
    }
  });
  let commit!: () => void;
  let rejectConfirmation!: () => void;
  api.post.mockImplementation(
    (url: string) =>
      new Promise((resolve, reject) => {
        if (url !== '/payments/billing-agreements/confirm') throw new Error('unexpected mutation');
        rejectConfirmation = () => reject(new Error('stale session'));
        commit = () => {
          active = true;
          resolve(response({ orderStatus: 'DONE' }));
        };
      }),
  );
  render(
    <MemoryRouter
      initialEntries={[
        '/subscriptions/checkout/' + scenario + '?orderId=fixture&amount=9900&' + query,
      ]}
    >
      <PlayerBar />
      <Link to="/tracks">곡 목록으로</Link>
      <Routes>
        <Route path="/subscriptions/checkout/:result" element={<SubscriptionPaymentPage />} />
        <Route path="/tracks" element={<div>곡 목록 화면</div>} />
        <Route path="/subscriptions/manage" element={<div>관리 화면</div>} />
      </Routes>
    </MemoryRouter>,
  );
  return { commit: () => commit(), reject: () => rejectConfirmation() };
}

function login(id: number) {
  useAuthStore.getState().login(
    'fixture-' + id,
    {
      id,
      userType: 'INDIVIDUAL',
      nickname: 'fixture',
      role: 'USER',
      email: 'fixture@example.invalid',
      phonePersonal: null,
      phoneCompany: null,
      job: null,
      companyName: null,
      isVerified: true,
      trialConsentRequired: false,
      createdAt: '2026-12-13',
    },
    'fixture-refresh-' + id,
  );
}

beforeEach(() => {
  vi.stubEnv('VITE_APP_MODE', 'b2-test');
  login(7);
  usePlayerStore.setState({
    currentTrack: {
      id: 1,
      title: 'fixture',
      artistName: 'fixture',
      duration: 30,
      waveformData: null,
      thumbnail: null,
    },
  });
  useLikeStore.setState({ loaded: true });
});

afterEach(() => {
  useAuthStore.getState().clearSession();
  vi.unstubAllEnvs();
  vi.resetAllMocks();
});

// The current B2 hold applies even after checkout. Observe the player re-read
// rather than relying on a download action unavailable since WI130.
async function expectHeldRefresh() {
  await waitFor(() =>
    expect(api.get.mock.calls.filter(([url]) => url === '/user-subscriptions/me')).toHaveLength(3),
  );
  expect(screen.queryByTitle('음원 다운로드')).toBeNull();
  expect(screen.queryByRole('button', { name: '구독하기' })).toBeNull();
  expect(screen.queryByText('구독 상태 다시 확인')).toBeNull();
}

it('updates the mounted player after subscription checkout without a page reload', async () => {
  const { commit } = mountCallback('success');
  await screen.findAllByRole('button', { name: '구독하기' });
  const slider = screen.getByRole('slider', { name: '재생 위치' });
  commit();
  await screen.findByText('관리 화면');
  await expectHeldRefresh();
  expect(screen.queryByRole('button', { name: '구독하기' })).toBeNull();
  expect(screen.getByRole('slider', { name: '재생 위치' })).toBe(slider);
  // Player before checkout, authoritative callback check, mounted player after checkout.
  expect(api.get.mock.calls.filter(([url]) => url === '/user-subscriptions/me')).toHaveLength(3);
  expect(api.post).toHaveBeenCalledTimes(1);
});

it('shows the active subscriber controls after B2 checkout without exposing downloads or inheriting access', async () => {
  usePlayerStore.setState({ currentTrack: null });
  const { commit } = mountCallback('success');
  await screen.findAllByRole('button', { name: '구독하기' });
  expect(screen.queryByLabelText('이전 곡')).toBeNull();
  commit();
  await screen.findByText('관리 화면');
  await screen.findAllByLabelText('이전 곡');
  expect(screen.queryByTitle('음원 다운로드')).toBeNull();
  act(() => login(8));
  await screen.findAllByRole('button', { name: '구독하기' });
  expect(screen.queryByLabelText('이전 곡')).toBeNull();
});

it('does not grant player access for an unresolved failure redirect', async () => {
  mountCallback('fail');
  await screen.findByText(/작업을 다시 실행하지 말고/);
  await screen.findAllByRole('button', { name: '구독하기' });
  expect(screen.queryByTitle('음원 다운로드')).toBeNull();
  expect(api.post).not.toHaveBeenCalled();
});

it.each(['confirm', 'outcome'])(
  'refreshes only the player if %s settles after leaving checkout',
  async (stage) => {
    let release!: () => void;
    const gate = new Promise<void>((resolve) => {
      release = resolve;
    });
    const { commit } = mountCallback('success', gate);
    await screen.findAllByRole('button', { name: '구독하기' });
    if (stage === 'outcome') {
      commit();
      await waitFor(() =>
        expect(api.get.mock.calls.some(([url]) => url.includes('/outcome'))).toBe(true),
      );
    }
    fireEvent.click(screen.getByText('곡 목록으로'));
    await screen.findByText('곡 목록 화면');
    if (stage === 'confirm') commit();
    release();
    await expectHeldRefresh();
    expect(screen.getByText('곡 목록 화면')).toBeVisible();
    expect(api.post).toHaveBeenCalledTimes(1);
    expect(api.get.mock.calls.filter(([url]) => url.includes('/outcome'))).toHaveLength(1);
  },
);

it.each([7, 8])(
  'never reads the prior order after starting a new session for user %i',
  async (id) => {
    const { reject } = mountCallback('success');
    await screen.findAllByRole('button', { name: '구독하기' });
    act(() => login(id));
    await act(async () => reject());
    expect(api.get.mock.calls.some(([url]) => url.includes('/outcome'))).toBe(false);
    expect(api.post).toHaveBeenCalledTimes(1);
    expect(screen.queryByText('관리 화면')).toBeNull();
    expect(screen.getByRole('alert')).toHaveTextContent(/내 구독/);
    expect(screen.queryByText('상태 다시 확인')).toBeNull();
  },
);

it('never renders the prior active download control when switching accounts in full mode', async () => {
  vi.stubEnv('VITE_APP_MODE', 'full');
  login(7);
  const nextUserFrames: boolean[] = [];
  api.get.mockImplementation(async () => {
    if (useAuthStore.getState().user?.id === 7) return { data: { data: subscription } };
    throw { response: { status: 403, data: { errorCode: 'NO_ACTIVE_SUBSCRIPTION' } } };
  });
  render(
    <MemoryRouter>
      <Profiler
        id="player"
        onRender={() => {
          if (useAuthStore.getState().user?.id === 8)
            nextUserFrames.push(Boolean(document.querySelector('[title="음원 다운로드"]')));
        }}
      >
        <PlayerBar />
      </Profiler>
    </MemoryRouter>,
  );
  await screen.findAllByTitle('음원 다운로드');
  act(() => login(8));
  await screen.findAllByRole('button', { name: '구독하기' });
  expect(nextUserFrames.length).toBeGreaterThan(0);
  expect(nextUserFrames).not.toContain(true);
});
