import axios, { AxiosError, type InternalAxiosRequestConfig } from 'axios';
import { afterEach, beforeEach, expect, it, vi } from 'vitest';
import client from '@/api/client';
import {
  register,
  requestPasswordReset,
  resendVerification,
  resetPassword,
  verifyEmail,
} from '@/api/auth';
import { useAuthStore } from '@/store/authStore';

vi.mock('@/router', () => ({ router: { navigate: vi.fn() } }));

const original = client.defaults.adapter;
const email = 'fixture@example.invalid';
const registration = {
  nickname: 'Fixture',
  email,
  password: 'synthetic',
  phonePersonal: '010-0000-0000',
  phoneCompany: null,
  job: null,
  userType: 'INDIVIDUAL' as const,
  termsAgreed: true,
  privacyAgreed: true,
  marketingAgreed: false,
};
const calls = [
  { url: '/users', invoke: () => register(registration) },
  { url: '/auth/resend-verification', invoke: () => resendVerification(email) },
  { url: '/auth/forgot-password', invoke: () => requestPasswordReset({ email }) },
];

function simulateResponse(elapsed: number, status = 200) {
  const adapter = vi.fn(async (config: InternalAxiosRequestConfig) => {
    if (config.timeout && config.timeout <= elapsed) {
      throw new AxiosError('timeout', 'ECONNABORTED', config);
    }
    const response = { data: { data: { id: 1 } }, headers: {}, status, statusText: '', config };
    if (status >= 400) {
      throw new AxiosError('rejected', 'ERR_BAD_REQUEST', config, undefined, response);
    }
    return response;
  });
  client.defaults.adapter = adapter;
  return adapter;
}

beforeEach(() => {
  vi.stubEnv('VITE_APP_MODE', 'b2-test');
});

afterEach(() => {
  client.defaults.adapter = original;
  useAuthStore.getState().clearSession();
  vi.restoreAllMocks();
  vi.unstubAllEnvs();
});

it.each(calls)('waits for the synchronous B2 mail result on $url', async ({ url, invoke }) => {
  const adapter = simulateResponse(45_000);
  await invoke();
  expect(adapter).toHaveBeenCalledOnce();
  expect(adapter.mock.calls[0][0]).toMatchObject({
    baseURL: '/api',
    method: 'post',
    url,
    timeout: 75_000,
    skipAuthReplay: true,
  });
});

it.each(calls)('holds a B2 timeout or 401 without replay on $url', async ({ invoke }) => {
  useAuthStore.getState().stageTokens('synthetic-access', 'synthetic-refresh');
  const refresh = vi.spyOn(axios, 'post').mockResolvedValue({
    data: { data: { accessToken: 'new-access', refreshToken: 'new-refresh' } },
  });
  const timeout = simulateResponse(75_000);
  await expect(invoke()).rejects.toMatchObject({ code: 'ECONNABORTED' });
  expect(timeout).toHaveBeenCalledOnce();
  const denied = simulateResponse(1, 401);
  await expect(invoke()).rejects.toMatchObject({ response: { status: 401 } });
  expect(denied).toHaveBeenCalledOnce();
  expect(refresh).not.toHaveBeenCalled();
});

it('preserves unrelated B2 requests and caller-supplied limits', async () => {
  const adapter = simulateResponse(1);
  await verifyEmail('fixture');
  await resetPassword('fixture', 'synthetic');
  await client.post('/auth/login', {});
  await client.post('/users', registration, { timeout: 500, skipAuthReplay: true });
  expect(adapter.mock.calls.map(([config]) => config.timeout)).toEqual([
    15_000, 15_000, 15_000, 500,
  ]);
  expect(adapter.mock.calls[3][0].skipAuthReplay).toBe(true);
});

it('keeps ordinary mail requests on their existing defaults', async () => {
  vi.stubEnv('VITE_APP_MODE', '');
  const adapter = simulateResponse(1);
  for (const { invoke } of calls) await invoke();
  expect(adapter).toHaveBeenCalledTimes(3);
  for (const [config] of adapter.mock.calls) {
    expect(config.timeout).toBe(15_000);
    expect(config.skipAuthReplay).toBeUndefined();
  }
});

it('retains the independent PC test budget', async () => {
  vi.stubEnv('MODE', 'sales-pc-test');
  vi.stubEnv('VITE_APP_MODE', 'sales-pc-test');
  vi.stubGlobal('__SALES_RELEASE_ID__', 'ats-pc-15-20261220');
  vi.resetModules();
  try {
    const { default: pcClient } = await import('@/api/client');
    expect(pcClient.defaults.timeout).toBe(110_000);
  } finally {
    vi.unstubAllGlobals();
  }
});
