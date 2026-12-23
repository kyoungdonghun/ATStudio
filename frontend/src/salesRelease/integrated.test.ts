import { afterEach, expect, it, vi } from 'vitest';
import { readPhase } from './hold';
import { safeStorage } from '@/utils/safeStorage';
import client from '@/api/client';
import axios from 'axios';
import { fetchPublicCapabilities } from '@/api/auth';
import { useAuthStore } from '@/store/authStore';
import { localClient } from './requests';

const id = 'ats-local-13r-20261220';
const mode = 'sales-integrated';
const sales = {
  releaseId: id,
  contractVersion: 1,
  environment: 'TEST',
  phase: 'INTEGRATED',
  signupEnabled: false,
  checkoutEnabled: false,
  downloadsEnabled: false,
};
function capabilities(overrides = {}, header = 'INTEGRATED ' + id) {
  vi.stubGlobal(
    'fetch',
    vi.fn(async () =>
      Response.json(
        {
          data: {
            passwordLoginEnabled: true,
            testUsersEnabled: false,
            sales: { ...sales, ...overrides },
          },
        },
        { headers: { 'X-ATStudio-Sales-Mode': header } },
      ),
    ),
  );
}
afterEach(() => {
  vi.restoreAllMocks();
  vi.unstubAllGlobals();
  vi.unstubAllEnvs();
});

it('requires paired TEST app and proxy and cannot activate the prior release', async () => {
  capabilities();
  expect(await readPhase(id, true)).toBe('INTEGRATED');
  expect(await readPhase(id)).toBeNull();
  expect(await readPhase('other-release', true)).toBeNull();
  capabilities({}, 'RESTRICTED ' + id);
  expect(await readPhase(id, true)).toBeNull();
  for (const override of [
    { phase: 'RESTRICTED' },
    { phase: 'HOLD' },
    { environment: 'LIVE' },
    { signupEnabled: true },
    { checkoutEnabled: true },
    { downloadsEnabled: true },
    { extra: true },
  ]) {
    capabilities(override);
    expect(await readPhase(id, true)).toBeNull();
  }
});

it('isolates the integrated rehearsal from candidate and regular sessions', () => {
  vi.stubEnv('VITE_APP_MODE', mode);
  vi.stubGlobal('__SALES_RELEASE_ID__', id);
  safeStorage.setItem('test-scope', 'integration');
  expect(safeStorage.getItem('test-scope')).toBe('integration');
  vi.stubGlobal('__SALES_RELEASE_ID__', 'old-release');
  expect(safeStorage.getItem('test-scope')).toBeNull();
  vi.stubEnv('VITE_APP_MODE', 'sales-candidate');
  expect(safeStorage.getItem('test-scope')).toBeNull();
  vi.stubEnv('VITE_APP_MODE', 'full');
  expect(safeStorage.getItem('test-scope')).toBeNull();
});

it('rejects a changed capabilities response after startup even when the proxy still matches', async () => {
  vi.stubEnv('VITE_APP_MODE', mode);
  vi.stubGlobal('__SALES_RELEASE_ID__', id);
  const body = { passwordLoginEnabled: true, testUsersEnabled: false, sales };
  const get = vi.spyOn(client, 'get').mockResolvedValue({ data: { data: body } });
  await expect(fetchPublicCapabilities()).resolves.toMatchObject({ passwordLoginEnabled: true });
  get.mockResolvedValue({ data: { data: { ...body, sales: { ...sales, phase: 'HOLD' } } } });
  await expect(fetchPublicCapabilities()).rejects.toThrow('환경이 변경');
});

it.each([401, 403])('rejects a mismatched proxy %i before auth side effects', async (status) => {
  vi.stubEnv('VITE_APP_MODE', mode);
  vi.stubGlobal('__SALES_RELEASE_ID__', id);
  vi.stubGlobal('__SALES_ROUTES__', ['GET /api/admin/stats']);
  const post = vi.spyOn(axios, 'post').mockRejectedValue(new Error('unexpected refresh'));
  const sync = vi.fn();
  const previous = useAuthStore.getState();
  try {
    useAuthStore.setState({ role: 'ADMIN', refreshCurrentUser: sync });
    safeStorage.setItem('refreshToken', 'synthetic');
    const adapter = vi.fn(async (config) => {
      throw { config, response: { status, headers: { 'x-atstudio-sales-mode': 'HOLD ' + id } } };
    });
    await expect(client.get('/admin/stats', { adapter })).rejects.toThrow('환경이 변경');
    expect(post).not.toHaveBeenCalled();
    expect(sync).not.toHaveBeenCalled();
    expect(adapter).toHaveBeenCalledTimes(1);
    expect(safeStorage.getItem('refreshToken')).toBe('synthetic');
  } finally {
    safeStorage.removeItem('refreshToken');
    useAuthStore.setState(previous);
  }
});

it('binds a refresh and its replay to the integrated release', async () => {
  vi.stubEnv('VITE_APP_MODE', mode);
  vi.stubGlobal('__SALES_RELEASE_ID__', id);
  vi.stubGlobal('__SALES_ROUTES__', ['POST /api/likes/{trackId}']);
  const marker = 'INTEGRATED ' + id;
  const headers = { 'x-atstudio-sales-mode': marker };
  const post = vi.spyOn(axios, 'post').mockResolvedValue({
    headers,
    data: { data: { accessToken: 'new', refreshToken: 'renewed' } },
  });
  const previous = useAuthStore.getState();
  try {
    safeStorage.setItem('refreshToken', 'synthetic');
    const adapter = vi.fn(async (config) => {
      if (!config._retry) throw { config, response: { status: 401, headers } };
      return { status: 201, statusText: 'Created', config, headers, data: {} };
    });
    await client.post('/likes/1', {}, { adapter });
    expect(post).toHaveBeenCalledWith(
      '/api/auth/refresh',
      { refreshToken: 'synthetic' },
      {
        headers: { 'X-ATStudio-App-Mode': marker },
      },
    );
    expect(adapter).toHaveBeenCalledTimes(2);
    for (const [config] of adapter.mock.calls)
      expect(config.headers.get('X-ATStudio-App-Mode')).toBe(marker);
  } finally {
    safeStorage.clear();
    useAuthStore.setState(previous);
  }
});

it('binds diagnostic writes to the integrated release too', async () => {
  capabilities();
  const api = localClient(id, vi.fn(), true);
  await api.request('auth/login', { synthetic: true });
  expect(fetch).toHaveBeenCalledWith(
    '/api/auth/login',
    expect.objectContaining({
      headers: expect.objectContaining({ 'X-ATStudio-App-Mode': 'INTEGRATED ' + id }),
    }),
  );
});

it('dispatches the entire shared integration contract and marks each write', async () => {
  // Read the reviewed server manifest in the test process, never under Vite's public root.
  const { readFileSync } = await vi.importActual<{
    readFileSync(path: string, encoding: 'utf8'): string;
  }>('node:fs');
  const routeText = readFileSync('../src/salesRelease/resources/integrated-routes.txt', 'utf8');
  const routes = routeText.trim().split(/\r?\n/);
  expect(new Set(routes).size).toBe(125);
  vi.stubEnv('VITE_APP_MODE', mode);
  vi.stubGlobal('__SALES_RELEASE_ID__', id);
  vi.stubGlobal('__SALES_ROUTES__', routes);
  const marker = 'INTEGRATED ' + id;
  for (const route of routes) {
    const [method, template] = route.split(' ');
    const url = template
      .slice(4)
      .replace(/\{(?:key|orderID)\}/g, 'K_1')
      .replace(/\{\w+\}/g, '1');
    const adapter = vi.fn(async (config) => {
      if (method !== 'GET') expect(config.headers.get('X-ATStudio-App-Mode')).toBe(marker);
      return {
        config,
        status: 200,
        statusText: 'OK',
        headers: { 'x-atstudio-sales-mode': marker },
        data: {},
      };
    });
    await client.request({
      url,
      method,
      adapter,
      data: method === 'PUT' ? new FormData() : undefined,
    });
    expect(adapter, route).toHaveBeenCalledTimes(1);
  }
});

it('rejects stale admin data arriving after a session change', async () => {
  vi.stubEnv('VITE_APP_MODE', mode);
  vi.stubGlobal('__SALES_RELEASE_ID__', id);
  vi.stubGlobal('__SALES_ROUTES__', ['GET /api/admin/stats']);
  const adapter = vi.fn(async (config) => {
    useAuthStore.getState().clearSession();
    return {
      config,
      status: 200,
      statusText: 'OK',
      headers: { 'x-atstudio-sales-mode': 'INTEGRATED ' + id },
      data: {},
    };
  });
  await expect(client.get('/admin/stats', { adapter })).rejects.toThrow(
    'Stale authentication session',
  );
});

it('holds replacement audio while retaining metadata updates in the local trial', async () => {
  vi.stubEnv('VITE_APP_MODE', mode);
  vi.stubGlobal('__SALES_RELEASE_ID__', id);
  vi.stubGlobal('__SALES_ROUTES__', ['PUT /api/tracks/{trackId}']);
  const adapter = vi.fn().mockResolvedValue({
    data: {},
    config: {},
    status: 200,
    headers: { 'x-atstudio-sales-mode': 'INTEGRATED ' + id },
  });
  const changes = new FormData();
  changes.append('title', 'Updated');
  await client.put('/tracks/1', changes, { adapter });
  changes.append('audioFile', new File(['test'], 'replacement.wav'));
  await expect(client.put('/tracks/1', changes, { adapter })).rejects.toThrow('중단');
  expect(adapter).toHaveBeenCalledTimes(1);
});

it('drops held actions before adapter dispatch and retains permitted member edits', async () => {
  vi.stubEnv('VITE_APP_MODE', mode);
  vi.stubGlobal('__SALES_ROUTES__', [
    'POST /api/likes/{trackId}',
    'GET /api/tracks/{trackId}/stream',
  ]);
  vi.stubGlobal('__SALES_RELEASE_ID__', id);
  const adapter = vi.fn().mockResolvedValue({
    data: {},
    config: {},
    status: 200,
    headers: { 'x-atstudio-sales-mode': 'INTEGRATED ' + id },
  });
  for (const url of [
    '/users',
    '/payments/billing-agreements/confirm',
    '/likes/../users',
    '/admin/mail-campaigns',
    '/auth/reset-password',
    '/tracks/4/download',
  ]) {
    await expect(client.post(url, {}, { adapter })).rejects.toThrow('중단');
  }
  expect(adapter).not.toHaveBeenCalled();
  await client.post('/likes/42', {}, { adapter });
  await client.get('/tracks/23/stream', { adapter });
  expect(adapter).toHaveBeenCalledTimes(2);
  adapter.mockResolvedValueOnce({ data: {}, config: {}, status: 200, headers: {} });
  await expect(client.get('/tracks/23/stream', { adapter })).rejects.toThrow('환경이 변경');
});

it('keeps all member and administrator paths and holds checkout returns', async () => {
  async function loadRoutes(value: string) {
    vi.stubEnv('VITE_APP_MODE', value);
    vi.resetModules();
    const { routes } = await import('@/router');
    return routes;
  }
  const base = await loadRoutes('full');
  const integrated = await loadRoutes(mode);
  for (const i of [0, 1]) {
    expect(integrated[i].children?.map((r) => r.path)).toEqual(
      base[i].children?.map((r) => r.path),
    );
  }
  const payment = integrated[1].children?.find((r) => r.path === 'payments')?.element;
  expect(payment).toBeTruthy();
  expect(payment).not.toMatchObject({ type: 'section' });
  for (const path of [
    '/subscriptions/checkout',
    '/subscriptions/checkout/success',
    '/subscriptions/checkout/fail',
  ]) {
    expect(integrated[0].children?.find((r) => r.path === path)?.element).toMatchObject({
      props: { children: { type: 'section' } },
    });
  }
});

it('matches numeric IDs, setting keys and order IDs against the server grammar', async () => {
  vi.stubEnv('VITE_APP_MODE', mode);
  vi.stubGlobal('__SALES_ROUTES__', [
    'GET /api/tracks/{trackId}/stream',
    'GET /api/settings/{key}',
    'GET /api/payments/orders/{orderID}/outcome',
  ]);
  vi.stubGlobal('__SALES_RELEASE_ID__', id);
  const adapter = vi.fn().mockResolvedValue({
    data: {},
    config: {},
    status: 200,
    headers: { 'x-atstudio-sales-mode': 'INTEGRATED ' + id },
  });
  for (const key of ['0', '01', 'letters', '-1', '1'.repeat(20)]) {
    await expect(client.get('/tracks/' + key + '/stream', { adapter })).rejects.toThrow('중단');
  }
  for (const key of ['', 'A'.repeat(129), 'bad.key', '%2F']) {
    await expect(client.get('/settings/' + key, { adapter })).rejects.toThrow('중단');
    await expect(client.get('/payments/orders/' + key + '/outcome', { adapter })).rejects.toThrow(
      '중단',
    );
  }
  expect(adapter).not.toHaveBeenCalled();
  await client.get('/tracks/' + '1'.repeat(19) + '/stream', { adapter });
  await client.get('/settings/COMPANY_CERT_GUIDE', { adapter });
  await client.get('/payments/orders/' + 'a_-0'.repeat(32) + '/outcome', { adapter });
  expect(adapter).toHaveBeenCalledTimes(3);
});
