import { act, cleanup, fireEvent, render, screen, waitFor, within } from '@testing-library/react';
import { createMemoryRouter, RouterProvider } from 'react-router-dom';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import TrackManagePage from './TrackManagePage';

const mocks = vi.hoisted(() => ({
  fetchAdminTracks: vi.fn(),
  deleteTrack: vi.fn(),
  fetchAudioProcessing: vi.fn(),
  retryAudioProcessing: vi.fn(),
}));

vi.mock('@/api/tracks', () => ({
  fetchAdminTracks: (...args: unknown[]) => mocks.fetchAdminTracks(...args),
  deleteTrack: (...args: unknown[]) => mocks.deleteTrack(...args),
  fetchAudioProcessing: (...args: unknown[]) => mocks.fetchAudioProcessing(...args),
  retryAudioProcessing: (...args: unknown[]) => mocks.retryAudioProcessing(...args),
}));

vi.mock('@/api/client', () => ({
  toUploadUrl: (path: string | null | undefined) => (path ? `/uploads/${path}` : null),
}));

const pageInfo = {
  page: 1,
  size: 20,
  total: 1,
  start: 1,
  end: 1,
  prev: false,
  next: false,
};

const track = {
  id: 15,
  title: 'Admin Track',
  artistName: 'Artist',
  duration: 180,
  bpm: 128,
  tonality: 'C#',
  thumbnail: null,
  playCount: 22,
  likeCount: 3,
  downloadCount: 4,
  isActive: true,
  tags: [],
  createdAt: '2026-08-01T00:00:00Z',
};

function deferred<T>() {
  let resolve!: (value: T) => void;
  let reject!: (reason?: unknown) => void;
  const promise = new Promise<T>((nextResolve, nextReject) => {
    resolve = nextResolve;
    reject = nextReject;
  });
  return { promise, resolve, reject };
}

function renderPage(initialEntry = '/admin/tracks') {
  const router = createMemoryRouter([{ path: '/admin/tracks', element: <TrackManagePage /> }], {
    initialEntries: [initialEntry],
  });
  render(<RouterProvider router={router} />);
  return router;
}

describe('TrackManagePage', () => {
  beforeEach(() => {
    mocks.fetchAudioProcessing.mockReset();
    mocks.retryAudioProcessing.mockReset();
    mocks.fetchAdminTracks.mockReset().mockResolvedValue({ dataList: [track], pageInfo });
    mocks.deleteTrack.mockReset().mockResolvedValue(undefined);
  });

  afterEach(() => {
    cleanup();
    vi.useRealTimers();
    vi.unstubAllEnvs();
  });

  it('exposes metadata editing but holds upload, removal and retry in sales integration', async () => {
    vi.stubEnv('VITE_APP_MODE', 'sales-integrated');
    mocks.fetchAdminTracks.mockResolvedValue({
      dataList: [
        {
          ...track,
          audioProcessing: {
            trackId: 15,
            state: 'FAILED',
            retryAllowed: true,
            generation: 1,
            streamReady: false,
          },
        },
      ],
      pageInfo,
    });
    renderPage();
    expect(await screen.findByRole('button', { name: '수정' })).toBeEnabled();
    expect(screen.queryByRole('button', { name: '삭제' })).toBeNull();
    expect(screen.queryByRole('button', { name: '음원 변환 재시도' })).toBeNull();
    expect(screen.queryByRole('button', { name: /새 음원/ })).toBeNull();
  });

  it('polls only visible pending rows and ignores a retry response after filter navigation', async () => {
    vi.useFakeTimers();
    const pending = {
      trackId: 15,
      state: 'PROCESSING',
      generation: 2,
      streamReady: true,
      retryAllowed: false,
      attemptCount: 1,
      errorCode: null,
      updatedAt: null,
    };
    const failed = { ...pending, state: 'FAILED', retryAllowed: true };
    mocks.fetchAdminTracks
      .mockResolvedValueOnce({
        dataList: [
          { ...track, audioProcessing: pending },
          { ...track, id: 16, title: 'Historical Track' },
        ],
        pageInfo: { ...pageInfo, total: 2 },
      })
      .mockResolvedValueOnce({
        dataList: [{ ...track, id: 17, title: 'New Filter Track', isActive: false }],
        pageInfo,
      });
    mocks.fetchAudioProcessing.mockResolvedValue(failed);
    const retry = deferred<typeof pending>();
    mocks.retryAudioProcessing.mockReturnValue(retry.promise);
    const router = renderPage();
    await act(async () => undefined);
    expect(screen.getByText('기존 재생 파일 유지')).toBeInTheDocument();
    await act(() => vi.advanceTimersByTimeAsync(3000));
    expect(mocks.fetchAudioProcessing).toHaveBeenCalledTimes(1);
    expect(mocks.fetchAudioProcessing).toHaveBeenCalledWith(15, expect.any(AbortSignal));
    fireEvent.click(screen.getByRole('button', { name: '음원 변환 재시도' }));
    const signal = mocks.retryAudioProcessing.mock.calls[0][2] as AbortSignal;
    await act(async () => {
      await router.navigate('/admin/tracks?filter=inactive');
    });
    expect(signal.aborted).toBe(true);
    await act(async () => retry.resolve(pending));
    expect(screen.getByText('New Filter Track')).toBeInTheDocument();
    expect(screen.queryByText('변환 중')).not.toBeInTheDocument();
    await act(() => vi.advanceTimersByTimeAsync(30000));
    expect(mocks.fetchAudioProcessing).toHaveBeenCalledTimes(1);
  });

  it('normalizes malformed URL state before issuing one bounded request', async () => {
    const router = renderPage(
      '/admin/tracks?page=999999999999&filter=broken&keyword=%20%20Admin%20%20',
    );

    await waitFor(() =>
      expect(mocks.fetchAdminTracks).toHaveBeenCalledWith(
        {
          page: 1,
          size: 20,
          keyword: 'Admin',
        },
        expect.any(AbortSignal),
      ),
    );
    expect(mocks.fetchAdminTracks).toHaveBeenCalledTimes(1);
    expect(router.state.location.search).toBe('?page=1&keyword=Admin');
    expect(screen.getByRole('searchbox', { name: '곡 제목 검색' })).toHaveValue('Admin');
  });

  it('canonicalizes a beyond-last page and reloads the authoritative final page', async () => {
    mocks.fetchAdminTracks
      .mockResolvedValueOnce({ dataList: [], pageInfo: { ...pageInfo, page: 4, total: 21 } })
      .mockResolvedValueOnce({ dataList: [track], pageInfo: { ...pageInfo, page: 2, total: 21 } });
    const router = renderPage('/admin/tracks?page=4');

    await waitFor(() =>
      expect(mocks.fetchAdminTracks).toHaveBeenLastCalledWith(
        { page: 2, size: 20 },
        expect.any(AbortSignal),
      ),
    );
    expect(router.state.location.search).toBe('?page=2');
    expect(await screen.findByText('Admin Track')).toBeInTheDocument();
  });

  it('keeps draft and applied keyword synchronized across navigation', async () => {
    const router = renderPage('/admin/tracks?keyword=first');
    const search = await screen.findByRole('searchbox', { name: '곡 제목 검색' });
    expect(search).toHaveValue('first');

    await act(async () => {
      await router.navigate('/admin/tracks?keyword=second');
    });
    await waitFor(() => expect(search).toHaveValue('second'));

    await act(async () => {
      await router.navigate(-1);
    });
    await waitFor(() => expect(search).toHaveValue('first'));
    expect(mocks.fetchAdminTracks).toHaveBeenLastCalledWith(
      {
        page: 1,
        size: 20,
        keyword: 'first',
      },
      expect.any(AbortSignal),
    );
  });

  it('keeps the newest filter result when an older request resolves last', async () => {
    const activeRequest = deferred<{ dataList: (typeof track)[]; pageInfo: typeof pageInfo }>();
    const inactiveRequest = deferred<{ dataList: (typeof track)[]; pageInfo: typeof pageInfo }>();
    mocks.fetchAdminTracks
      .mockReturnValueOnce(activeRequest.promise)
      .mockReturnValueOnce(inactiveRequest.promise);
    const router = renderPage('/admin/tracks?filter=active');

    await waitFor(() => expect(mocks.fetchAdminTracks).toHaveBeenCalledTimes(1));
    const oldSignal = mocks.fetchAdminTracks.mock.calls[0][1] as AbortSignal;
    await act(async () => {
      await router.navigate('/admin/tracks?filter=inactive');
    });
    await waitFor(() => expect(mocks.fetchAdminTracks).toHaveBeenCalledTimes(2));
    expect(oldSignal.aborted).toBe(true);

    const inactiveTrack = { ...track, id: 16, title: 'Newest Inactive Track', isActive: false };
    await act(async () =>
      inactiveRequest.resolve({ dataList: [inactiveTrack], pageInfo: { ...pageInfo, total: 1 } }),
    );
    expect(await screen.findByText('Newest Inactive Track')).toBeInTheDocument();

    await act(async () => activeRequest.resolve({ dataList: [track], pageInfo }));
    expect(screen.getByText('Newest Inactive Track')).toBeInTheDocument();
    expect(screen.queryByText('Admin Track')).not.toBeInTheDocument();
  });

  it('clears failed list data and offers an explicit load retry', async () => {
    mocks.fetchAdminTracks
      .mockRejectedValueOnce(new Error('offline'))
      .mockResolvedValueOnce({ dataList: [track], pageInfo });
    renderPage();

    expect(await screen.findByRole('alert')).toHaveTextContent('음원 목록을 불러오지 못했습니다.');
    expect(screen.queryByText('Admin Track')).not.toBeInTheDocument();
    fireEvent.click(screen.getByRole('button', { name: '목록 다시 시도' }));

    expect(await screen.findByText('Admin Track')).toBeInTheDocument();
    expect(mocks.fetchAdminTracks).toHaveBeenCalledTimes(2);
  });

  it('explains lost links, retained records and the reversible alternative before deletion', async () => {
    renderPage();
    fireEvent.click(await screen.findByRole('button', { name: '삭제' }));
    const dialog = screen.getByRole('dialog', { name: '음원 삭제' });
    expect(dialog).toHaveTextContent('좋아요·재생목록·앨범·태그 연결이 삭제');
    expect(dialog).toHaveTextContent('음원 파일과 다운로드 이력, 라이선스는 유지');
    expect(dialog).toHaveTextContent('진행 중인 변환은 취소되고 대기 파일은 정리');
    expect(dialog).toHaveTextContent('수정 화면에서 활성 상태를 해제');
    fireEvent.click(within(dialog).getByText('닫기'));
    expect(mocks.deleteTrack).not.toHaveBeenCalled();
  });

  it.each([
    { error: new Error('response lost'), close: 'escape' },
    { error: { response: { status: 503 } }, close: 'refresh' },
  ])('requires a new read after an uncertain delete on $close', async ({ error, close }) => {
    const refresh = deferred<unknown>();
    mocks.deleteTrack.mockRejectedValueOnce(error);
    mocks.fetchAdminTracks
      .mockResolvedValueOnce({ dataList: [track], pageInfo })
      .mockReturnValueOnce(refresh.promise);
    renderPage();
    fireEvent.click(await screen.findByRole('button', { name: '삭제' }));
    const dialog = within(screen.getByRole('dialog', { name: '음원 삭제' }));
    fireEvent.click(dialog.getByRole('button', { name: '삭제' }));
    expect(await dialog.findByRole('alert')).toHaveTextContent('삭제 결과를 확인하지 못했습니다');
    expect(dialog.queryByRole('button', { name: /삭제/ })).toBeNull();
    if (close === 'escape') fireEvent.keyDown(document, { key: 'Escape' });
    else fireEvent.click(dialog.getByRole('button', { name: '목록 새로고침' }));
    expect(mocks.fetchAdminTracks).toHaveBeenCalledTimes(2);
    expect(screen.queryByRole('button', { name: '삭제' })).toBeNull();
    await act(async () =>
      refresh.resolve({ dataList: [{ ...track, title: '확인한 음원' }], pageInfo }),
    );
    expect(await screen.findByText('확인한 음원')).toBeVisible();
    expect(screen.getByRole('button', { name: '삭제' })).toBeEnabled();
    expect(mocks.deleteTrack).toHaveBeenCalledExactlyOnceWith(track.id);
  });

  it('keeps a failed delete attached to its target and retries through authoritative refresh', async () => {
    mocks.deleteTrack
      .mockRejectedValueOnce({ response: { status: 409 } })
      .mockResolvedValueOnce(undefined);
    mocks.fetchAdminTracks
      .mockResolvedValueOnce({ dataList: [track], pageInfo })
      .mockResolvedValueOnce({ dataList: [], pageInfo: { ...pageInfo, total: 0, end: 0 } });
    renderPage();

    expect(await screen.findByText('Admin Track')).toBeInTheDocument();
    fireEvent.click(screen.getByRole('button', { name: '삭제' }));
    const dialog = screen.getByRole('dialog', { name: '음원 삭제' });
    fireEvent.click(within(dialog).getByRole('button', { name: '삭제' }));

    expect(await within(dialog).findByRole('alert')).toHaveTextContent(
      '같은 음원에서 다시 시도해 주세요.',
    );
    expect(within(dialog).getByText('Admin Track')).toBeInTheDocument();
    fireEvent.click(within(dialog).getByRole('button', { name: '삭제 다시 시도' }));

    await waitFor(() => expect(mocks.deleteTrack).toHaveBeenCalledTimes(2));
    await waitFor(() => expect(screen.queryByRole('dialog', { name: '음원 삭제' })).toBeNull());
    expect(mocks.fetchAdminTracks).toHaveBeenCalledTimes(2);
  });

  it('blocks close, retarget, and duplicate execution while delete is pending', async () => {
    const pendingDelete = deferred<void>();
    mocks.deleteTrack.mockReturnValueOnce(pendingDelete.promise);
    mocks.fetchAdminTracks
      .mockResolvedValueOnce({ dataList: [track], pageInfo })
      .mockResolvedValueOnce({ dataList: [], pageInfo: { ...pageInfo, total: 0, end: 0 } });
    renderPage();

    expect(await screen.findByText('Admin Track')).toBeInTheDocument();
    fireEvent.click(screen.getByRole('button', { name: '삭제' }));
    const dialog = screen.getByRole('dialog', { name: '음원 삭제' });
    fireEvent.click(within(dialog).getByRole('button', { name: '삭제' }));

    expect(dialog).toHaveAttribute('aria-busy', 'true');
    expect(
      within(dialog)
        .getAllByRole('button', { name: '닫기' })
        .every((button) => button.hasAttribute('disabled')),
    ).toBe(true);
    fireEvent.keyDown(document, { key: 'Escape' });
    fireEvent.click(dialog.parentElement!);
    for (const closeButton of within(dialog).getAllByRole('button', { name: '닫기' })) {
      fireEvent.click(closeButton);
    }
    expect(
      screen
        .getAllByRole('button', { name: '삭제' })
        .every((button) => button.hasAttribute('disabled')),
    ).toBe(true);
    fireEvent.click(within(dialog).getByRole('button', { name: '삭제' }));
    expect(mocks.deleteTrack).toHaveBeenCalledTimes(1);

    await act(async () => pendingDelete.resolve());
    await waitFor(() => expect(screen.queryByRole('dialog', { name: '음원 삭제' })).toBeNull());
  });

  it('does not repeat a committed delete when authoritative refresh needs recovery', async () => {
    mocks.fetchAdminTracks
      .mockResolvedValueOnce({ dataList: [track], pageInfo })
      .mockRejectedValueOnce(new Error('refresh failed'))
      .mockResolvedValueOnce({ dataList: [], pageInfo: { ...pageInfo, total: 0, end: 0 } });
    renderPage();

    expect(await screen.findByText('Admin Track')).toBeInTheDocument();
    fireEvent.click(screen.getByRole('button', { name: '삭제' }));
    const dialog = screen.getByRole('dialog', { name: '음원 삭제' });
    fireEvent.click(within(dialog).getByRole('button', { name: '삭제' }));

    expect(await within(dialog).findByRole('alert')).toHaveTextContent(
      '삭제는 완료됐지만 최신 목록을 불러오지 못했습니다.',
    );
    fireEvent.click(within(dialog).getByRole('button', { name: '목록 새로고침' }));

    await waitFor(() => expect(screen.queryByRole('dialog', { name: '음원 삭제' })).toBeNull());
    expect(mocks.deleteTrack).toHaveBeenCalledTimes(1);
    expect(mocks.fetchAdminTracks).toHaveBeenCalledTimes(3);
  });
});
