import { isListeningMode, isIntegratedSales } from '@/config/appMode';
import { useListeningCatalog } from '@/hooks/useListeningCatalog';
import { ListeningCatalogStatus } from '@/components/track/ListeningCatalogControls';
import { Link } from 'react-router-dom';
import { useState, useEffect, useRef, type FormEvent, type ChangeEvent } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { useAdminTrackThumbnail } from '@/hooks/useAdminTrackThumbnail';
import { fetchTrackDetailForAdmin, updateTrack, type AudioProcessing } from '@/api/tracks';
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
  const [error, setError] = useState<string | null>(null);
  const [processing, setProcessing] = useState<AudioProcessing | null>(null);
  const [latestProcessing, setLatestProcessing] = useState<AudioProcessing | null>(null);
  const [acceptedMessage, setAcceptedMessage] = useState<string | null>(null);
  const submissionRef = useRef(false);
  const lifecycleRef = useRef(0);
  const streamBlocked = (latestProcessing ?? processing)?.streamReady === false;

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

        setTitle(track.title);
        setBpm(String(track.bpm));
        setTonality(track.tonality);
        setDescription(track.description ?? '');
        setIsActive(track.isActive);
        setCurrentAudioFile(track.audioFile);
        setCurrentThumbnail(track.thumbnail);
        setSelectedTagIds(track.tags.map((t) => t.id));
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
  }, [canonicalTrackID]);

  /* ── Tag toggle ── */
  function toggleTag(tagId: number) {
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
    if (submissionRef.current) return;
    setError(null);

    if (canonicalTrackID === null) return;
    if (isActive && streamBlocked) {
      setError('재생 파일이 아직 준비되지 않아 활성화할 수 없습니다.');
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

    const formData = new FormData();
    formData.append('title', normalizedTitle);
    formData.append('bpm', String(parsedBpm));
    formData.append('tonality', tonality.trim());
    formData.append('description', description.trim());
    formData.append('isActive', String(isActive));
    formData.append('replaceTags', 'true');

    if (audioFile && !isIntegratedSales()) {
      formData.append('audioFile', audioFile);
    }
    if (thumbnail.file) {
      formData.append('thumbnail', thumbnail.file);
    }
    selectedTagIds.forEach((tagId) => {
      formData.append('tagIds', String(tagId));
    });

    submissionRef.current = true;
    const lifecycle = lifecycleRef.current;
    const ownsSubmission = () => lifecycleRef.current === lifecycle;
    setAcceptedMessage(null);
    setSubmitting(true);
    try {
      const accepted = await updateTrack(canonicalTrackID, formData);
      if (!ownsSubmission()) return;
      if (accepted?.audioProcessing && accepted.audioProcessing.state !== 'READY') {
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
      if (ownsSubmission()) setError(audioMutationError(err, '음원 수정에 실패했습니다.'));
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
            onChange={(e) => setDescription(e.target.value)}
          />
        </div>

        {/* Active toggle */}
        <div className={styles.field}>
          <span className={styles.label}>{'활성화 상태'}</span>
          <div className={styles.toggleRow}>
            <button
              type="button"
              className={`${styles.toggle} ${isActive ? styles.toggleActive : ''}`}
              onClick={() => setIsActive((v) => !v)}
              aria-label="음원 활성 상태"
              aria-pressed={isActive}
              disabled={submitting || (!isActive && streamBlocked)}
              aria-describedby={streamBlocked ? 'track-stream-blocked' : undefined}
            />
            <span className={styles.toggleLabel}>{isActive ? '활성' : '비활성'}</span>
          </div>
          {streamBlocked && (
            <span id="track-stream-blocked" className={styles.currentFile}>
              재생 파일이 아직 준비되지 않아 활성화할 수 없습니다.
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
