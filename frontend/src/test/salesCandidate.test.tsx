import { afterEach, expect, it, vi } from 'vitest';
import { isValidElement, type ReactElement } from 'react';
import { audioDownloadsPaused } from '@/config/appMode';
import { downloadTrack } from '@/api/downloads';
import client from '@/api/client';
import { safeStorage } from '@/utils/safeStorage';

afterEach(() => {
  vi.unstubAllEnvs();
});

it.each(['b2-test', 'sales-candidate', 'sales-integrated'])(
  'holds original downloads even with an explicit false flag in %s',
  async (mode) => {
    vi.stubEnv('VITE_APP_MODE', mode);
    vi.stubEnv('VITE_AUDIO_DOWNLOADS_PAUSED', 'false');
    expect(audioDownloadsPaused()).toBe(true);
    await expect(downloadTrack(1, 'track.wav')).rejects.toThrow('일시 중단');
  },
);

it('can pause ordinary builds independently', () => {
  vi.stubEnv('VITE_APP_MODE', 'full');
  vi.stubEnv('VITE_AUDIO_DOWNLOADS_PAUSED', 'true');
  expect(audioDownloadsPaused()).toBe(true);
  vi.stubEnv('VITE_AUDIO_DOWNLOADS_PAUSED', 'false');
  expect(audioDownloadsPaused()).toBe(false);
});

it('holds checkout callbacks and enrollment before the page mounts', async () => {
  vi.stubEnv('VITE_APP_MODE', 'sales-candidate');
  vi.resetModules();
  const { routes } = await import('@/router');
  const admin = routes.find((route) => route.path === '/admin')?.children;
  for (const path of [
    'tracks/upload',
    'tracks/:trackId/edit',
    'albums/new',
    'albums/:albumId/edit',
    'notices/new',
    'notices/:noticeId/edit',
    'payments',
  ]) {
    expect((admin?.find((route) => route.path === path)?.element as ReactElement).type).toBe(
      'section',
    );
  }
  for (const path of ['track-manage', 'albums', 'users', 'settings', 'whitelist-channels']) {
    const page = admin?.find((route) => route.path === path)?.element;
    expect(isValidElement(page) && page.type !== 'section').toBe(true);
  }
  for (const path of [
    '/marketing/unsubscribe',
    '/playlists/:playlistId/edit',
    '/questions/new',
    '/social-login/:provider',
    '/subscriptions/checkout',
    '/subscriptions/checkout/success',
    '/subscriptions/checkout/fail',
    '/subscriptions/manage',
  ]) {
    const element = routes[0]?.children?.find((route) => route.path === path)
      ?.element as ReactElement<{ children: ReactElement }>;
    const notice = element.type === 'section' ? element : element.props.children;
    expect(isValidElement(notice)).toBe(true);
    expect(notice.type).toBe('section');
  }
});

it('does not reuse or clear ordinary account or playback storage in preview', () => {
  localStorage.setItem('accessToken', 'other');
  localStorage.setItem('playerState', 'prior');
  vi.stubEnv('VITE_APP_MODE', 'sales-candidate');
  expect(safeStorage.getItem('accessToken')).toBeNull();
  expect(safeStorage.getItem('playerState')).toBeNull();
  expect(safeStorage.setItem('accessToken', 'preview')).toBe(true);
  expect(safeStorage.getItem('accessToken')).toBe('preview');
  expect(localStorage.getItem('accessToken')).toBe('other');
  safeStorage.removeItem('accessToken');
  expect(localStorage.getItem('accessToken')).toBe('other');
});

it.each([
  '/payments/orders/synthetic/outcome',
  '/admin/payments/orders',
  '/auth/verify-email',
  '/tracks/42/download',
])('stops held GET %s before sending to the adapter', async (url) => {
  vi.stubEnv('VITE_APP_MODE', 'sales-candidate');
  const adapter = vi.fn().mockResolvedValue({ data: {}, config: {}, status: 200 });
  await expect(client.get(url, { adapter })).rejects.toThrow('조회만');
  expect(adapter).not.toHaveBeenCalled();
});

it('rejects mutations before dispatch and allows catalog reads', async () => {
  vi.stubEnv('VITE_APP_MODE', 'sales-candidate');
  const adapter = vi.fn().mockResolvedValue({ data: {}, config: {}, status: 200 });
  await expect(client.post('/users', {}, { adapter })).rejects.toThrow('조회만');
  for (const action of ['prepare', 'consent', 'confirm']) {
    await expect(
      client.post('/payments/billing-agreements/' + action, {}, { adapter }),
    ).rejects.toThrow('조회만');
  }
  await expect(client.put('/user-subscriptions/me', {}, { adapter })).rejects.toThrow('조회만');
  await expect(client.delete('/users/me', { adapter })).rejects.toThrow('조회만');
  expect(adapter).not.toHaveBeenCalled();
  await client.post('/tracks/batch', {}, { adapter });
  expect(adapter).toHaveBeenCalledTimes(1);
});
