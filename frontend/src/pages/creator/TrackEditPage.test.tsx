import { act, cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react';
import { createMemoryRouter, MemoryRouter, Route, RouterProvider, Routes } from 'react-router-dom';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import type { AdminTrackDetail, AudioProcessing } from '@/api/tracks';
import TrackEditPage from './TrackEditPage';

const mocks = vi.hoisted(() => ({
  fetchTrackDetailForAdmin: vi.fn(),
  updateTrack: vi.fn(),
  fetchTags: vi.fn(),
  fetchAudioProcessing: vi.fn(),
  retryAudioProcessing: vi.fn(),
}));

vi.mock('@/api/tracks', () => ({
  fetchTrackDetailForAdmin: (...args: unknown[]) => mocks.fetchTrackDetailForAdmin(...args),
  updateTrack: (...args: unknown[]) => mocks.updateTrack(...args),
  fetchAudioProcessing: (...args: unknown[]) => mocks.fetchAudioProcessing(...args),
  retryAudioProcessing: (...args: unknown[]) => mocks.retryAudioProcessing(...args),
}));

vi.mock('@/api/tags', () => ({
  fetchTags: (...args: unknown[]) => mocks.fetchTags(...args),
}));

function track(thumbnail: string | null, tags: AdminTrackDetail['tags'] = []): AdminTrackDetail {
  return {
    id: 21,
    title: 'Fresh Track',
    artistName: 'Creator',
    duration: 120,
    bpm: 110,
    tonality: 'C',
    description: 'Description',
    audioFile: 'tracks/audio/fresh.mp3',
    thumbnail,
    waveformData: '[0.100]',
    isActive: true,
    playCount: 1,
    likeCount: 2,
    downloadCount: 3,
    tags,
    createdAt: '2026-08-08T00:00:00',
    updatedAt: '2026-08-08T00:00:00',
  };
}

function renderPage(initialEntry = '/admin/tracks/21/edit') {
  return render(
    <MemoryRouter initialEntries={[initialEntry]}>
      <Routes>
        <Route path="/admin/tracks/:trackId/edit" element={<TrackEditPage />} />
        <Route path="/admin/track-manage" element={<div>Track management</div>} />
      </Routes>
    </MemoryRouter>,
  );
}

function loadWithDimensions(image: HTMLElement, width: number, height: number) {
  Object.defineProperty(image, 'naturalWidth', { configurable: true, value: width });
  Object.defineProperty(image, 'naturalHeight', { configurable: true, value: height });
  fireEvent.load(image);
}

const pending: AudioProcessing = {
  trackId: 21,
  state: 'PENDING',
  generation: 1,
  streamReady: false,
  retryAllowed: false,
  attemptCount: 0,
  errorCode: null,
  updatedAt: null,
};

describe('TrackEditPage thumbnail contract', () => {
  beforeEach(() => {
    mocks.fetchAudioProcessing.mockReset();
    mocks.retryAudioProcessing.mockReset();
    mocks.fetchTrackDetailForAdmin.mockReset();
    mocks.updateTrack.mockReset();
    mocks.fetchTags.mockReset().mockResolvedValue([]);
    Object.defineProperty(URL, 'createObjectURL', {
      configurable: true,
      value: vi.fn().mockReturnValueOnce('blob:wide').mockReturnValueOnce('blob:square'),
    });
    Object.defineProperty(URL, 'revokeObjectURL', {
      configurable: true,
      value: vi.fn(),
    });
  });

  afterEach(() => {
    cleanup();
    vi.useRealTimers();
    vi.unstubAllEnvs();
  });

  it.each(['ordinary', 'sales-integrated'])(
    'sends only the changed status and protects unsaved metadata in %s',
    async (mode) => {
      vi.stubEnv('VITE_APP_MODE', mode);
      const saved = track(null);
      mocks.fetchTrackDetailForAdmin.mockResolvedValue(saved);
      mocks.updateTrack.mockResolvedValue({ ...saved, isActive: false });
      renderPage();
      const title = await screen.findByDisplayValue(saved.title);
      fireEvent.change(title, { target: { value: 'Revised' } });
      fireEvent.click(screen.getByRole('button', { name: '음원 활성 상태' }));
      fireEvent.click(screen.getByRole('button', { name: '저장' }));
      expect(mocks.updateTrack).not.toHaveBeenCalled();
      fireEvent.change(title, { target: { value: saved.title } });
      fireEvent.click(screen.getByRole('button', { name: '저장' }));
      await waitFor(() => expect(mocks.updateTrack).toHaveBeenCalledTimes(1));
      const form = mocks.updateTrack.mock.calls[0][1] as FormData;
      expect(Array.from(form.entries())).toEqual([['isActive', 'false']]);
    },
  );

  it('can save metadata without replacing audio in sales integration', async () => {
    vi.stubEnv('VITE_APP_MODE', 'sales-integrated');
    mocks.fetchTrackDetailForAdmin.mockResolvedValue(track(null));
    mocks.updateTrack.mockResolvedValue(track(null));
    renderPage();
    const file = await screen.findByLabelText('오디오 파일', { selector: 'input' });
    expect(file).toBeDisabled();
    fireEvent.change(file, { target: { files: [new File(['test'], 'audio.wav')] } });
    fireEvent.change(screen.getByDisplayValue('Fresh Track'), { target: { value: 'Revised' } });
    fireEvent.click(screen.getByRole('button', { name: '저장' }));
    await waitFor(() => expect(mocks.updateTrack).toHaveBeenCalledTimes(1));
    const form = mocks.updateTrack.mock.calls[0][1] as FormData;
    expect(form.get('title')).toBe('Revised');
    expect(form.has('audioFile')).toBe(false);
    expect(Array.from(form.entries())).toEqual([['title', 'Revised']]);
  });

  it.each(['ordinary', 'sales-integrated'])(
    'uses the server snapshot after cancelling a replacement, including concurrent edits in %s',
    async (mode) => {
      vi.stubEnv('VITE_APP_MODE', mode);
      const tag = { id: 31, name: 'Rock', type: 'GENRE' as const };
      mocks.fetchTags.mockImplementation((type: string) =>
        Promise.resolve(type === 'GENRE' ? [tag] : []),
      );
      mocks.fetchTrackDetailForAdmin.mockResolvedValue({
        ...track(null),
        audioProcessing: { ...pending, streamReady: true },
      });
      const cancelled = {
        ...track(null, [tag]),
        title: 'Concurrently revised',
        isActive: false,
        audioProcessing: { ...pending, state: 'CANCELLED', generation: 2, streamReady: true },
      };
      mocks.updateTrack.mockResolvedValueOnce(cancelled).mockResolvedValueOnce({
        ...cancelled,
        isActive: true,
        audioProcessing: { ...pending, state: 'READY', generation: 0, streamReady: true },
      });
      renderPage();
      const toggle = await screen.findByRole('button', { name: '음원 활성 상태' });
      const save = screen.getByRole('button', { name: '저장' });
      fireEvent.click(toggle);
      fireEvent.click(save);
      await screen.findByText('변환 취소');
      expect(screen.getByLabelText('제목')).toHaveValue(cancelled.title);
      expect(screen.getByRole('button', { name: 'Rock' })).toHaveAttribute('aria-pressed', 'true');
      if (mode === 'sales-integrated') {
        expect(toggle).toBeEnabled();
        expect(screen.getByText(/교체 전 음원을 검증/)).toBeInTheDocument();
      }
      fireEvent.click(toggle);
      fireEvent.click(save);
      await waitFor(() => expect(mocks.updateTrack).toHaveBeenCalledTimes(2));
      await screen.findByText('Track management');
      expect(mocks.updateTrack.mock.calls.map(([, form]) => Array.from(form.entries()))).toEqual([
        [['isActive', 'false']],
        [['isActive', 'true']],
      ]);
    },
  );

  it.each(['READY', 'CANCELLED'])(
    'leaves a %s recording inactive when the integrated registration check fails',
    async (state) => {
      vi.stubEnv('VITE_APP_MODE', 'sales-integrated');
      mocks.fetchTrackDetailForAdmin.mockResolvedValue({
        ...track(null),
        isActive: false,
        audioProcessing: { ...pending, state, generation: 2, streamReady: true },
      });
      mocks.updateTrack.mockRejectedValue({ response: { status: 409 } });
      renderPage();
      const toggle = await screen.findByRole('button', { name: '음원 활성 상태' });
      fireEvent.click(toggle);
      fireEvent.click(screen.getByRole('button', { name: '저장' }));
      expect(await screen.findByRole('alert')).toHaveTextContent('등록된 음원 버전');
      expect(toggle).toHaveAttribute('aria-pressed', 'false');
      expect(Array.from(mocks.updateTrack.mock.calls[0][1].entries())).toEqual([
        ['isActive', 'true'],
      ]);
    },
  );

  it('blocks another status update after a lost response until the operator checks', async () => {
    mocks.fetchTrackDetailForAdmin.mockResolvedValue(track(null));
    mocks.updateTrack.mockRejectedValue({ code: 'ETIMEDOUT' });
    renderPage();
    fireEvent.click(await screen.findByRole('button', { name: '음원 활성 상태' }));
    fireEvent.click(screen.getByRole('button', { name: '저장' }));
    expect(await screen.findByRole('alert')).toHaveTextContent('서버의 처리 결과를 확인하지');
    expect(screen.queryByRole('button', { name: '저장' })).not.toBeInTheDocument();
    expect(screen.getByRole('link', { name: '음원 관리에서 저장 여부 확인' })).toHaveAttribute(
      'href',
      '/admin/track-manage',
    );
    expect(mocks.updateTrack).toHaveBeenCalledTimes(1);
  });

  it('guards manual activation until the stream is ready and never auto-activates', async () => {
    vi.useFakeTimers();
    mocks.fetchTrackDetailForAdmin.mockResolvedValue({
      ...track(null),
      isActive: false,
      audioProcessing: pending,
    });
    mocks.fetchAudioProcessing.mockResolvedValue({ ...pending, state: 'READY', streamReady: true });
    renderPage();
    await act(async () => undefined);
    const toggle = screen.getByRole('button', { name: '음원 활성 상태' });
    expect(toggle).toBeDisabled();
    fireEvent.click(toggle);
    expect(toggle).toHaveAttribute('aria-pressed', 'false');
    await act(() => vi.advanceTimersByTimeAsync(3000));
    expect(toggle).toBeEnabled();
    expect(toggle).toHaveAttribute('aria-pressed', 'false');
    expect(mocks.updateTrack).not.toHaveBeenCalled();
    fireEvent.click(toggle);
    expect(toggle).toHaveAttribute('aria-pressed', 'true');
  });

  it('keeps active replacement playback and metadata while the queued file is processed', async () => {
    const existing = {
      ...track(null),
      audioProcessing: { ...pending, state: 'READY' as const, streamReady: true },
    };
    mocks.fetchTrackDetailForAdmin.mockResolvedValue(existing);
    mocks.updateTrack.mockResolvedValue({
      ...existing,
      audioProcessing: { ...pending, state: 'PROCESSING', streamReady: true, generation: 2 },
    });
    renderPage();
    await screen.findByDisplayValue('Fresh Track');
    const exact = new File(['x'], 'exact.wav', { type: 'audio/wav' });
    Object.defineProperty(exact, 'size', { value: 104857600 });
    fireEvent.change(screen.getByLabelText('오디오 파일', { selector: 'input' }), {
      target: { files: [exact] },
    });
    fireEvent.click(screen.getByRole('button', { name: '저장' }));
    await screen.findByText('수정 요청 접수 완료');
    expect(screen.getByText('변환 중')).toBeInTheDocument();
    expect(screen.getByText('기존 재생 파일 유지')).toBeInTheDocument();
    expect(screen.getByText('현재: fresh.mp3')).toBeInTheDocument();
    expect(screen.getByDisplayValue('110')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: '음원 활성 상태' })).toHaveAttribute(
      'aria-pressed',
      'true',
    );
    expect((mocks.updateTrack.mock.calls[0][1] as FormData).get('audioFile')).toBe(exact);
  });

  it('rejects one byte over 100MiB for replacement without selecting that file', async () => {
    mocks.fetchTrackDetailForAdmin.mockResolvedValue(track(null));
    renderPage();
    const input = await screen.findByLabelText('오디오 파일', { selector: 'input' });
    const over = new File(['x'], 'over.wav', { type: 'audio/wav' });
    Object.defineProperty(over, 'size', { value: 104857601 });
    fireEvent.change(input, { target: { files: [over] } });
    expect(screen.getByRole('alert')).toHaveTextContent('100MB 이하');
    expect(screen.queryByText('over.wav')).not.toBeInTheDocument();
    expect(mocks.updateTrack).not.toHaveBeenCalled();
  });

  it('maps an authoritative activation conflict without exposing backend diagnostics', async () => {
    mocks.fetchTrackDetailForAdmin.mockResolvedValue(track(null));
    mocks.updateTrack.mockRejectedValue({
      response: { data: { errorCode: 'AUDIO_STREAM_NOT_READY', message: 'secret path' } },
    });
    renderPage();
    fireEvent.click(await screen.findByRole('button', { name: '저장' }));
    expect(await screen.findByRole('alert')).toHaveTextContent(
      '재생 파일이 아직 준비되지 않아 활성화할 수 없습니다.',
    );
    expect(screen.queryByText('secret path')).not.toBeInTheDocument();
  });

  it('retains replacement input and gives safe analysis guidance when saving is rejected', async () => {
    mocks.fetchTrackDetailForAdmin.mockResolvedValue(track(null));
    mocks.updateTrack.mockRejectedValue({
      message: 'Request failed with status code 400',
      response: {
        status: 400,
        data: { errorCode: 'AUDIO_ANALYSIS_FAILED', message: 'private server diagnostic' },
      },
    });
    renderPage();
    const file = new File(['audio'], 'replacement.wav', { type: 'audio/wav' });
    fireEvent.change(await screen.findByLabelText('오디오 파일', { selector: 'input' }), {
      target: { files: [file] },
    });
    fireEvent.click(screen.getByRole('button', { name: '저장' }));
    expect(await screen.findByRole('alert')).toHaveTextContent('음원 파일을 분석하지 못했습니다.');
    expect(screen.queryByText(/Request failed|private/)).not.toBeInTheDocument();
    expect(screen.getByDisplayValue('Fresh Track')).toBeInTheDocument();
    expect(screen.getByText('replacement.wav')).toBeInTheDocument();
    expect(mocks.updateTrack).toHaveBeenCalledTimes(1);
    expect((mocks.updateTrack.mock.calls[0][1] as FormData).get('audioFile')).toBe(file);
  });

  it('ignores a late save when the edit route changes and clears the previous selected audio', async () => {
    let resolve!: (value: AdminTrackDetail) => void;
    mocks.updateTrack.mockReturnValue(
      new Promise((done) => {
        resolve = done;
      }),
    );
    mocks.fetchTrackDetailForAdmin.mockImplementation((id: number) =>
      Promise.resolve({ ...track(null), id, title: `Track ${id}` }),
    );
    const router = createMemoryRouter(
      [
        { path: '/admin/tracks/:trackId/edit', element: <TrackEditPage /> },
        { path: '/admin/track-manage', element: <div>Track management</div> },
      ],
      { initialEntries: ['/admin/tracks/21/edit'] },
    );
    render(<RouterProvider router={router} />);
    await screen.findByDisplayValue('Track 21');
    fireEvent.change(screen.getByLabelText('오디오 파일', { selector: 'input' }), {
      target: { files: [new File(['x'], 'replacement.wav')] },
    });
    fireEvent.click(screen.getByRole('button', { name: '저장' }));
    await act(async () => {
      await router.navigate('/admin/tracks/22/edit');
    });
    await screen.findByDisplayValue('Track 22');
    expect(screen.queryByText('replacement.wav')).not.toBeInTheDocument();
    await act(async () => resolve(track(null)));
    expect(router.state.location.pathname).toBe('/admin/tracks/22/edit');
    expect(screen.getByDisplayValue('Track 22')).toBeInTheDocument();
  });

  it('renders and warns for an existing non-square cover without replacing it on save', async () => {
    const existing = track('tracks/thumbnail/legacy-wide.jpg');
    mocks.fetchTrackDetailForAdmin.mockResolvedValue(existing);
    mocks.updateTrack.mockResolvedValue(existing);
    renderPage();

    const image = await screen.findByAltText('현재 트랙 썸네일');
    expect(image).toHaveAttribute('src', '/uploads/tracks/thumbnail/legacy-wide.jpg');
    expect(screen.getByText('JPEG 또는 PNG, 1:1 필수, 10MB 이하')).toBeInTheDocument();
    expect(screen.getByText('2048x2048px 권장 (필수 아님)')).toBeInTheDocument();
    expect(screen.getByLabelText('썸네일 이미지')).toHaveAttribute(
      'accept',
      'image/jpeg,image/png',
    );

    loadWithDimensions(image, 564, 1404);
    expect(
      screen.getByText('현재 썸네일이 1:1이 아닙니다. 새 정사각형 이미지로 교체를 권장합니다.'),
    ).toBeInTheDocument();
    expect(screen.getByRole('button', { name: '저장' })).toBeEnabled();

    fireEvent.click(screen.getByRole('button', { name: '저장' }));
    await waitFor(() => expect(mocks.updateTrack).toHaveBeenCalledTimes(1));
    const formData = mocks.updateTrack.mock.calls[0][1] as FormData;
    expect(formData.has('thumbnail')).toBe(false);
  });

  it('does not label an existing cover as non-square when it fails to load', async () => {
    mocks.fetchTrackDetailForAdmin.mockResolvedValue(track('tracks/thumbnail/unreadable.jpg'));
    renderPage();

    const image = await screen.findByAltText('현재 트랙 썸네일');
    fireEvent.error(image);

    expect(screen.queryByText(/새 정사각형 이미지로 교체를 권장/)).not.toBeInTheDocument();
    expect(screen.getByRole('button', { name: '저장' })).toBeEnabled();
  });

  it('blocks replacement submission while pending or invalid and enables an exact square cover', async () => {
    const existing = track(null);
    mocks.fetchTrackDetailForAdmin.mockResolvedValue(existing);
    mocks.updateTrack.mockResolvedValue(existing);
    renderPage();

    const thumbnailInput = await screen.findByLabelText('썸네일 이미지');
    const wideFile = new File(['wide'], 'wide.png', { type: 'image/png' });
    fireEvent.change(thumbnailInput, { target: { files: [wideFile] } });
    expect(screen.getByRole('button', { name: '저장' })).toBeDisabled();

    const widePreview = await screen.findByAltText('선택한 트랙 썸네일 미리보기');
    loadWithDimensions(widePreview, 900, 600);
    expect(
      screen.getByText('트랙 썸네일은 가로와 세로 길이가 같은 1:1 이미지여야 합니다.'),
    ).toBeInTheDocument();
    expect(screen.getByRole('button', { name: '저장' })).toBeDisabled();

    const squareFile = new File(['square'], 'square.jpg', { type: 'image/jpeg' });
    fireEvent.change(thumbnailInput, { target: { files: [squareFile] } });
    expect(screen.getByRole('button', { name: '저장' })).toBeDisabled();
    const squarePreview = await screen.findByAltText('선택한 트랙 썸네일 미리보기');
    await waitFor(() => expect(squarePreview).toHaveAttribute('src', 'blob:square'));
    loadWithDimensions(squarePreview, 2048, 2048);
    expect(screen.getByRole('button', { name: '저장' })).toBeEnabled();

    fireEvent.click(screen.getByRole('button', { name: '저장' }));
    await waitFor(() => expect(mocks.updateTrack).toHaveBeenCalledTimes(1));
    const formData = mocks.updateTrack.mock.calls[0][1] as FormData;
    expect(formData.get('thumbnail')).toBe(squareFile);
  });

  it('rejects a malformed route ID without making Track or Tag API calls', async () => {
    renderPage('/admin/tracks/not-a-number/edit');

    expect(await screen.findByRole('alert')).toHaveTextContent('올바른 음원 주소가 아닙니다.');
    expect(screen.getByRole('button', { name: '음원 관리로 이동' })).toBeInTheDocument();
    expect(mocks.fetchTrackDetailForAdmin).not.toHaveBeenCalled();
    expect(mocks.fetchTags).not.toHaveBeenCalled();
    expect(mocks.updateTrack).not.toHaveBeenCalled();
  });

  it('sends explicit empty Tag replacement intent and keeps description clearable', async () => {
    const existingTag = { id: 31, name: 'Rock', type: 'GENRE' as const };
    const existing = track(null, [existingTag]);
    mocks.fetchTrackDetailForAdmin.mockResolvedValue(existing);
    mocks.fetchTags.mockImplementation((type: string) =>
      Promise.resolve(type === 'GENRE' ? [existingTag] : []),
    );
    mocks.updateTrack.mockResolvedValue(existing);
    renderPage();

    fireEvent.click(await screen.findByRole('button', { name: 'Rock' }));
    fireEvent.change(screen.getByDisplayValue('Description'), { target: { value: '   ' } });
    fireEvent.click(screen.getByRole('button', { name: '저장' }));

    await waitFor(() => expect(mocks.updateTrack).toHaveBeenCalledWith(21, expect.any(FormData)));
    const formData = mocks.updateTrack.mock.calls[0][1] as FormData;
    expect(formData.get('replaceTags')).toBe('true');
    expect(formData.getAll('tagIds')).toEqual([]);
    expect(formData.get('description')).toBe('');
  });

  it('submits a newly available tag ID and displays its selection after a fresh edit load', async () => {
    const createdTag = { id: 37, name: 'QA Created Tag', type: 'GENRE' as const };
    mocks.fetchTrackDetailForAdmin.mockResolvedValue(track(null));
    mocks.fetchTags.mockImplementation((type: string) =>
      Promise.resolve(type === 'GENRE' ? [createdTag] : []),
    );
    mocks.updateTrack.mockResolvedValue(track(null, [createdTag]));
    const first = renderPage();
    fireEvent.click(await screen.findByRole('button', { name: 'QA Created Tag' }));
    fireEvent.click(screen.getByRole('button', { name: '저장' }));
    await waitFor(() => expect(mocks.updateTrack).toHaveBeenCalledWith(21, expect.any(FormData)));
    const formData = mocks.updateTrack.mock.calls[0][1] as FormData;
    expect(formData.get('replaceTags')).toBe('true');
    expect(formData.getAll('tagIds')).toEqual(['37']);
    first.unmount();
    mocks.fetchTrackDetailForAdmin.mockResolvedValue(track(null, [createdTag]));
    renderPage();
    const selectedTag = await screen.findByRole('button', { name: 'QA Created Tag' });
    expect(selectedTag).toHaveAttribute('aria-pressed', 'true');
  });

  it('validates nonblank title, integer in-range BPM, and nonblank tonality before construction', async () => {
    const existing = track(null);
    mocks.fetchTrackDetailForAdmin.mockResolvedValue(existing);
    mocks.updateTrack.mockResolvedValue(existing);
    renderPage();

    const titleInput = await screen.findByDisplayValue('Fresh Track');
    const bpmInput = screen.getByDisplayValue('110');
    const tonalityInput = screen.getByRole('combobox');
    const saveButton = screen.getByRole('button', { name: '저장' });
    const form = saveButton.closest('form');
    expect(form).not.toBeNull();

    fireEvent.change(titleInput, { target: { value: '   ' } });
    fireEvent.submit(form!);
    expect(screen.getByText('제목을 입력해 주세요.')).toBeInTheDocument();
    expect(mocks.updateTrack).not.toHaveBeenCalled();

    fireEvent.change(titleInput, { target: { value: 'Fresh Track' } });
    fireEvent.change(bpmInput, { target: { value: '1000' } });
    fireEvent.submit(form!);
    expect(screen.getByText('BPM은 1부터 999 사이의 정수여야 합니다.')).toBeInTheDocument();
    expect(mocks.updateTrack).not.toHaveBeenCalled();

    fireEvent.change(bpmInput, { target: { value: '120' } });
    fireEvent.change(tonalityInput, { target: { value: '' } });
    fireEvent.submit(form!);
    expect(screen.getByText('조성을 선택해 주세요.')).toBeInTheDocument();
    expect(mocks.updateTrack).not.toHaveBeenCalled();
  });

  it('accepts a WAV replacement, rejects M4A, and clears rejected file selection', async () => {
    mocks.fetchTrackDetailForAdmin.mockResolvedValue(track(null));
    renderPage();

    await screen.findByDisplayValue('Fresh Track');
    const audioInput = document.querySelector<HTMLInputElement>('input[type="file"]');
    expect(audioInput).not.toBeNull();
    expect(audioInput).toHaveAttribute('accept', '.mp3,.wav,audio/mpeg,audio/wav,audio/x-wav');

    const rejected = new File(['audio'], 'replacement.m4a', { type: 'audio/mp4' });
    fireEvent.change(audioInput!, { target: { files: [rejected] } });
    expect(screen.getByText(/MP3, WAV만 업로드할 수 있습니다\.$/)).toBeInTheDocument();
    expect(audioInput).toHaveValue('');

    const accepted = new File(['audio'], 'replacement.wav', { type: 'audio/wav' });
    fireEvent.change(audioInput!, { target: { files: [accepted] } });
    expect(screen.queryByText(/MP3, WAV만 업로드할 수 있습니다\.$/)).not.toBeInTheDocument();
    expect(screen.getByText('replacement.wav')).toBeInTheDocument();
  });
});
