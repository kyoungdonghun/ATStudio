import { act, fireEvent, render, screen, waitFor } from '@testing-library/react';
import { createMemoryRouter, RouterProvider } from 'react-router-dom';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import TrialSessionBoundary from './TrialSessionBoundary';
import axios from 'axios';
import client from '@/api/client';
import { replaceSessionTokens, useAuthStore } from '@/store/authStore';
import { safeStorage } from '@/utils/safeStorage';
import { useToastStore } from '@/store/toastStore';
import type { MeResponse } from '@/api/auth';

vi.mock('@/router', () => ({ router: { navigate: vi.fn() } }));

const me: MeResponse = {
  id: 40,
  trialConsentRequired: true,
  role: 'USER',
  nickname: '시험',
  userType: 'INDIVIDUAL',
  email: 'trial@example.invalid',
  phonePersonal: null,
  phoneCompany: null,
  job: null,
  companyName: null,
  isVerified: true,
  createdAt: '2026-12-12',
};
const policies = {
  terms: { version: 'v1', text: '시험 약관 내용' },
  privacy: { version: 'p1', text: '시험 개인정보 내용' },
  marketing: { version: 'a1', text: '시험 마케팅 내용' },
};
const initialAdapter = client.defaults.adapter;
const mutations = vi.fn();
const current = vi.fn();
const texts = vi.fn();

function mount() {
  const router = createMemoryRouter(
    [
      {
        element: <TrialSessionBoundary />,
        children: [
          { path: '/order', element: <p>기존 주문</p> },
          { path: '/tracks', element: <p>음원 목록</p> },
          { path: '/login', element: <p>로그인</p> },
        ],
      },
    ],
    { initialEntries: ['/order'] },
  );
  render(<RouterProvider router={router} />);
  return router;
}
function signIn(user: MeResponse = me) {
  useAuthStore.getState().login('local', user);
}
async function required() {
  const submit = await screen.findByText('동의하고 계속하기');
  for (const label of [/만 14세/, /이용약관 동의/, /개인정보 수집·이용 동의 \(필수\)/]) {
    expect(submit).toBeDisabled();
    fireEvent.click(screen.getByLabelText(label));
  }
  expect(submit).toBeEnabled();
  return submit;
}

beforeEach(() => {
  localStorage.clear();
  vi.stubEnv('VITE_APP_MODE', 'b2-test');
  useAuthStore.getState().clearSession();
  current.mockReset().mockReturnValue(me);
  texts.mockReset().mockReturnValue(policies);
  mutations.mockReset().mockReturnValue({ ...me, trialConsentRequired: false });
  client.defaults.adapter = async (config) => {
    let data;
    if (config.url === '/utils/public-capabilities') data = { signupPolicies: texts() };
    else if (config.url === '/users/me' && config.method === 'get') data = await current();
    else {
      const result = await mutations(
        config.url,
        config.data && JSON.parse(config.data),
        config.skipAuthReplay,
      );
      if (result?.errorCode)
        throw { config, response: { status: result.status || 409, data: result.blob || result } };
      data = result;
    }
    return {
      data: { data },
      status: config.url === '/auth/logout' ? 204 : 200,
      config,
      statusText: 'OK',
      headers: {},
    };
  };
});
afterEach(() => {
  vi.restoreAllMocks();
  vi.unstubAllEnvs();
  client.defaults.adapter = initialAdapter;
});

describe('B2 trial status before mounting routes', () => {
  it.each(['login', 'stage', 'refresh', 'replacement'])(
    'rolls back partial writes for %s only',
    (kind) => {
      if (kind === 'refresh') useAuthStore.getState().login('first', me, 'first-refresh');
      const actual = safeStorage.setItem;
      vi.spyOn(safeStorage, 'setItem').mockImplementation((key, value) => {
        if (key === 'user' && (kind === 'login' || kind === 'replacement')) {
          if (kind === 'replacement') {
            actual('accessToken', 'second');
            actual('refreshToken', 'second-refresh');
          }
          return false;
        }
        if (key === 'refreshToken' && (kind === 'refresh' || kind === 'stage')) return false;
        return actual(key, value);
      });
      expect(() => {
        if (kind === 'refresh') replaceSessionTokens('new', 'new-refresh');
        else if (kind === 'stage') useAuthStore.getState().stageTokens('new', 'new-refresh');
        else useAuthStore.getState().login('new', me, 'new-refresh');
      }).toThrow();
      expect(localStorage.getItem('accessToken')).toBe(kind === 'replacement' ? 'second' : null);
      expect(localStorage.getItem('refreshToken')).toBe(
        kind === 'replacement' ? 'second-refresh' : null,
      );
      expect(localStorage.getItem('user')).toBeNull();
    },
  );

  it.each(['access', 'refresh'])(
    'rejects a late 401 if the other tab changes the %s token',
    async (field) => {
      useAuthStore.getState().login('first', me, 'first-refresh');
      const refresh = vi.spyOn(axios, 'post').mockRejectedValue(new Error('unexpected refresh'));
      mutations.mockImplementationOnce(() => {
        if (field === 'access') localStorage.setItem('accessToken', 'second');
        localStorage.setItem('refreshToken', 'second-refresh');
        return { errorCode: 'EXPIRED', status: 401 };
      });
      await expect(client.post('/orders')).rejects.toBeDefined();
      expect(refresh).not.toHaveBeenCalled();
      expect(mutations).toHaveBeenCalledTimes(1);
      expect(localStorage.getItem('refreshToken')).toBe('second-refresh');
      expect(useAuthStore.getState().accessToken).toBe('first');
    },
  );

  it.each([true, false])(
    'does not touch replacement storage while refreshing (success=%s)',
    async (success) => {
      useAuthStore.getState().login('first', me, 'first-refresh');
      const refresh = vi.spyOn(axios, 'post').mockImplementationOnce(async () => {
        localStorage.setItem('accessToken', 'second');
        localStorage.setItem('refreshToken', 'second-refresh');
        if (!success) throw new Error('expired');
        return { data: { data: { accessToken: 'renewed', refreshToken: 'renewed-refresh' } } };
      });
      mutations.mockReturnValueOnce({ errorCode: 'EXPIRED', status: 401 });
      await expect(client.post('/orders')).rejects.toBeDefined();
      expect(refresh).toHaveBeenCalledWith('/api/auth/refresh', { refreshToken: 'first-refresh' });
      expect(localStorage.getItem('accessToken')).toBe('second');
      expect(localStorage.getItem('refreshToken')).toBe('second-refresh');
      expect(useAuthStore.getState().accessToken).toBe('first');
      expect(mutations).toHaveBeenCalledTimes(1);
    },
  );

  it('shares a valid same-session refresh across two requests', async () => {
    useAuthStore.getState().login('first', me, 'first-refresh');
    const refresh = vi.spyOn(axios, 'post').mockResolvedValue({
      data: { data: { accessToken: 'renewed', refreshToken: 'renewed-refresh' } },
    });
    mutations
      .mockReturnValueOnce({ errorCode: 'EXPIRED', status: 401 })
      .mockReturnValueOnce({ errorCode: 'EXPIRED', status: 401 });
    await Promise.all([client.get('/orders'), client.get('/licenses')]);
    expect(refresh).toHaveBeenCalledTimes(1);
    expect(mutations).toHaveBeenCalledTimes(4);
    expect(useAuthStore.getState().accessToken).toBe('renewed');
    expect(localStorage.getItem('refreshToken')).toBe('renewed-refresh');
  });

  it('leaves anonymous listeners and administrators outside the review', () => {
    mount();
    expect(screen.getByText('기존 주문')).toBeInTheDocument();
    act(() => signIn({ ...me, role: 'ADMIN', trialConsentRequired: false }));
    expect(screen.getByText('기존 주문')).toBeInTheDocument();
    expect(texts).not.toHaveBeenCalled();
  });

  it('refreshes a restored session before access and blocks an old version', async () => {
    useAuthStore.setState({
      accessToken: 'saved',
      user: { ...me, trialConsentRequired: false },
      role: 'USER',
    });
    localStorage.setItem('accessToken', 'saved');
    mount();
    expect(screen.queryByText('기존 주문')).toBeNull();
    await screen.findByText('가오픈 이용 조건 확인');
    expect(current).toHaveBeenCalledTimes(1);
    expect(mutations).not.toHaveBeenCalled();
  });

  it('keeps an unknown status closed and can retry', async () => {
    const user = { ...me };
    delete user.trialConsentRequired;
    current.mockReturnValueOnce(user).mockReturnValueOnce({ ...me, trialConsentRequired: false });
    signIn(user);
    mount();
    fireEvent.click(await screen.findByText('다시 시도'));
    await screen.findByText('기존 주문');
  });

  it('requires complete policy text, age and two consents, leaves marketing off and never replays the order', async () => {
    texts.mockReturnValueOnce({ ...policies, privacy: { version: 'p1', text: ' ' } });
    signIn();
    mount();
    fireEvent.click(await screen.findByText('다시 시도'));
    const submit = await required();
    for (const policy of Object.values(policies))
      expect(screen.getByText(policy.text)).toBeInTheDocument();
    expect(screen.getByLabelText(/마케팅 정보 수신 동의 \(선택\)/)).not.toBeChecked();
    fireEvent.click(submit);
    await screen.findByText('음원 목록');
    expect(mutations).toHaveBeenCalledTimes(1);
    expect(mutations).toHaveBeenCalledWith(
      '/users/me/trial-consent',
      {
        termsVersion: 'v1',
        privacyVersion: 'p1',
        ageConfirmed: true,
        termsAgreed: true,
        privacyAgreed: true,
        marketingAgreed: false,
      },
      true,
    );
  });

  it('clears every choice on conflict and submits the new version and voluntary opt-in only on request', async () => {
    mutations.mockReturnValueOnce({ errorCode: 'CONSENT_VERSION_CHANGED' });
    texts
      .mockReturnValueOnce(policies)
      .mockReturnValue({ ...policies, terms: { version: 'v2', text: '새 원문' } });
    signIn();
    mount();
    const submit = await required();
    const optIn = /마케팅 정보 수신 동의 \(선택\)/;
    fireEvent.click(screen.getByLabelText(optIn));
    fireEvent.click(submit);
    await screen.findByText('새 원문');
    expect(screen.getByLabelText(optIn)).not.toBeChecked();
    expect(screen.getByLabelText(/만 14세/)).not.toBeChecked();
    const repeat = await required();
    fireEvent.click(screen.getByLabelText(optIn));
    fireEvent.click(repeat);
    await screen.findByText('음원 목록');
    expect(mutations).toHaveBeenLastCalledWith(
      '/users/me/trial-consent',
      expect.objectContaining({
        termsVersion: 'v2',
        marketingAgreed: true,
        marketingVersion: 'a1',
      }),
      true,
    );
  });

  it.each([
    ['로그아웃', '로그인'],
    ['동의하지 않고 로그아웃 후 공개 음원 듣기', '음원 목록'],
  ])('allows %s without agreeing', async (label, target) => {
    signIn();
    mount();
    fireEvent.click(await screen.findByText(label));
    await screen.findByText(target);
    expect(useAuthStore.getState().user).toBeNull();
    expect(mutations).toHaveBeenCalledTimes(1);
    expect(mutations.mock.calls[0][0]).toBe('/auth/logout');
  });

  it.each([false, true])(
    'requires password and deliberate confirmation to withdraw, pending=%s',
    async (pending) => {
      if (pending) mutations.mockReturnValueOnce({ errorCode: 'TRIAL_ERASURE_PENDING' });
      const key = 'atstudio.pilot.session';
      for (const [id, user] of [
        ['old', me],
        ['older', me],
        ['other', { ...me, id: 88 }],
        ['admin', { ...me, role: 'ADMIN' }],
      ] as const) {
        localStorage.setItem(key + '.' + id, JSON.stringify({ id, user }));
        localStorage.setItem(key + '.' + id + '.active', '1');
      }
      localStorage.setItem(key, 'old');
      signIn();
      mount();
      fireEvent.click(await screen.findByText('가오픈 회원 탈퇴'));
      const withdraw = screen.getByText('탈퇴 확정');
      expect(withdraw).toBeDisabled();
      fireEvent.change(screen.getByLabelText('현재 비밀번호'), { target: { value: 'local-only' } });
      expect(withdraw).toBeDisabled();
      fireEvent.click(screen.getByLabelText(/시험 정보 삭제/));
      fireEvent.click(withdraw);
      await screen.findByText('음원 목록');
      expect(mutations).toHaveBeenCalledWith('/users/me', { password: 'local-only' }, true);
      expect(localStorage.getItem(key)).toBeNull();
      for (const id of ['old', 'older']) {
        expect(localStorage.getItem(key + '.' + id)).toBeNull();
        expect(localStorage.getItem(key + '.' + id + '.active')).toBeNull();
      }
      for (const id of ['admin', 'other']) {
        expect(localStorage.getItem(key + '.' + id)).toBeTruthy();
        expect(localStorage.getItem(key + '.' + id + '.active')).toBe('1');
      }
      expect(useAuthStore.getState().user).toBeNull();
      if (pending)
        expect(useToastStore.getState().toasts.slice(-1)[0]?.message).toContain('남은 정보의 파기');
    },
  );

  it('blocks protected actions on a new version and does not replay after consent', async () => {
    signIn({ ...me, trialConsentRequired: false });
    mount();
    mutations.mockReturnValueOnce({ errorCode: 'TRIAL_CONSENT_REQUIRED', status: 403 });
    await act(async () => {
      await expect(client.post('/orders')).rejects.toBeDefined();
    });
    fireEvent.click(await required());
    await screen.findByText('음원 목록');
    expect(mutations.mock.calls.map((args) => args[0])).toEqual([
      '/orders',
      '/users/me/trial-consent',
    ]);
  });

  it('ignores an old acceptance response when the signed-in user changes', async () => {
    let finish!: (value: MeResponse) => void;
    mutations.mockImplementationOnce(
      () =>
        new Promise((resolve) => {
          finish = resolve;
        }),
    );
    signIn();
    mount();
    fireEvent.click(await required());
    await waitFor(() => expect(mutations).toHaveBeenCalledTimes(1));
    act(() => signIn({ ...me, id: 50 }));
    await act(async () => {
      finish({ ...me, trialConsentRequired: false });
    });
    expect(useAuthStore.getState().user?.id).toBe(50);
    expect(useAuthStore.getState().trialStatus).toBe('required');
  });

  it('keeps a rejected withdrawal signed in and clears the secret', async () => {
    mutations.mockReturnValueOnce({ errorCode: 'BAD_PASSWORD', status: 400 });
    signIn();
    mount();
    fireEvent.click(await screen.findByText('가오픈 회원 탈퇴'));
    const input = screen.getByLabelText('현재 비밀번호');
    fireEvent.change(input, { target: { value: 'local-only' } });
    fireEvent.click(screen.getByLabelText(/시험 정보 삭제/));
    fireEvent.click(screen.getByText('탈퇴 확정'));
    await screen.findByText(/탈퇴 완료를 확인하지 못했습니다/);
    expect(input).toHaveValue('');
    expect(useAuthStore.getState().trialStatus).toBe('required');
  });

  it('renders only the policy version label and refuses cross-tab approval', async () => {
    texts.mockReturnValue({ ...policies, terms: { version: 'v1@contenthash', text: '약관' } });
    signIn();
    mount();
    const submit = await required();
    expect(screen.getByText('이용약관 원문 (v1)')).toBeInTheDocument();
    expect(screen.queryByText(/contenthash/)).toBeNull();
    localStorage.setItem('accessToken', 'changed');
    fireEvent.click(submit);
    await screen.findByText(/다른 창의 로그인 상태가 바뀌었습니다/);
    expect(mutations).not.toHaveBeenCalled();
  });

  it('holds the original download before dispatch without changing consent', async () => {
    signIn({ ...me, trialConsentRequired: false });
    const adapter = vi.fn();
    const status = useAuthStore.getState().trialStatus;
    await expect(
      client.get('/tracks/1/download', { responseType: 'blob', adapter }),
    ).rejects.toThrow('조회만');
    expect(adapter).not.toHaveBeenCalled();
    expect(useAuthStore.getState().trialStatus).toBe(status);
    expect(useAuthStore.getState().user?.id).toBe(me.id);
  });

  it('handles an authenticated Blob error and drops the session on trial closure', async () => {
    signIn({ ...me, trialConsentRequired: false });
    mount();
    const body = JSON.stringify({ errorCode: 'TRIAL_CONSENT_REQUIRED' });
    const blob = new Blob([body], { type: 'application/json' });
    if (typeof blob.text !== 'function') {
      Object.defineProperty(blob, 'text', { value: async () => body });
    }
    const adapter = vi.fn<import('axios').AxiosAdapter>(async (config) => {
      throw { config, response: { status: 403, data: blob } };
    });
    await act(async () => {
      await expect(
        client.get('/licenses/me', { responseType: 'blob', adapter }),
      ).rejects.toMatchObject({ response: { status: 403, data: blob } });
    });
    await screen.findByText('가오픈 이용 조건 확인');
    expect(adapter).toHaveBeenCalledTimes(1);
    expect(adapter.mock.calls[0][0].headers.get('Authorization')).toBe('Bearer local');
    expect(useAuthStore.getState().trialStatus).toBe('required');
    mutations.mockReturnValueOnce({ errorCode: 'TRIAL_CLOSED', status: 403 });
    await act(async () => {
      await expect(client.post('/users/me/trial-consent')).rejects.toBeDefined();
    });
    expect(useAuthStore.getState().user).toBeNull();
  });
});
