import {
  isListeningMode,
  isIntegratedSales,
  isReadOnlyCandidate,
  isB2TestMode,
} from '@/config/appMode';
import { useListeningCatalog } from '@/hooks/useListeningCatalog';
import { ListeningCatalogStatus } from '@/components/track/ListeningCatalogControls';
import { Link } from 'react-router-dom';
import { useState, useEffect, useRef, useCallback, type FormEvent, type ChangeEvent } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { useAdminTrackThumbnail } from '@/hooks/useAdminTrackThumbnail';
import {
  fetchTrackDetailForAdmin,
  updateTrack,
  type AdminTrackDetail,
  type AudioProcessing,
} from '@/api/tracks';
import { classifyLoadError, isAmbiguousMutationError } from '@/api/loadError';
import { fetchTags } from '@/api/tags';
import type { TagItem } from '@/types';
import {
  TITLE_TRACK_MAX,
  BPM_MIN,
  BPM_MAX,
  DESCRIPTION_MAX,
  AUDIO_MAX_SIZE_MB,
  isFileSizeOk,
  getAudioAccept,
  AUDIO_FORMAT_LABEL,
  hasValidAudioExtension,
} from '@/utils/validation';
import { parsePositiveDecimalRouteID } from '@/utils/routeId';
import Button from '@/components/ui/Button';
import Tag from '@/components/ui/Tag';
import AudioProcessingStatus from '@/components/track/AudioProcessingStatus';
import { audioMutationError } from '@/utils/audioProcessing';
import TrackThumbnailField from './TrackThumbnailField';
import { emptyTrackThumbnailSelection, type TrackThumbnailSelection } from './trackThumbnail';
import styles from './TrackEditPage.module.css';

const TONALITIES = [
  'C',
  'C#',
  'D',
  'D#',
  'E',
  'F',
  'F#',
  'G',
  'G#',
  'A',
  'A#',
  'B',
  'Cm',
  'C#m',
  'Dm',
  'D#m',
  'Em',
  'Fm',
  'F#m',
  'Gm',
  'G#m',
  'Am',
  'A#m',
  'Bm',
];

function matchesEditor(track: AdminTrackDetail | null | undefined, id: number) {
  return (
    track?.id === id &&
    typeof track.isActive === 'boolean' &&
    (!track.audioProcessing || track.audioProcessing.trackId === id)
  );
}

function confirmsRestoration(
  track: AdminTrackDetail,
  saved: AdminTrackDetail,
  cancelled: AudioProcessing,
) {
  const ready = track.audioProcessing;
  return (
    track.audioFile === saved.audioFile &&
    ready?.state === 'READY' &&
    ready.streamReady === true &&
    Number.isSafeInteger(ready.generation) &&
    ready.generation >= 0 &&
    // Enqueue and cancellation each advance the counter. Retries may add more.
    ready.generation <= cancelled.generation - 2
  );
}

/** Screen 7: Track edit */
export default function TrackEditPage() {
  const { trackId } = useParams<{ trackId: string }>();
  return isListeningMode ? (
    <ListeningEditGate key={trackId} trackId={trackId} />
  ) : (
    <TrackEditForm key={trackId} trackId={trackId} />
  );
}

function ListeningEditGate({ trackId }: { trackId: string | undefined }) {
  const catalog = useListeningCatalog();
  const id = parsePositiveDecimalRouteID(trackId);
  if (
    catalog.loading ||
    !catalog.snapshot ||
    catalog.hold ||
    (id !== null && catalog.snapshot.trackIds.includes(id))
  ) {
    return (
      <>
        <ListeningCatalogStatus catalog={catalog} />
        <p>공개 중인 음원은 공개해제 후 수정하세요. 상태를 확인할 수 없으면 수정하지 않습니다.</p>
        <Link to="/admin/track-manage">음원 관리로 돌아가기</Link>
      </>
    );
  }
  return <TrackEditForm key={trackId} trackId={trackId} />;
}

function TrackEditForm({ trackId }: { trackId: string | undefined }) {
  const navigate = useNavigate();
  const canonicalTrackID = parsePositiveDecimalRouteID(trackId);

  /* ── Form state ── */
  const [title, setTitle] = useState('');
  const [bpm, setBpm] = useState('');
  const [tonality, setTonality] = useState('');
  const [description, setDescription] = useState('');
  const separateStatus = !isListeningMode && !isReadOnlyCandidate() && !isB2TestMode();
  const original = useRef<Awaited<ReturnType<typeof fetchTrackDetailForAdmin>> | null>(null);
  const [isActive, setIsActive] = useState(false);
  const [audioFile, setAudioFile] = useState<File | null>(null);
  const [thumbnail, setThumbnail] = useState<TrackThumbnailSelection>(() =>
    emptyTrackThumbnailSelection(),
  );
  const [selectedTagIds, setSelectedTagIds] = useState<number[]>([]);

  /* ── Existing file paths ── */
  const [currentAudioFile, setCurrentAudioFile] = useState<string | null>(null);
  const [currentThumbnail, setCurrentThumbnail] = useState<string | null>(null);

  const currentThumbnailURL = useAdminTrackThumbnail(canonicalTrackID, currentThumbnail);

  /* ── Tag data ── */
  const [genreTags, setGenreTags] = useState<TagItem[]>([]);
  const [moodTags, setMoodTags] = useState<TagItem[]>([]);
  const [instrumentTags, setInstrumentTags] = useState<TagItem[]>([]);
  const [usageTags, setUsageTags] = useState<TagItem[]>([]);

  /* ── UI state ── */
  const [pageLoading, setPageLoading] = useState(canonicalTrackID !== null);
  const [submitting, setSubmitting] = useState(false);
  const [uncertain, setUncertain] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [processing, setProcessing] = useState<AudioProcessing | null>(null);
  const [latestProcessing, setLatestProcessing] = useState<AudioProcessing | null>(null);
  const [acceptedMessage, setAcceptedMessage] = useState<string | null>(null);
  const submissionRef = useRef(false);
  const lifecycleRef = useRef(0);
  const currentProcessing = latestProcessing ?? processing;
  const streamBlocked = currentProcessing?.streamReady === false;
  const restorePrior =
    isIntegratedSales() &&
    currentProcessing?.state === 'CANCELLED' &&
    typeof currentAudioFile === 'string' &&
    currentAudioFile.trim() !== '' &&
    currentProcessing.streamReady === true &&
    Number.isSafeInteger(currentProcessing.generation) &&
    currentProcessing.generation >= 2;
  const salesBlocked =
    isIntegratedSales() &&
    !restorePrior &&
    (currentProcessing?.state !== 'READY' || !currentProcessing.streamReady);
  const activationMessage = salesBlocked
    ? '판매 통합 시험에서는 변환 완료 상태와 재생 파일, 음원 등록 정보를 확인한 뒤 활성화할 수 있습니다.'
    : '재생 파일이 아직 준비되지 않아 활성화할 수 없습니다.';

  const loadFields = useCallback((track: Awaited<ReturnType<typeof fetchTrackDetailForAdmin>>) => {
    setTitle(track.title);
    setBpm(String(track.bpm));
    setTonality(track.tonality);
    setDescription(track.description ?? '');
    setSelectedTagIds(track.tags.map((tag) => tag.id));
  }, []);

  useEffect(() => {
    return () => {
      lifecycleRef.current += 1;
    };
  }, []);

  /* ── Load existing track + tags ── */
  useEffect(() => {
    let cancelled = false;

    async function loadData() {
      if (canonicalTrackID === null) {
        setPageLoading(false);
        return;
      }

      setPageLoading(true);
      setError(null);

      try {
        const [track, genres, moods, instruments, usages] = await Promise.all([
          fetchTrackDetailForAdmin(canonicalTrackID),
          fetchTags('GENRE'),
          fetchTags('MOOD'),
          fetchTags('INSTRUMENT'),
          fetchTags('USAGE'),
        ]);

        if (cancelled) return;

        if (isIntegratedSales() && !matchesEditor(track, canonicalTrackID)) {
          setError('요청한 음원과 응답이 일치하지 않습니다. 음원 관리에서 다시 확인해 주세요.');
          return;
        }
        original.current = track;
        loadFields(track);
        setIsActive(track.isActive);
        setCurrentAudioFile(track.audioFile);
        setCurrentThumbnail(track.thumbnail);
        setProcessing(track.audioProcessing ?? null);

        setGenreTags(genres);
        setMoodTags(moods);
        setInstrumentTags(instruments);
        setUsageTags(usages);
      } catch (err) {
        if (!cancelled) {
          setError(err instanceof Error ? err.message : '데이터를 불러올 수 없습니다.');
        }
      } finally {
        if (!cancelled) setPageLoading(false);
      }
    }

    loadData();
    return () => {
      cancelled = true;
    };
  }, [canonicalTrackID, loadFields]);

  /* ── Tag toggle ── */
  function toggleTag(tagId: number) {
    if (separateStatus && submissionRef.current) return;
    setSelectedTagIds((prev) =>
      prev.includes(tagId) ? prev.filter((id) => id !== tagId) : [...prev, tagId],
    );
  }

  /* ── File handlers ── */
  function handleAudioChange(e: ChangeEvent<HTMLInputElement>) {
    if (isIntegratedSales()) return;
    const file = e.target.files?.[0] ?? null;
    if (file) {
      if (!hasValidAudioExtension(file.name)) {
        setError(`지원하지 않는 파일 형식입니다. ${AUDIO_FORMAT_LABEL}만 업로드할 수 있습니다.`);
        e.target.value = '';
        return;
      }
      if (!isFileSizeOk(file, AUDIO_MAX_SIZE_MB)) {
        setError(`오디오 파일은 ${AUDIO_MAX_SIZE_MB}MB 이하만 업로드할 수 있습니다.`);
        e.target.value = '';
        return;
      }
    }
    setError(null);
    setAudioFile(file);
  }

  /* ── Submit ── */
  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    if (submissionRef.current || uncertain) return;
    setError(null);

    const saved = original.current;
    if (canonicalTrackID === null || !saved) return;
    if (isActive && (streamBlocked || (!saved.isActive && salesBlocked))) {
      setError(activationMessage);
      return;
    }
    if (thumbnail.status === 'pending') {
      setError('썸네일 이미지 크기를 확인하고 있습니다. 잠시 후 다시 시도해주세요.');
      return;
    }
    if (thumbnail.status === 'invalid') {
      setError(thumbnail.error ?? '썸네일 이미지를 다시 선택해주세요.');
      return;
    }

    const tagsChanged =
      selectedTagIds.length !== saved.tags.length ||
      saved.tags.some((tag) => !selectedTagIds.includes(tag.id));
    const formData = new FormData();
    if (separateStatus && saved.isActive !== isActive) {
      if (
        title !== saved.title ||
        bpm !== String(saved.bpm) ||
        tonality !== saved.tonality ||
        description !== (saved.description ?? '') ||
        audioFile ||
        thumbnail.file ||
        tagsChanged
      ) {
        setError(
          '활성 상태와 다른 항목은 따로 저장해 주세요. 상태를 되돌리면 다른 수정 사항을 먼저 저장할 수 있습니다.',
        );
        return;
      }
      formData.append('isActive', String(isActive));
    } else {
      const normalizedTitle = title.trim();
      const parsedBpm = Number(bpm);
      if (!normalizedTitle) {
        setError('제목을 입력해 주세요.');
        return;
      }
      if (
        !/^\d+$/.test(bpm) ||
        !Number.isInteger(parsedBpm) ||
        parsedBpm < BPM_MIN ||
        parsedBpm > BPM_MAX
      ) {
        setError(`BPM은 ${BPM_MIN}부터 ${BPM_MAX} 사이의 정수여야 합니다.`);
        return;
      }
      if (!tonality.trim()) {
        setError('조성을 선택해 주세요.');
        return;
      }

      if (!separateStatus || title !== saved.title) formData.append('title', normalizedTitle);
      if (!separateStatus || parsedBpm !== saved.bpm) formData.append('bpm', String(parsedBpm));
      if (!separateStatus || tonality !== saved.tonality)
        formData.append('tonality', tonality.trim());
      if (!separateStatus || description !== (saved.description ?? '')) {
        formData.append('description', description.trim());
      }
      if (!separateStatus) formData.append('isActive', String(isActive));
      if (!separateStatus || tagsChanged) {
        formData.append('replaceTags', 'true');
        selectedTagIds.forEach((tagId) => formData.append('tagIds', String(tagId)));
      }

      if (audioFile && !isIntegratedSales()) {
        formData.append('audioFile', audioFile);
      }
      if (thumbnail.file) {
        formData.append('thumbnail', thumbnail.file);
      }
    }

    submissionRef.current = true;
    const lifecycle = lifecycleRef.current;
    const ownsSubmission = () => lifecycleRef.current === lifecycle;
    setAcceptedMessage(null);
    setSubmitting(true);
    try {
      const accepted = await updateTrack(canonicalTrackID, formData);
      if (!ownsSubmission()) return;
      const changingStatus = saved.isActive !== isActive;
      if (
        isIntegratedSales() &&
        (!matchesEditor(accepted, canonicalTrackID) ||
          (changingStatus && accepted.isActive !== isActive) ||
          (changingStatus &&
            isActive &&
            restorePrior &&
            !confirmsRestoration(accepted, saved, currentProcessing)))
      ) {
        setError(
          '요청한 음원과 처리 결과를 대조할 수 없습니다. 음원 관리에서 저장 여부를 확인해 주세요.',
        );
        setUncertain(true);
        return;
      }
      if (accepted?.audioProcessing && accepted.audioProcessing.state !== 'READY') {
        original.current = accepted;
        if (separateStatus) loadFields(accepted);
        setProcessing(accepted.audioProcessing);
        setLatestProcessing(null);
        setCurrentAudioFile(accepted.audioFile);
        setIsActive(accepted.isActive);
        setAudioFile(null);
        setThumbnail(emptyTrackThumbnailSelection());
        setCurrentThumbnail(accepted.thumbnail);
        setAcceptedMessage('수정 요청 접수 완료');
      } else {
        navigate('/admin/track-manage');
      }
    } catch (err) {
      if (!ownsSubmission()) return;
      if (
        isIntegratedSales() &&
        isActive &&
        !saved.isActive &&
        (err as { response?: { status?: number } })?.response?.status === 409
      ) {
        setIsActive(saved.isActive);
        setError('활성화하지 못했습니다. 변환 상태와 재생 파일, 등록된 음원 버전을 확인해 주세요.');
      } else {
        setError(audioMutationError(err, '음원 수정에 실패했습니다.'));
        if (
          separateStatus &&
          (isAmbiguousMutationError(err) || classifyLoadError(err) === 'cancelled')
        ) {
          setUncertain(true);
        }
      }
    } finally {
      if (ownsSubmission()) {
        submissionRef.current = false;
        setSubmitting(false);
      }
    }
  }

  if (pageLoading) {
    return (
      <div className={styles.page}>
        <div className={styles.loading} role="status">
          {'음원 정보를 불러오는 중입니다.'}
        </div>
      </div>
    );
  }

  if (canonicalTrackID === null) {
    return (
      <div className={styles.page}>
        <div className={styles.error} role="alert">
          올바른 음원 주소가 아닙니다.
        </div>
        <div className={styles.actions}>
          <Button type="button" onClick={() => navigate('/admin/track-manage')}>
            음원 관리로 이동
          </Button>
        </div>
      </div>
    );
  }

  if (uncertain) {
    return (
      <div className={styles.page}>
        <p role="alert">{error}</p>
        <Link to="/admin/track-manage">음원 관리에서 저장 여부 확인</Link>
      </div>
    );
  }

  return (
    <div className={styles.page}>
      <h1 className={styles.pageTitle}>{'음원 수정'}</h1>

      <form className={styles.form} onSubmit={handleSubmit}>
        {error && (
          <div className={styles.error} role="alert">
            {error}
          </div>
        )}
        {acceptedMessage && <div role="status">{acceptedMessage}</div>}
        <AudioProcessingStatus
          value={processing}
          onChange={setLatestProcessing}
          disabled={submitting}
        />

        {/* File uploads */}
        <div className={styles.fileRow}>
          <div className={styles.fileBox}>
            <div className={styles.field}>
              <span className={styles.label} id="track-edit-audio-label">
                {'오디오 파일'}
              </span>
              <label
                aria-labelledby="track-edit-audio-label"
                className={`${styles.fileLabel} ${audioFile ? styles.fileLabelSelected : ''}`}
              >
                <input
                  type="file"
                  aria-label="오디오 파일"
                  accept={getAudioAccept()}
                  className={styles.fileHidden}
                  onChange={handleAudioChange}
                  disabled={submitting || isIntegratedSales()}
                />
                {isIntegratedSales()
                  ? '통합 시험 중 원본 교체 중단'
                  : audioFile
                    ? audioFile.name
                    : '새 파일 선택'}
              </label>
              <span
                className={styles.currentFile}
              >{`${AUDIO_FORMAT_LABEL}, 파일당 ${AUDIO_MAX_SIZE_MB}MB 이하`}</span>
              {currentAudioFile && !audioFile && (
                <span className={styles.currentFile}>
                  {'현재: '}
                  {currentAudioFile.split('/').pop()}
                </span>
              )}
            </div>
          </div>

          <div className={styles.fileBox}>
            <TrackThumbnailField
              value={thumbnail}
              onChange={setThumbnail}
              existingImageUrl={currentThumbnailURL}
              existingFileName={currentThumbnail?.split('/').pop() ?? null}
              disabled={submitting}
            />
          </div>
        </div>

        {/* Title */}
        <div className={styles.field}>
          <label className={`${styles.label} ${styles.required}`} htmlFor="track-edit-title">
            {'제목'}
          </label>
          <input
            id="track-edit-title"
            className={styles.input}
            type="text"
            maxLength={TITLE_TRACK_MAX}
            value={title}
            disabled={separateStatus && submitting}
            onChange={(e) => setTitle(e.target.value)}
          />
        </div>

        {/* BPM + Tonality */}
        <div className={styles.numberRow}>
          <div className={styles.field}>
            <label className={`${styles.label} ${styles.required}`} htmlFor="track-edit-bpm">
              BPM
            </label>
            <input
              id="track-edit-bpm"
              className={styles.input}
              type="number"
              min={BPM_MIN}
              max={BPM_MAX}
              value={bpm}
              disabled={separateStatus && submitting}
              onChange={(e) => setBpm(e.target.value)}
            />
          </div>
          <div className={styles.field}>
            <label className={`${styles.label} ${styles.required}`} htmlFor="track-edit-tonality">
              {'조성'}
            </label>
            <select
              id="track-edit-tonality"
              className={styles.select}
              value={tonality}
              disabled={separateStatus && submitting}
              onChange={(e) => setTonality(e.target.value)}
            >
              <option value="">{'선택'}</option>
              {TONALITIES.map((t) => (
                <option key={t} value={t}>
                  {t}
                </option>
              ))}
            </select>
          </div>
        </div>

        {/* Description */}
        <div className={styles.field}>
          <label className={styles.label} htmlFor="track-edit-description">
            {'설명'}
          </label>
          <textarea
            id="track-edit-description"
            className={styles.textarea}
            maxLength={DESCRIPTION_MAX}
            value={description}
            disabled={separateStatus && submitting}
            onChange={(e) => setDescription(e.target.value)}
          />
        </div>

        {/* Active toggle */}
        <div className={styles.field}>
          <span className={styles.label}>{'활성화 상태'}</span>
          {separateStatus && (
            <p>활성 상태는 따로 저장하세요. 비활성화하면 진행 중인 음원 교체가 취소됩니다.</p>
          )}
          {restorePrior && (
            <p>
              활성화하면 서버에서 교체 전 음원을 검증한 뒤 복구합니다. 취소한 교체는 재개하지
              않습니다.
            </p>
          )}
          <div className={styles.toggleRow}>
            <button
              type="button"
              className={`${styles.toggle} ${isActive ? styles.toggleActive : ''}`}
              onClick={() => setIsActive((v) => !v)}
              aria-label="음원 활성 상태"
              aria-pressed={isActive}
              disabled={submitting || (!isActive && (streamBlocked || salesBlocked))}
              aria-describedby={streamBlocked || salesBlocked ? 'track-stream-blocked' : undefined}
            />
            <span className={styles.toggleLabel}>{isActive ? '활성' : '비활성'}</span>
          </div>
          {(streamBlocked || salesBlocked) && (
            <span id="track-stream-blocked" className={styles.currentFile}>
              {activationMessage}
            </span>
          )}
        </div>

        {/* Tags */}
        <div className={styles.tagSection}>
          <span className={styles.label}>{'태그'}</span>

          {genreTags.length > 0 && (
            <div className={styles.tagGroup}>
              <span className={styles.tagGroupLabel}>{'장르'}</span>
              {genreTags.map((tag) => (
                <Tag
                  key={tag.id}
                  label={tag.name}
                  active={selectedTagIds.includes(tag.id)}
                  onClick={() => toggleTag(tag.id)}
                />
              ))}
            </div>
          )}

          {moodTags.length > 0 && (
            <div className={styles.tagGroup}>
              <span className={styles.tagGroupLabel}>{'분위기'}</span>
              {moodTags.map((tag) => (
                <Tag
                  key={tag.id}
                  label={tag.name}
                  active={selectedTagIds.includes(tag.id)}
                  onClick={() => toggleTag(tag.id)}
                />
              ))}
            </div>
          )}

          {instrumentTags.length > 0 && (
            <div className={styles.tagGroup}>
              <span className={styles.tagGroupLabel}>{'악기'}</span>
              {instrumentTags.map((tag) => (
                <Tag
                  key={tag.id}
                  label={tag.name}
                  active={selectedTagIds.includes(tag.id)}
                  onClick={() => toggleTag(tag.id)}
                />
              ))}
            </div>
          )}

          {usageTags.length > 0 && (
            <div className={styles.tagGroup}>
              <span className={styles.tagGroupLabel}>{'용도'}</span>
              {usageTags.map((tag) => (
                <Tag
                  key={tag.id}
                  label={`#${tag.name}`}
                  active={selectedTagIds.includes(tag.id)}
                  onClick={() => toggleTag(tag.id)}
                />
              ))}
            </div>
          )}
        </div>

        {/* Actions */}
        <div className={styles.actions}>
          {acceptedMessage && (
            <Button
              type="button"
              variant="outline"
              onClick={() => navigate('/admin/track-manage')}
              disabled={submitting}
            >
              음원 관리로 이동
            </Button>
          )}
          <Button variant="ghost" type="button" onClick={() => navigate(-1)} disabled={submitting}>
            {'취소'}
          </Button>
          <Button
            type="submit"
            loading={submitting}
            disabled={thumbnail.status === 'pending' || thumbnail.status === 'invalid'}
          >
            {'저장'}
          </Button>
        </div>
      </form>
    </div>
  );
}
