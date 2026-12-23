/**
 * Safe storage wrappers — tolerate iOS Safari private mode, Safari ITP,
 * disabled cookies/storage, and quota exceeded errors.
 *
 * Direct localStorage / sessionStorage access can throw on access,
 * not just on setItem. Always use these wrappers.
 */

const SALES_PREFIX = 'atstudio.sales-candidate.';
declare const __SALES_RELEASE_ID__: string;

// A locally served preview must never pick up a regular login or playback queue.
function scopedStorage(): [Storage, string] {
  if (import.meta.env.MODE === 'sales-pc-test') return [sessionStorage, sessionPrefix];
  if (import.meta.env.VITE_APP_MODE === 'sales-integrated')
    return [sessionStorage, `atstudio.sales-integrated.${__SALES_RELEASE_ID__}.`];
  return import.meta.env.VITE_APP_MODE === 'sales-candidate'
    ? [sessionStorage, SALES_PREFIX]
    : [localStorage, ''];
}

export const safeStorage = {
  getItem(key: string): string | null {
    try {
      const [storage, prefix] = scopedStorage();
      return storage.getItem(prefix + key);
    } catch {
      return null;
    }
  },
  setItem(key: string, value: string): boolean {
    try {
      const [storage, prefix] = scopedStorage();
      storage.setItem(prefix + key, value);
      return true;
    } catch {
      return false;
    }
  },
  removeItem(key: string): void {
    try {
      const [storage, prefix] = scopedStorage();
      storage.removeItem(prefix + key);
    } catch {
      // ignore
    }
  },
  clear(): void {
    try {
      const [storage, prefix] = scopedStorage();
      if (!prefix) return storage.clear();
      for (const key of Object.keys(storage)) {
        if (key.startsWith(prefix)) storage.removeItem(key);
      }
    } catch {
      // ignore
    }
  },
};

const sessionPrefix =
  import.meta.env.MODE === 'sales-pc-test' ? 'atstudio.pc.' + __SALES_RELEASE_ID__ + '.' : '';
export const safeSessionStorage = {
  getItem(key: string): string | null {
    try {
      return sessionStorage.getItem(sessionPrefix + key);
    } catch {
      return null;
    }
  },
  setItem(key: string, value: string): boolean {
    try {
      sessionStorage.setItem(sessionPrefix + key, value);
      return true;
    } catch {
      return false;
    }
  },
  removeItem(key: string): boolean {
    try {
      sessionStorage.removeItem(sessionPrefix + key);
      return true;
    } catch {
      return false;
    }
  },
};
