import { useState, useEffect, useRef, useCallback, type FormEvent, type ChangeEvent } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  isB2TestMode,
  isIntegratedSales,
  isListeningMode,
  isSalesCandidate,
} from '@/config/appMode';
import { createTrack, type AudioProcessing } from '@/api/tracks';
import { classifyLoadError, isAmbiguousMutationError } from '@/api/loadError';
import { fetchTags } from '@/api/tags';
import type { TagItem } from '@/types';
import { audioMutationError } from '@/utils/audioProcessing';
import {
  TITLE_TRACK_MAX,
  BPM_MIN,
  BPM_MAX,
  DESCRIPTION_MAX,
  AUDIO_MAX_SIZE_MB,
  TRACK_UPLOAD_MAX_COUNT,
  isFileSizeOk,
  getAudioAccept,
  AUDIO_FORMAT_LABEL,
  hasValidAudioExtension,
} from '@/utils/validation';
import Button from '@/components/ui/Button';
import Tag from '@/components/ui/Tag';
import AudioProcessingStatus from '@/components/track/AudioProcessingStatus';
import TrackThumbnailField from './TrackThumbnailField';
import { emptyTrackThumbnailSelection, type TrackThumbnailSelection } from './trackThumbnail';
import styles from './TrackUploadPage.module.css';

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

interface TrackEntry {
  id: string; // client-side key
  audioFile: File;
  thumbnail: TrackThumbnailSelection;
  title: string;
  bpm: string;
  tonality: string;
  description: string;
  tagIds: number[];
}

type UploadStatus = 'idle' | 'uploading' | 'done' | 'error' | 'uncertain';

interface TrackUploadState {
  status: UploadStatus;
  error?: string;
  audioProcessing?: AudioProcessing | null;
}

/** Screen 6: Track upload (single + multi) */
export default function TrackUploadPage() {
  const navigate = useNavigate();

  /* ── Track entries ── */
  const [tracks, setTracks] = useState<TrackEntry[]>([]);
  const [uploadStates, setUploadStates] = useState<Record<string, TrackUploadState>>({});
  const ordinary = !isListeningMode && !isB2TestMode() && !isSalesCandidate();
  const uncertainCount = Object.values(uploadStates).filter((s) => s.status === 'uncertain').length;

  function skipUpload(track: TrackEntry) {
    const status = uploadStates[track.id]?.status;
    return status === 'done' || status === 'uncertain';
  }

  /* ── Tag data ── */
  const [genreTags, setGenreTags] = useState<TagItem[]>([]);
  const [moodTags, setMoodTags] = useState<TagItem[]>([]);
  const [instrumentTags, setInstrumentTags] = useState<TagItem[]>([]);
  const [usageTags, setUsageTags] = useState<TagItem[]>([]);

  /* ── UI state ── */
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [expandedIdx, setExpandedIdx] = useState<number | null>(null);
  const [tagLoadFailed, setTagLoadFailed] = useState(false);
  const [tagRetryVersion, setTagRetryVersion] = useState(0);

  const audioInputRef = useRef<HTMLInputElement>(null);
  const submissionRef = useRef(false);
  const lifecycleRef = useRef(0);

  useEffect(() => {
    return () => {
      lifecycleRef.current += 1;
    };
  }, []);

  /* ── Load tags ── */
  useEffect(() => {
    let cancelled = false;
    async function loadTags() {
      setTagLoadFailed(false);
      try {
        const [genres, moods, instruments, usages] = await Promise.all([
          fetchTags('GENRE'),
          fetchTags('MOOD'),
          fetchTags('INSTRUMENT'),
          fetchTags('USAGE'),
        ]);
        if (!cancelled) {
          setGenreTags(genres);
          setMoodTags(moods);
          setInstrumentTags(instruments);
          setUsageTags(usages);
        }
      } catch {
        if (!cancelled) setTagLoadFailed(true);
      }
    }
    loadTags();
    return () => {
      cancelled = true;
    };
  }, [tagRetryVersion]);

  /* ── Add audio files ── */
  const handleAudioSelect = useCallback(
    (e: ChangeEvent<HTMLInputElement>) => {
      if (isIntegratedSales() || submissionRef.current) return;
      const selected = e.target.files;
      if (!selected) return;

      const newFiles = Array.from(selected);

      // File extension check (iOS Safari workaround — accept 속성으로 걸러지지 않는 케이스 대응)
      const invalidType = newFiles.filter((f) => !hasValidAudioExtension(f.name));
      if (invalidType.length > 0) {
        setError(
          `지원하지 않는 파일 형식입니다: ${invalidType.map((f) => f.name).join(', ')} (${AUDIO_FORMAT_LABEL}만 업로드 가능)`,
        );
        if (audioInputRef.current) audioInputRef.current.value = '';
        return;
      }

      // File size check
      const oversized = newFiles.filter((f) => !isFileSizeOk(f, AUDIO_MAX_SIZE_MB));
      if (oversized.length > 0) {
        setError(
          `오디오 파일은 ${AUDIO_MAX_SIZE_MB}MB 이하만 업로드할 수 있습니다. (초과: ${oversized.map((f) => f.name).join(', ')})`,
        );
        if (audioInputRef.current) audioInputRef.current.value = '';
        return;
      }

      const remaining = TRACK_UPLOAD_MAX_COUNT - tracks.length;
      if (remaining <= 0) {
        setError(`최대 ${TRACK_UPLOAD_MAX_COUNT}곡까지 업로드할 수 있습니다.`);
        if (audioInputRef.current) audioInputRef.current.value = '';
        return;
      }

      const filesToAdd = newFiles.slice(0, remaining);
      if (newFiles.length > remaining) {
        setError(
          `최대 ${TRACK_UPLOAD_MAX_COUNT}곡 제한으로 ${newFiles.length - remaining}개 파일이 제외되었습니다.`,
        );
      }

      const newEntries: TrackEntry[] = filesToAdd.map((file) => ({
        id: crypto.randomUUID(),
        audioFile: file,
        thumbnail: emptyTrackThumbnailSelection(),
        title: file.name.replace(/\.[^.]+$/, ''),
        bpm: '',
        tonality: '',
        description: '',
        tagIds: [],
      }));

      setTracks((prev) => [...prev, ...newEntries]);
      // Expand first new track if nothing expanded
      if (expandedIdx === null && newEntries.length > 0) {
        setExpandedIdx(tracks.length);
      }

      if (audioInputRef.current) audioInputRef.current.value = '';
    },
    [tracks.length, expandedIdx],
  );

  /* ── Update track field ── */
  function updateTrack(idx: number, updates: Partial<TrackEntry>) {
    setTracks((prev) => prev.map((t, i) => (i === idx ? { ...t, ...updates } : t)));
  }

  /* ── Toggle tag ── */
  function toggleTag(idx: number, tagId: number) {
    setTracks((prev) =>
      prev.map((t, i) => {
        if (i !== idx) return t;
        const tagIds = t.tagIds.includes(tagId)
          ? t.tagIds.filter((id) => id !== tagId)
          : [...t.tagIds, tagId];
        return { ...t, tagIds };
      }),
    );
  }

  /* ── Remove track ── */
  function removeTrack(idx: number) {
    if (submissionRef.current) return;
    setTracks((prev) => prev.filter((_, i) => i !== idx));
    setUploadStates((prev) => {
      const next = { ...prev };
      delete next[tracks[idx]?.id];
      return next;
    });
    if (expandedIdx === idx) {
      setExpandedIdx(null);
    } else if (expandedIdx !== null && expandedIdx > idx) {
      setExpandedIdx(expandedIdx - 1);
    }
  }

  /* ── Validate ── */
  function validateTrack(track: TrackEntry): string | null {
    if (track.thumbnail.status === 'pending') return '썸네일 이미지 크기를 확인하고 있습니다.';
    if (track.thumbnail.status === 'invalid') {
      return track.thumbnail.error ?? '썸네일 이미지를 다시 선택해주세요.';
    }
    if (!track.title.trim()) return '제목을 입력해주세요.';
    if (!track.bpm || Number(track.bpm) <= 0) return 'BPM을 올바르게 입력해주세요.';
    if (!track.tonality) return '조성을 선택해주세요.';
    return null;
  }

  /* ── Submit all ── */
  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    if (isIntegratedSales() || submissionRef.current) return;
    setError(null);

    if (tracks.length === 0) {
      setError('오디오 파일을 선택해주세요.');
      return;
    }

    // Validate all
    for (let i = 0; i < tracks.length; i++) {
      if (skipUpload(tracks[i])) continue;
      const err = validateTrack(tracks[i]);
      if (err) {
        setError(`트랙 ${i + 1} (${tracks[i].title}): ${err}`);
        setExpandedIdx(i);
        return;
      }
    }

    submissionRef.current = true;
    const lifecycle = lifecycleRef.current;
    const ownsSubmission = () => lifecycleRef.current === lifecycle;
    setSubmitting(true);

    // Upload sequentially
    let hasError = uncertainCount > 0;
    let hasProcessing = Object.values(uploadStates).some(
      (state) => state.audioProcessing && state.audioProcessing.state !== 'READY',
    );
    for (const track of tracks) {
      if (!ownsSubmission()) return;
      if (skipUpload(track)) continue;

      setUploadStates((prev) => ({
        ...prev,
        [track.id]: { status: 'uploading' },
      }));

      const formData = new FormData();
      formData.append('title', track.title.trim());
      formData.append('bpm', track.bpm);
      formData.append('tonality', track.tonality);
      if (track.description.trim()) {
        formData.append('description', track.description.trim());
      }
      formData.append('audioFile', track.audioFile);
      if (track.thumbnail.file) {
        formData.append('thumbnail', track.thumbnail.file);
      }
      track.tagIds.forEach((tagId) => {
        formData.append('tagIds', String(tagId));
      });

      try {
        const accepted = await createTrack(formData);
        if (!ownsSubmission()) return;
        if (accepted?.audioProcessing && accepted.audioProcessing.state !== 'READY') {
          hasProcessing = true;
        }
        setUploadStates((prev) => ({
          ...prev,
          [track.id]: { status: 'done', audioProcessing: accepted?.audioProcessing },
        }));
      } catch (err) {
        if (!ownsSubmission()) return;
        const msg = audioMutationError(
          err,
          '음원 업로드에 실패했습니다. 입력값과 파일 형식을 확인해 주세요.',
        );
        const uncertain =
          ordinary && (isAmbiguousMutationError(err) || classifyLoadError(err) === 'cancelled');
        setUploadStates((prev) => ({
          ...prev,
          [track.id]: { status: uncertain ? 'uncertain' : 'error', error: msg },
        }));
        hasError = true;
        // Continue to next track instead of stopping entirely
      }
    }

    submissionRef.current = false;
    setSubmitting(false);

    if (!hasError && !hasProcessing) {
      navigate('/admin/track-manage');
    } else if (hasError) {
      setError('일부 트랙의 업로드를 완료하지 못했습니다. 각 항목의 안내를 확인해 주세요.');
    }
  }

  const doneCount = Object.values(uploadStates).filter((s) => s.status === 'done').length;
  const hasBlockingThumbnail = tracks.some(
    (track) => track.thumbnail.status === 'pending' || track.thumbnail.status === 'invalid',
  );

  return (
    <div className={styles.page}>
      <h1 className={styles.pageTitle}>{'음원 업로드'}</h1>

      <form className={styles.form} onSubmit={handleSubmit}>
        {error && (
          <div className={styles.error} role="alert">
            {error}
          </div>
        )}

        {/* File select */}
        <div className={styles.field}>
          <span className={`${styles.label} ${styles.required}`} id="track-upload-audio-label">
            {'오디오 파일 선택'}
          </span>
          <label aria-labelledby="track-upload-audio-label" className={styles.fileLabel}>
            <input
              ref={audioInputRef}
              type="file"
              aria-label="오디오 파일 선택"
              accept={getAudioAccept()}
              multiple
              className={styles.fileHidden}
              onChange={handleAudioSelect}
              disabled={submitting || isIntegratedSales()}
            />
            {isIntegratedSales()
              ? '통합 시험 중 음원 등록 중단'
              : tracks.length === 0
                ? '파일 선택 (최대 20곡)'
                : `${tracks.length}곡 선택됨 — 추가 선택`}
          </label>
          <span
            className={styles.label}
          >{`${AUDIO_FORMAT_LABEL}, 파일당 ${AUDIO_MAX_SIZE_MB}MB 이하`}</span>
        </div>

        {/* Track list */}
        {tracks.length > 0 && (
          <div className={styles.trackList}>
            {submitting && (
              <div className={styles.progressBar} role="status">
                {`업로드 중... ${doneCount} / ${tracks.length}`}
              </div>
            )}

            {tracks.map((track, idx) => {
              const state = uploadStates[track.id];
              const uncertain = state?.status === 'uncertain';
              const isExpanded = expandedIdx === idx;
              const statusIcon =
                state?.status === 'done'
                  ? '\u2705'
                  : state?.status === 'error' || uncertain
                    ? '\u274C'
                    : state?.status === 'uploading'
                      ? '\u23F3'
                      : '';

              return (
                <div
                  key={track.id}
                  className={`${styles.trackCard} ${
                    state?.status === 'done' ? styles.trackDone : ''
                  } ${state?.status === 'error' || uncertain ? styles.trackError : ''}`}
                >
                  {/* Header row */}
                  <div className={styles.trackHeader}>
                    <button
                      aria-controls={`track-upload-details-${track.id}`}
                      aria-expanded={isExpanded}
                      className={styles.trackHeaderButton}
                      onClick={() => setExpandedIdx(isExpanded ? null : idx)}
                      type="button"
                    >
                      <span className={styles.trackIdx}>{idx + 1}</span>
                      <span className={styles.trackFileName}>
                        {statusIcon} {track.title || track.audioFile.name}
                      </span>
                      <span className={styles.trackChevron}>
                        {isExpanded ? '\u25B2' : '\u25BC'}
                      </span>
                    </button>
                    {state?.status !== 'done' && (
                      <button
                        aria-label={`${track.title || track.audioFile.name} 제거`}
                        type="button"
                        className={styles.trackRemove}
                        onClick={() => removeTrack(idx)}
                        disabled={submitting}
                      >
                        {'×'}
                      </button>
                    )}
                  </div>

                  {state?.status === 'done' && (
                    <div className={styles.trackBody}>
                      <span role="status">업로드 접수 완료</span>
                      <AudioProcessingStatus value={state.audioProcessing} />
                    </div>
                  )}

                  {(state?.status === 'error' || uncertain) && (
                    <div className={styles.trackErrorMsg} role="alert">
                      {state.error}
                      {uncertain && (
                        <p>
                          이 항목은 다시 전송하지 않습니다.{' '}
                          <a href="/admin/track-manage" target="_blank" rel="noopener noreferrer">
                            음원 관리에서 확인
                          </a>
                          후 등록되지 않은 경우에만 항목을 제거하고 다시 선택해 주세요.
                        </p>
                      )}
                    </div>
                  )}

                  {/* Expanded detail */}
                  {isExpanded && state?.status !== 'done' && (
                    <fieldset
                      className={styles.trackBody}
                      id={`track-upload-details-${track.id}`}
                      disabled={uncertain || (ordinary && submitting)}
                    >
                      {/* Title */}
                      <div className={styles.field}>
                        <label
                          className={`${styles.label} ${styles.required}`}
                          htmlFor={`track-upload-title-${track.id}`}
                        >
                          {'제목'}
                        </label>
                        <input
                          id={`track-upload-title-${track.id}`}
                          className={styles.input}
                          type="text"
                          maxLength={TITLE_TRACK_MAX}
                          value={track.title}
                          onChange={(e) => updateTrack(idx, { title: e.target.value })}
                          placeholder="음원 제목"
                        />
                      </div>

                      {/* BPM + Tonality */}
                      <div className={styles.numberRow}>
                        <div className={styles.field}>
                          <label
                            className={`${styles.label} ${styles.required}`}
                            htmlFor={`track-upload-bpm-${track.id}`}
                          >
                            BPM
                          </label>
                          <input
                            id={`track-upload-bpm-${track.id}`}
                            className={styles.input}
                            type="number"
                            min={BPM_MIN}
                            max={BPM_MAX}
                            value={track.bpm}
                            onChange={(e) => updateTrack(idx, { bpm: e.target.value })}
                            placeholder="BPM을 입력해주세요"
                          />
                        </div>
                        <div className={styles.field}>
                          <label
                            className={`${styles.label} ${styles.required}`}
                            htmlFor={`track-upload-tonality-${track.id}`}
                          >
                            {'조성'}
                          </label>
                          <select
                            id={`track-upload-tonality-${track.id}`}
                            className={styles.select}
                            value={track.tonality}
                            onChange={(e) => updateTrack(idx, { tonality: e.target.value })}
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

                      {/* Thumbnail */}
                      <TrackThumbnailField
                        value={track.thumbnail}
                        onChange={(thumbnail) => updateTrack(idx, { thumbnail })}
                        disabled={submitting || uncertain}
                      />

                      {/* Description */}
                      <div className={styles.field}>
                        <label
                          className={styles.label}
                          htmlFor={`track-upload-description-${track.id}`}
                        >
                          {'설명'}
                        </label>
                        <textarea
                          id={`track-upload-description-${track.id}`}
                          className={styles.textarea}
                          maxLength={DESCRIPTION_MAX}
                          value={track.description}
                          onChange={(e) => updateTrack(idx, { description: e.target.value })}
                          placeholder="음원에 대한 설명 (선택사항)"
                        />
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
                                active={track.tagIds.includes(tag.id)}
                                onClick={() => toggleTag(idx, tag.id)}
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
                                active={track.tagIds.includes(tag.id)}
                                onClick={() => toggleTag(idx, tag.id)}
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
                                active={track.tagIds.includes(tag.id)}
                                onClick={() => toggleTag(idx, tag.id)}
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
                                active={track.tagIds.includes(tag.id)}
                                onClick={() => toggleTag(idx, tag.id)}
                              />
                            ))}
                          </div>
                        )}
                      </div>
                    </fieldset>
                  )}
                </div>
              );
            })}
          </div>
        )}

        {tagLoadFailed && (
          <div className={styles.error} role="alert">
            태그를 불러오지 못했습니다.
            <Button type="button" onClick={() => setTagRetryVersion((version) => version + 1)}>
              다시 시도
            </Button>
          </div>
        )}

        {/* Actions */}
        <div className={styles.actions}>
          {doneCount > 0 && (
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
            disabled={
              isIntegratedSales() ||
              tracks.length === 0 ||
              doneCount + uncertainCount === tracks.length ||
              hasBlockingThumbnail
            }
          >
            {uncertainCount > 0
              ? `확인 필요 ${uncertainCount}곡 제외하고 업로드`
              : tracks.length <= 1
                ? '업로드'
                : `${tracks.length}곡 업로드`}
          </Button>
        </div>
      </form>
    </div>
  );
}
