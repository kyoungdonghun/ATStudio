import { useSyncExternalStore } from 'react';
import { isPilotMode } from '@/config/pilotMode';
import { useAuthStore } from '@/store/authStore';
import { safeStorage } from '@/utils/safeStorage';

function listen(onChange: () => void) {
  window.addEventListener('storage', onChange);
  window.addEventListener('pageshow', onChange);
  return () => {
    window.removeEventListener('storage', onChange);
    window.removeEventListener('pageshow', onChange);
  };
}

function readAccessToken() {
  return safeStorage.getItem('accessToken');
}

// The API client reads storage at dispatch. Hide the previous tab's order or
// history when it no longer belongs to the session shown in the current tab.
export function useAccountStorageCurrent(): boolean {
  const token = useAuthStore((state) => state.accessToken ?? null);
  const stored = useSyncExternalStore(listen, readAccessToken);
  return isPilotMode || token === stored;
}
