import { fireEvent, render, screen } from '@testing-library/react';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import { afterEach, beforeEach, expect, it, vi } from 'vitest';
import axios, { AxiosError, type InternalAxiosRequestConfig } from 'axios';
import client from '@/api/client';
import { useAuthStore } from '@/store/authStore';
import { pricingRoutes } from '@/test/heldOperations';
import TrackEditPage from './TrackEditPage';

vi.mock('@/router', () => ({ router: { navigate: vi.fn() } }));

const initialAdapter = client.defaults.adapter;
const release = vi.hoisted(() => {
  const id = 'ats-local-18-20261220';
  vi.stubEnv('MODE', 'sales-storefront');
  vi.stubEnv('VITE_APP_MODE', 'sales-integrated');
  vi.stubGlobal('__LOCAL_STOREFRONT__', true);
  vi.stubGlobal('__SALES_RELEASE_ID__', id);
  return id;
});
const marker = 'STOREFRONT ' + release;
const cancelled = {
  id: 21,
  title: 'Prior',
  bpm: 93,
  tonality: 'G',
  tags: [],
  isActive: false,
  audioFile: 'tracks/audio/prior.wav',
  audioProcessing: { trackId: 21, state: 'CANCELLED', generation: 7, streamReady: true },
};
const restored = {
  ...cancelled,
  isActive: true,
  audioProcessing: { ...cancelled.audioProcessing, state: 'READY', generation: 3 },
};

beforeEach(() => {
  vi.stubEnv('MODE', 'sales-storefront');
  vi.stubEnv('VITE_APP_MODE', 'sales-integrated');
  vi.stubGlobal('__LOCAL_STOREFRONT__', true);
  vi.stubGlobal('__SALES_RELEASE_ID__', release);
  vi.stubGlobal('__SALES_ROUTES__', pricingRoutes());
  useAuthStore.getState().stageTokens('test-access', 'test-refresh');
});

afterEach(() => {
  client.defaults.adapter = initialAdapter;
  useAuthStore.getState().clearSession();
  vi.restoreAllMocks();
  vi.unstubAllEnvs();
  vi.unstubAllGlobals();
});

function editor(result: unknown, input = cancelled, status = 200) {
  const writes: InternalAxiosRequestConfig[] = [];
  client.defaults.adapter = async (config) => {
    const updating = config.method === 'put';
    if (updating) writes.push(config);
    const response = {
      config,
      status: updating ? status : 200,
      statusText: '',
      headers: { 'x-atstudio-sales-mode': marker },
      data: config.url === '/tags' ? { dataList: [] } : { data: updating ? result : input },
    };
    if (response.status !== 200)
      throw new AxiosError('rejected', 'ERR_BAD_REQUEST', config, undefined, response);
    return response;
  };
  render(
    <MemoryRouter initialEntries={['/admin/tracks/21/edit']}>
      <Routes>
        <Route path="/admin/tracks/:trackId/edit" element={<TrackEditPage />} />
        <Route path="/admin/track-manage" element={<div>Management</div>} />
      </Routes>
    </MemoryRouter>,
  );
  return writes;
}

async function restore() {
  fireEvent.click(await screen.findByRole('button', { name: '음원 활성 상태' }));
  fireEvent.click(screen.getByRole('button', { name: '저장' }));
}

it('sends a single multipart status change and accepts a verified earlier version', async () => {
  const writes = editor(restored);
  await restore();
  await screen.findByText('Management');
  expect(writes).toHaveLength(1);
  expect(writes[0].url).toBe('/tracks/21');
  expect(writes[0].headers.get('X-ATStudio-App-Mode')).toBe(marker);
  expect(Array.from(writes[0].data.entries())).toEqual([['isActive', 'true']]);
});

it.each([
  { ...cancelled, id: 22 },
  { ...cancelled, audioProcessing: { ...cancelled.audioProcessing, trackId: 22 } },
])('rejects a different recording in the initial reply %#', async (input) => {
  const writes = editor(restored, input);
  await screen.findByRole('alert');
  expect(screen.queryByDisplayValue('Prior')).not.toBeInTheDocument();
  expect(writes).toHaveLength(0);
});

it.each([
  { ...cancelled, audioFile: '' },
  { ...cancelled, audioFile: ' ' },
  { ...cancelled, audioProcessing: { ...cancelled.audioProcessing, generation: 1 } },
  { ...cancelled, audioProcessing: { ...cancelled.audioProcessing, streamReady: false } },
])('holds a restoration without a usable prior version or file %#', async (input) => {
  const writes = editor(restored, input);
  const toggle = await screen.findByRole('button', { name: '음원 활성 상태' });
  expect(toggle).toBeDisabled();
  expect(screen.queryByText(/교체 전 음원을 검증/)).not.toBeInTheDocument();
  expect(writes).toHaveLength(0);
});

it.each([
  null,
  { ...restored, id: 22 },
  { ...restored, audioFile: '' },
  { ...restored, audioFile: 'tracks/audio/alternate.wav' },
  { ...restored, isActive: false },
  { ...restored, audioProcessing: { ...restored.audioProcessing, trackId: 22 } },
  { ...restored, audioProcessing: { ...restored.audioProcessing, generation: 7 } },
  { ...restored, audioProcessing: { ...restored.audioProcessing, generation: 6 } },
  { ...restored, audioProcessing: { ...restored.audioProcessing, streamReady: false } },
  cancelled,
])('holds an unconfirmed restoration and does not resubmit %#', async (result) => {
  const writes = editor(result);
  await restore();
  await screen.findByRole('link', { name: '음원 관리에서 저장 여부 확인' });
  expect(screen.queryByRole('button', { name: '저장' })).not.toBeInTheDocument();
  expect(writes).toHaveLength(1);
});

it('does not replay an integrated restoration after an expired login', async () => {
  const refresh = vi.spyOn(axios, 'post').mockRejectedValue(new Error('unexpected refresh'));
  const writes = editor(null, cancelled, 401);
  await restore();
  await screen.findByRole('alert');
  expect(writes).toHaveLength(1);
  expect(writes[0].skipAuthReplay).toBe(true);
  expect(refresh).not.toHaveBeenCalled();
});
