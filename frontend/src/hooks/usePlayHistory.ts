import { useEffect, useState } from 'react';
import { hydratePlayHistory, type LocalPlayEntry } from '@/store/playerStore';
import { isPilotMode } from '@/config/pilotMode';

// The player dialog may overlay a mounted history page. Share only validated
// snapshots and user deletions between open views, never private pilot history.
type HistorySnapshot = { entries: LocalPlayEntry[]; status: 'loading' | 'ready' | 'error' };
const openViews = new Set<(snapshot: HistorySnapshot) => void>();
const loading: HistorySnapshot = { entries: [], status: 'loading' };

function publish(snapshot: HistorySnapshot) {
  openViews.forEach((update) => update(snapshot));
}

/** Only expose links and playback controls after validating the browser snapshot. */
export function usePlayHistory(open = true) {
  const [{ entries, status }, update] = useState<HistorySnapshot>(loading);
  const [attempt, setAttempt] = useState(0);
  const notify = isPilotMode ? update : publish;

  useEffect(() => {
    update(loading);
    if (!open) return;
    if (!isPilotMode) openViews.add(update);
    let active = true;
    void hydratePlayHistory({ refresh: true }).then(
      (items) => {
        if (active) notify({ entries: items, status: 'ready' });
      },
      () => {
        if (active) notify({ entries: [], status: 'error' });
      },
    );
    return () => {
      active = false;
      openViews.delete(update);
    };
  }, [open, attempt, notify]);

  return {
    entries,
    setEntries: (items: LocalPlayEntry[]) => notify({ entries: items, status: 'ready' }),
    status,
    retry: () => setAttempt((current) => current + 1),
  };
}
