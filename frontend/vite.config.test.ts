// @vitest-environment node

import { describe, expect, it, vi } from 'vitest';
import {
  buildAllowedHosts,
  createViteConfig,
  INTERNAL_CLIENT_IP_HEADER,
  rewriteProxyIdentityHeaders,
} from './vite.config';

Object.defineProperty(globalThis, 'localStorage', {
  configurable: true,
  value: { clear: vi.fn() },
});
Object.defineProperty(globalThis, 'sessionStorage', {
  configurable: true,
  value: { clear: vi.fn() },
});

describe('vite acceptance ingress configuration', () => {
  it('isolates the PC trial and keeps the production SDK loader', () => {
    const env = { ATS_SALES_RELEASE_ID: 'ats-pc-15-20261220' };
    const config = createViteConfig(env, 'sales-pc-test');
    expect(config.root).toMatch(/[\\/]sales-pc-test$/);
    expect(config.build?.outDir).toMatch(/[\\/]dist-sales-pc-test$/);
    expect(config.resolve?.alias).toHaveProperty('@/router');
    expect(config.resolve?.alias).not.toHaveProperty('@/utils/tossPayments');
    expect(config.define?.__LOCAL_STOREFRONT__).toBe('false');
    expect(config.define?.['import.meta.env.VITE_AUDIO_DOWNLOADS_PAUSED']).toBe('"true"');
    expect(config.server).toBeUndefined();
    for (const other of ['sales-storefront', 'sales-release', 'production', undefined])
      expect(() => createViteConfig(env, other)).toThrow();
    for (const other of [
      {},
      { ...env, VITE_APP_MODE: 'b2-test' },
      { ...env, VITE_AUDIO_DOWNLOADS_PAUSED: 'false' },
      { ...env, APP_PUBLIC_BASE_URL: 'https://wrong.invalid' },
    ])
      expect(() => createViteConfig(other, 'sales-pc-test')).toThrow();
  });

  it('builds a dedicated hold shell without the app public directory or a development proxy', () => {
    const config = createViteConfig({ ATS_SALES_RELEASE_ID: 'ats-1234' }, 'sales-release');
    expect(config.root).toMatch(/[\\/]sales-release$/);
    expect(config.build?.outDir).toMatch(/[\\/]dist-sales-release$/);
    expect(config.define?.__SALES_RELEASE_ID__).toBe('"ats-1234"');
    expect(config.publicDir).toBe(false);
    expect(config.envDir).toBe(false);
    expect(config.server?.proxy).toBeUndefined();
  });

  it.each([undefined, '', 'short', 'bad.code', 'UPPERCASE', '-ats-local', 'a'.repeat(65)])(
    'rejects absent or malformed sales release IDs (%s)',
    (id) => {
      expect(() => createViteConfig({ ATS_SALES_RELEASE_ID: id }, 'sales-release')).toThrow();
    },
  );

  it('does not cross over to candidate, B2 or ordinary builds', () => {
    const env = { ATS_SALES_RELEASE_ID: 'ats-1234' };
    for (const other of [
      { VITE_APP_MODE: 'sales-candidate' },
      { VITE_APP_MODE: 'b2-test' },
      { VITE_AUDIO_DOWNLOADS_PAUSED: 'false' },
      { APP_PUBLIC_BASE_URL: 'https://demo.invalid' },
    ]) {
      expect(() => createViteConfig({ ...env, ...other }, 'sales-release')).toThrow();
    }
    expect(() => createViteConfig({ ...env, VITE_APP_MODE: 'sales-release' })).toThrow();
    expect(createViteConfig(env, 'production').build?.outDir).toBeUndefined();
  });

  it('isolates local sales dev and preview from the ordinary site and its API', () => {
    const candidate = createViteConfig({ VITE_APP_MODE: 'sales-candidate' });
    for (const server of [candidate.server, candidate.preview]) {
      expect(server).toMatchObject({ host: '127.0.0.1', strictPort: true });
      expect([4173, 5173]).not.toContain(server?.port);
      for (const prefix of ['/api', '/uploads']) {
        expect(server?.proxy?.[prefix]).toMatchObject({ target: 'http://127.0.0.1:18082' });
      }
    }
    expect(candidate.build?.outDir).toBe('dist-sales-candidate');
    const cli = createViteConfig({}, 'sales-candidate');
    expect(cli.define?.['import.meta.env.VITE_APP_MODE']).toBe('"sales-candidate"');
    expect(cli.server?.port).toBe(15173);
    expect(cli.preview?.port).toBe(14173);
    expect(() => createViteConfig({ VITE_APP_MODE: 'b2-test' }, 'sales-candidate')).toThrow();
    expect(() => createViteConfig({ VITE_AUDIO_DOWNLOADS_PAUSED: 'tru' })).toThrow();
    expect(() =>
      createViteConfig({
        VITE_APP_MODE: 'sales-candidate',
        APP_PUBLIC_BASE_URL: 'https://demo.invalid',
      }),
    ).toThrow();
  });

  it('allows only local hosts when no public base URL is supplied', () => {
    const config = createViteConfig({});

    expect(config.server?.allowedHosts).toEqual(['localhost', '127.0.0.1']);
    expect(config.server?.allowedHosts).not.toBe(true);
  });

  it('adds only the exact host derived from APP_PUBLIC_BASE_URL', () => {
    expect(buildAllowedHosts('https://Demo.TryCloudflare.com')).toEqual([
      'localhost',
      '127.0.0.1',
      'demo.trycloudflare.com',
    ]);
  });

  it('proxies both /api and /uploads through the same loopback boundary', () => {
    const config = createViteConfig({
      APP_PUBLIC_BASE_URL: 'https://demo.trycloudflare.com',
    });
    const apiProxy = config.server?.proxy?.['/api'];
    const uploadsProxy = config.server?.proxy?.['/uploads'];

    expect(apiProxy).toMatchObject({
      target: 'http://127.0.0.1:8080',
      changeOrigin: true,
      xfwd: false,
    });
    expect(uploadsProxy).toMatchObject({
      target: 'http://127.0.0.1:8080',
      changeOrigin: true,
      xfwd: false,
    });
  });

  it.each([
    'http://demo.trycloudflare.com',
    'https://demo.trycloudflare.com/',
    'https://demo.trycloudflare.com/path',
    'https://user@demo.trycloudflare.com',
  ])('rejects an invalid public base URL: %s', (publicBaseUrl) => {
    expect(() => buildAllowedHosts(publicBaseUrl)).toThrow(
      'APP_PUBLIC_BASE_URL must be an absolute HTTPS root origin.',
    );
  });

  it('removes spoofable forwarding headers and writes one Cloudflare client IP', () => {
    const removeHeader = vi.fn();
    const setHeader = vi.fn();

    rewriteProxyIdentityHeaders(
      { removeHeader, setHeader },
      {
        headers: {
          forwarded: 'for=203.0.113.9',
          'x-forwarded-for': '203.0.113.10',
          'x-atstudio-client-ip': '203.0.113.11',
          'cf-connecting-ip': '198.51.100.24',
        },
        socket: { remoteAddress: '127.0.0.1' },
      },
      true,
    );

    expect(removeHeader).toHaveBeenCalledWith('forwarded');
    expect(removeHeader).toHaveBeenCalledWith('x-forwarded-for');
    expect(removeHeader).toHaveBeenCalledWith('x-atstudio-client-ip');
    expect(removeHeader).toHaveBeenCalledWith('cf-connecting-ip');
    expect(setHeader).toHaveBeenCalledTimes(1);
    expect(setHeader).toHaveBeenCalledWith(INTERNAL_CLIENT_IP_HEADER, '198.51.100.24');
  });

  it('ignores Cloudflare headers in local mode and uses the socket peer', () => {
    const setHeader = vi.fn();

    rewriteProxyIdentityHeaders(
      { removeHeader: vi.fn(), setHeader },
      {
        headers: { 'cf-connecting-ip': '198.51.100.24' },
        socket: { remoteAddress: '127.0.0.1' },
      },
      false,
    );

    expect(setHeader).toHaveBeenCalledWith(INTERNAL_CLIENT_IP_HEADER, '127.0.0.1');
  });

  it('does not forward an invalid or list-valued client identity', () => {
    const setHeader = vi.fn();

    rewriteProxyIdentityHeaders(
      { removeHeader: vi.fn(), setHeader },
      {
        headers: { 'cf-connecting-ip': '198.51.100.24, 198.51.100.25' },
        socket: { remoteAddress: '127.0.0.1' },
      },
      true,
    );

    expect(setHeader).not.toHaveBeenCalled();
  });
});

it('builds a separate sales integration entry with the proxy route list', () => {
  const mode = 'sales-integrated';
  const env = { ATS_SALES_RELEASE_ID: 'ats-local-13r-20261220' };
  expect(() => createViteConfig({ ATS_SALES_RELEASE_ID: 'ats-local-13-20261220' }, mode)).toThrow();
  const config = createViteConfig(env, mode);
  expect(config.root).toMatch(/[\\/]sales-integrated$/);
  expect(config.build?.outDir).toMatch(/[\\/]dist-sales-integrated$/);
  expect(config.publicDir).toBe(false);
  expect(config.envDir).toBe(false);
  expect(config.define?.['import.meta.env.VITE_APP_MODE']).toBe('"sales-integrated"');
  const routes = JSON.parse(config.define?.__SALES_ROUTES__);
  expect(routes).toContain('GET /api/admin/stats');
  expect(routes).toContain('PUT /api/users/me');
  expect(routes).not.toContain('POST /api/users');
  expect(routes.join(' ')).not.toContain('/download ');
  expect(() => createViteConfig({}, mode)).toThrow();
  expect(() => createViteConfig({ ...env, VITE_APP_MODE: 'b2-test' }, mode)).toThrow();
  expect(() => createViteConfig({ ...env, VITE_AUDIO_DOWNLOADS_PAUSED: 'false' }, mode)).toThrow();
});

it('pins the local buyer journey to an isolated build and release', () => {
  const mode = 'sales-journey';
  const env = { ATS_SALES_RELEASE_ID: 'ats-local-14r-20261220' };
  expect(() => createViteConfig({ ATS_SALES_RELEASE_ID: 'ats-local-14-20261220' }, mode)).toThrow();
  const config = createViteConfig(env, mode);
  expect(config.root).toMatch(/[\\/]sales-journey$/);
  expect(config.build?.outDir).toMatch(/[\\/]dist-sales-journey$/);
  expect(config.publicDir).toBe(false);
  expect(config.envDir).toBe(false);
  expect(() =>
    createViteConfig({ ATS_SALES_RELEASE_ID: 'ats-local-13r-20261220' }, mode),
  ).toThrow();
  expect(() => createViteConfig({ ...env, VITE_APP_MODE: 'b2-test' }, mode)).toThrow();
  expect(() =>
    createViteConfig({ ...env, APP_PUBLIC_BASE_URL: 'https://example.invalid' }, mode),
  ).toThrow();
  expect(() => createViteConfig({ ...env, VITE_APP_MODE: mode }, 'development')).toThrow();
});

it.each(['ats-local-15r-20261220', 'ats-local-16-20261220'])(
  'isolates storefront release %s',
  (id) => {
    const mode = 'sales-storefront',
      env = { ATS_SALES_RELEASE_ID: id };
    expect(createViteConfig(env, mode).build?.outDir).toMatch(/dist-sales-storefront$/);
    for (const opt of [
      { ATS_SALES_RELEASE_ID: 'ats-local-13r-20261220' },
      { APP_PUBLIC_BASE_URL: 'https://example.invalid' },
      { VITE_AUDIO_DOWNLOADS_PAUSED: 'true' },
      { VITE_APP_MODE: 'sales-integrated' },
    ])
      expect(() => createViteConfig({ ...env, ...opt }, mode)).toThrow();
  },
);
