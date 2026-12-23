import { onTestFinished } from 'vitest';
import { act, fireEvent, render, screen, waitFor } from '@testing-library/react';
import { createMemoryRouter, RouterProvider, useNavigate } from 'react-router-dom';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import LicenseDetailPage from '@/pages/subscriber/LicenseDetailPage';
import type { LicenseDetail } from '@/api/licenses';
import { safeStorage } from '@/utils/safeStorage';
import { useAuthStore } from '@/store/authStore';
import type { User } from '@/types';

const fetchLicenseDetail = vi.hoisted(() => vi.fn());

vi.mock('@/api/licenses', () => ({ fetchLicenseDetail }));

const period = {
  orderId: 'period-1',
  startsOn: '2026-06-01',
  endsOn: '2026-06-30',
  planName: 'STANDARD',
  userType: 'INDIVIDUAL',
  title: '당시 제목',
  rightsScope: '개인 채널',
  termsVersion: '1',
  rightsVersion: '2',
  audioGeneration: 1,
  audioSha256: '1'.repeat(64),
  isrc: 'KRABC2600001',
  recordedAt: '2026-06-14T10:30:00',
};
const historicalDetail = {
  id: 1,
  track: { id: 20, title: '새 곡명' },
  licenseCode: 'CODE',
  issuedAt: '2026-06-01',
  user: { id: 1, nickname: 'member' },
  periods: [period],
};

function deferred<T>() {
  let resolve!: (value: T) => void;
  const promise = new Promise<T>((nextResolve) => {
    resolve = nextResolve;
  });
  return { promise, resolve };
}

function RouteHarness() {
  const navigate = useNavigate();
  return (
    <>
      <button type="button" onClick={() => navigate('/licenses/2')}>
        next license
      </button>
      <LicenseDetailPage />
    </>
  );
}

function renderPage(initialEntry: string) {
  const router = createMemoryRouter(
    [
      { path: '/licenses/:licenseId', element: <RouteHarness /> },
      { path: '/licenses', element: <div>License list</div> },
    ],
    { initialEntries: [initialEntry] },
  );
  render(<RouterProvider router={router} />);
}

describe('LicenseDetailPage load ownership', () => {
  beforeEach(() => {
    fetchLicenseDetail.mockReset();
    localStorage.setItem('accessToken', 'owner-token');
    useAuthStore.setState({
      user: { id: 1 } as User,
      accessToken: 'owner-token',
      role: 'USER',
    });
  });

  it.each(['1e3', '0x10', '+7', ' 7', '7 ', '7.5', '0', '-1', '9007199254740992', 'abc'])(
    'rejects noncanonical license id %s without a request',
    (id) => {
      renderPage(`/licenses/${id}`);

      expect(screen.getByText('라이선스 주소가 올바르지 않습니다.')).toBeInTheDocument();
      expect(screen.getByRole('link', { name: '라이선스 목록으로' })).toHaveAttribute(
        'href',
        '/licenses',
      );
      expect(fetchLicenseDetail).not.toHaveBeenCalled();
    },
  );

  it.each([1, 2])('shows historical details only for the owner (id %i)', async (id) => {
    fetchLicenseDetail.mockResolvedValue({
      ...historicalDetail,
      user: { id, nickname: 'member' },
    });
    renderPage('/licenses/1');
    if (id === 1) {
      fireEvent.click(await screen.findByText(/2026-06-01 ~/));
      expect(screen.getByText(/당시 제목/)).toBeVisible();
      expect(screen.getByText(/개인 채널/)).toBeVisible();
      expect(screen.getByText(/2026-06-14/)).toHaveTextContent('기록 시각');
    } else {
      expect(await screen.findByText('라이선스 정보를 불러오지 못했습니다.')).toBeVisible();
      expect(screen.queryByText(/당시 제목/)).not.toBeInTheDocument();
    }
  });

  it.each(
    [
      [period, period],
      [{ ...period, endsOn: '2026-05-20' }],
      [{ ...period, recordedAt: '2026-07-12T12:00:00' }],
      [{ ...period, audioSha256: 'partial' }],
      [{ ...period, isrc: null }],
      [{ ...period, rightsScope: ' ' }],
    ].map((periods) => ({ periods })),
  )('hides invalid proof %#', async ({ periods }) => {
    fetchLicenseDetail.mockResolvedValue({ ...historicalDetail, periods });
    renderPage('/licenses/1');
    expect(await screen.findByText('새 곡명')).toBeVisible();
    expect(screen.queryByText(/당시 제목/)).not.toBeInTheDocument();
    expect(screen.getByRole('alert')).toHaveTextContent('기간별 증빙을 확인할 수 없습니다');
  });

  it('distinguishes original proof, correction, revocation and delayed replacement in sales', async ({
    onTestFinished,
  }) => {
    vi.stubEnv('VITE_APP_MODE', 'sales-candidate');
    onTestFinished(() => {
      vi.unstubAllEnvs();
    });
    safeStorage.setItem('accessToken', 'owner-token');
    fetchLicenseDetail.mockResolvedValue({
      ...historicalDetail,
      periods: [
        { ...period, validUntil: '2026-06-20', revoked: true },
        {
          ...period,
          orderId: 'period-2',
          validUntil: period.endsOn,
          revoked: false,
          supersededAtKst: '2026-07-02T10:00:00',
        },
      ],
    });
    renderPage('/licenses/1');
    expect(await screen.findByText(/이용권 철회됨/)).toHaveTextContent('정정 종료일 2026-06-20');
    expect(screen.getByText(/다른 이용권으로 교체됨/)).toHaveTextContent('2026-07-02 10:00:00');
    expect(screen.getAllByText(/최초 기록된 이용 기간 · 2026-06-01 ~ 2026-06-30/)).toHaveLength(2);
    expect(screen.getByText(/재시도 중 이용할 수 없었던 기간/)).toBeVisible();
  });

  it.each([{ periods: [] }, { periods: null }, { periods: undefined }])(
    'does not treat a license code alone as sales proof %#',
    async ({ periods }) => {
      vi.stubEnv('VITE_APP_MODE', 'sales-candidate');
      onTestFinished(() => {
        vi.unstubAllEnvs();
      });
      safeStorage.setItem('accessToken', 'owner-token');
      fetchLicenseDetail.mockResolvedValue({ ...historicalDetail, periods });
      renderPage('/licenses/1');
      expect(await screen.findByText('CODE')).toBeVisible();
      expect(screen.getByText(/이 코드에 연결된 이용 기간 증빙이 없습니다/)).toBeVisible();
      expect(screen.queryByText(/기록은 과거 이용 조건을 확인하는 증빙입니다/)).toBeNull();
      expect(screen.queryByText(/당시 제목/)).toBeNull();
    },
  );

  it.each([
    {},
    { validUntil: '2026-07-01', revoked: false },
    { validUntil: period.endsOn, revoked: false, supersededAtKst: 'bad' },
  ])('rejects incomplete or malformed sales correction %#', async (fields) => {
    vi.stubEnv('VITE_APP_MODE', 'sales-candidate');
    onTestFinished(() => {
      vi.unstubAllEnvs();
    });
    safeStorage.setItem('accessToken', 'owner-token');
    fetchLicenseDetail.mockResolvedValue({
      ...historicalDetail,
      periods: [{ ...period, ...fields }],
    });
    renderPage('/licenses/1');
    expect(await screen.findByRole('alert')).toHaveTextContent('기간별 증빙을 확인할 수 없습니다');
    expect(screen.queryByText(/당시 제목/)).not.toBeInTheDocument();
  });

  it('does not expose historical periods during B2', async ({ onTestFinished }) => {
    onTestFinished(() => {
      vi.unstubAllEnvs();
    });
    vi.stubEnv('VITE_APP_MODE', 'b2-test');
    fetchLicenseDetail.mockResolvedValue(historicalDetail);
    renderPage('/licenses/1');
    expect(await screen.findByText('새 곡명')).toBeVisible();
    expect(screen.queryByText(/당시 제목/)).not.toBeInTheDocument();
  });

  it('does not reconstruct legacy periods from the current title', async () => {
    fetchLicenseDetail.mockResolvedValue({ ...historicalDetail, periods: null });
    renderPage('/licenses/1');
    expect(await screen.findByText('새 곡명')).toBeVisible();
    expect(screen.queryByText('이용 기간별 증빙')).not.toBeInTheDocument();
    expect(screen.queryByRole('alert')).not.toBeInTheDocument();
  });

  it('keeps separate periods across a gap and preserves both recorded titles', async () => {
    fetchLicenseDetail.mockResolvedValue({
      ...historicalDetail,
      periods: [
        {
          ...period,
          orderId: 'period-2',
          startsOn: '2026-08-01',
          endsOn: '2026-08-31',
          recordedAt: '2026-08-02T10:30:00.123456',
          title: '두 번째 제목',
        },
        period,
      ],
    });
    renderPage('/licenses/1');
    fireEvent.click(await screen.findByText(/2026-08-01 ~ 2026-08-31/));
    fireEvent.click(screen.getByText(/2026-06-01 ~ 2026-06-30/));
    expect(screen.getByText(/당시 제목/)).toBeVisible();
    expect(screen.getByText(/두 번째 제목/)).toBeVisible();
    expect(screen.queryByText(/2026-07/)).not.toBeInTheDocument();
  });

  it('retires historical details when another tab takes over the session', async () => {
    fetchLicenseDetail.mockResolvedValue(historicalDetail);
    renderPage('/licenses/1');
    await screen.findByText(/당시 제목/);
    localStorage.setItem('accessToken', 'other-member');
    act(() => {
      window.dispatchEvent(new StorageEvent('storage', { key: 'accessToken' }));
    });
    expect(screen.queryByText(/당시 제목/)).not.toBeInTheDocument();
    expect(screen.queryByText('CODE')).not.toBeInTheDocument();
  });

  it('keeps the newest license route result after a stale success', async () => {
    const oldDetail = deferred<LicenseDetail>();
    const currentDetail = deferred<LicenseDetail>();
    fetchLicenseDetail
      .mockReturnValueOnce(oldDetail.promise)
      .mockReturnValueOnce(currentDetail.promise);

    renderPage('/licenses/1');
    await waitFor(() => expect(fetchLicenseDetail).toHaveBeenCalledTimes(1));
    const oldSignal = fetchLicenseDetail.mock.calls[0][1] as AbortSignal;
    fireEvent.click(screen.getByRole('button', { name: 'next license' }));
    await waitFor(() => expect(fetchLicenseDetail).toHaveBeenCalledTimes(2));
    expect(oldSignal.aborted).toBe(true);

    await act(async () =>
      currentDetail.resolve({
        id: 2,
        track: { id: 20, title: '현재 라이선스 곡' },
        licenseCode: 'CURRENT',
        issuedAt: '2026-08-13T00:00:00Z',
        user: { id: 1, nickname: 'member' },
      }),
    );
    expect(await screen.findByText('현재 라이선스 곡')).toBeInTheDocument();

    await act(async () =>
      oldDetail.resolve({
        id: 1,
        track: { id: 10, title: '이전 라이선스 곡' },
        licenseCode: 'OLD',
        issuedAt: '2026-08-12T00:00:00Z',
        user: { id: 1, nickname: 'member' },
      }),
    );
    expect(screen.queryByText('이전 라이선스 곡')).not.toBeInTheDocument();
    expect(screen.getByText('현재 라이선스 곡')).toBeInTheDocument();
  });
});
