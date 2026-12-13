import { isPilotMode } from '@/config/pilotMode';
import { isB2TestMode, isListeningVisitor } from '@/config/appMode';
import axios, { type InternalAxiosRequestConfig, type AxiosResponse } from 'axios';
import { router } from '@/router';
import { useToastStore } from '@/store/toastStore';
import {
  ClearedTrialRefreshError,
  getAuthSessionGeneration,
  getSessionRefreshToken,
  isSameAuthSession,
  isAuthSessionCurrent,
  replaceSessionTokens,
  useAuthStore,
} from '@/store/authStore';
import { safeStorage } from '@/utils/safeStorage';

declare module 'axios' {
  interface AxiosRequestConfig {
    skipAuthReplay?: boolean;
    skipAdminRoleSync?: boolean;
  }
}

const client = axios.create({
  baseURL: '/api',
  timeout: 15_000,
  headers: { 'Content-Type': 'application/json' },
});

interface AuthRequestConfig extends InternalAxiosRequestConfig {
  _retry?: boolean;
  _listeningVisitor?: boolean;
  _authSessionGeneration?: number;
}

function assertCurrentSession(generation: number): void {
  if (!isAuthSessionCurrent(generation)) {
    throw new Error('Stale authentication session');
  }
}

/* ── Request Interceptor: attach JWT + fix FormData Content-Type ── */
client.interceptors.request.use(
  (config: AuthRequestConfig) => {
    // Preserve dispatch ownership when Axios clones a request for replay.
    config._authSessionGeneration ??= getAuthSessionGeneration();
    if (config._retry || (isB2TestMode() && config.url !== '/auth/logout')) {
      assertCurrentSession(config._authSessionGeneration);
    }
    config._listeningVisitor ??= isListeningVisitor(config.method, config.url);
    if (config._listeningVisitor) {
      config.headers.delete('Authorization');
      config.skipAuthReplay = true;
      config.skipAdminRoleSync = true;
    }
    if (isPilotMode && !config._listeningVisitor) {
      const current =
        config.url === '/auth/logout'
          ? isSameAuthSession(config._authSessionGeneration)
          : isAuthSessionCurrent(config._authSessionGeneration);
      if (!current) throw new Error('Stale authentication session');
    }
    const token = config._listeningVisitor
      ? null
      : isPilotMode
        ? useAuthStore.getState().accessToken
        : safeStorage.getItem('accessToken');
    if (isB2TestMode() && !isSameAuthSession(config._authSessionGeneration)) {
      throw new Error('Trial session replaced in another tab');
    }
    if (token && config.headers && !config.headers.Authorization) {
      config.headers.Authorization = `Bearer ${token}`;
    }
    // Let Axios auto-set Content-Type with boundary for FormData
    if (config.data instanceof FormData && config.headers) {
      delete config.headers['Content-Type'];
    }
    return config;
  },
  (error) => {
    throw error;
  },
  { synchronous: true },
);

/* ── Response Interceptor: 401 auto-refresh ── */
interface RefreshFlight {
  sessionGeneration: number;
  promise: Promise<string>;
}

let refreshFlight: RefreshFlight | null = null;
let adminRoleSyncPromise: Promise<void> | null = null;

const AUTH_REFRESH_EXCLUDED_PATHS = [
  '/auth/login',
  '/auth/logout',
  '/auth/refresh',
  '/auth/social/',
];

export function shouldSkipRefresh(config?: { url?: string | undefined }): boolean {
  const url = config?.url ?? '';
  return AUTH_REFRESH_EXCLUDED_PATHS.some((path) => url === path || url.startsWith(path));
}

export function shouldSkipAdminRoleSync(config?: { url?: string | undefined }): boolean {
  const url = config?.url ?? '';
  const path = url.split('?')[0];
  return path === '/users/me' || path === '/auth' || path.startsWith('/auth/');
}

function synchronizeAdminRole(): Promise<void> {
  if (adminRoleSyncPromise) return adminRoleSyncPromise;

  adminRoleSyncPromise = Promise.resolve()
    .then(() => useAuthStore.getState().refreshCurrentUser())
    .then(() => undefined)
    .catch(() => undefined)
    .finally(() => {
      adminRoleSyncPromise = null;
    });
  return adminRoleSyncPromise;
}

function reportClearedSession(generation: number, message: string) {
  // Clearing the store notifies subscribers synchronously. One may already have signed in.
  const stillCleared = () =>
    isAuthSessionCurrent(generation + 1) && !useAuthStore.getState().accessToken;
  if (!stillCleared()) return;
  useToastStore.getState().show('error', message);
  if (stillCleared()) void router.navigate('/login');
}

function refreshSession(generation: number, refreshToken: string): Promise<string> {
  if (isB2TestMode()) {
    assertCurrentSession(generation);
    if (refreshToken !== getSessionRefreshToken()) throw new Error('Trial refresh owner changed');
  }
  if (refreshFlight?.sessionGeneration === generation) return refreshFlight.promise;

  const promise = (async () => {
    try {
      const { data } = await axios.post('/api/auth/refresh', { refreshToken });
      assertCurrentSession(generation);
      const newAccessToken: string = data.data.accessToken;

      replaceSessionTokens(newAccessToken, data.data.refreshToken);
      assertCurrentSession(generation);
      return newAccessToken;
    } catch (refreshError) {
      if (isB2TestMode() && refreshError instanceof ClearedTrialRefreshError) {
        reportClearedSession(
          generation,
          '로그인 정보를 저장하지 못했습니다. 다시 로그인해 주세요.',
        );
      } else if (isAuthSessionCurrent(generation)) {
        if (isPilotMode && getSessionRefreshToken() !== refreshToken) {
          const renewed = useAuthStore.getState().accessToken;
          if (renewed) return renewed;
        }
        useAuthStore.getState().clearSession();
        reportClearedSession(generation, '세션이 만료되었습니다. 다시 로그인해주세요.');
      }
      throw refreshError;
    }
  })();

  const flight = { sessionGeneration: generation, promise };
  refreshFlight = flight;
  const clearFlight = () => {
    if (refreshFlight === flight) refreshFlight = null;
  };
  void promise.then(clearFlight, clearFlight);
  return promise;
}

client.interceptors.response.use(
  (response: AxiosResponse) => {
    const config = response.config as AuthRequestConfig;
    if (
      (isPilotMode || isB2TestMode()) &&
      !config._listeningVisitor &&
      config.url !== '/auth/logout' &&
      config._authSessionGeneration !== undefined
    ) {
      assertCurrentSession(config._authSessionGeneration);
    }
    return response;
  },
  async (error) => {
    const originalRequest = error.config as AuthRequestConfig | undefined;

    // A public request keeps its anonymous ownership even if navigation changes in flight.
    if (originalRequest?._listeningVisitor) return Promise.reject(error);

    if (
      originalRequest?._authSessionGeneration !== undefined &&
      !isAuthSessionCurrent(originalRequest._authSessionGeneration)
    ) {
      return Promise.reject(error);
    }

    if (
      isB2TestMode() &&
      originalRequest?._authSessionGeneration !== undefined &&
      error.response?.status === 403
    ) {
      const code = await getApiErrorCode(error);
      if (!isAuthSessionCurrent(originalRequest._authSessionGeneration))
        return Promise.reject(error);
      if (code === 'TRIAL_CONSENT_REQUIRED' || code === 'TRIAL_CLOSED') {
        const auth = useAuthStore.getState();
        if (code === 'TRIAL_CLOSED') {
          auth.clearSession();
          useToastStore.getState().show('info', '가오픈 이용이 종료되었습니다.');
          void router.navigate('/tracks', { replace: true });
        } else {
          auth.requireTrialConsent();
        }
        return Promise.reject(error);
      }
    }

    if (
      originalRequest &&
      error.response?.status === 403 &&
      useAuthStore.getState().role === 'ADMIN' &&
      !originalRequest.skipAdminRoleSync &&
      !shouldSkipAdminRoleSync(originalRequest)
    ) {
      await synchronizeAdminRole();
      return Promise.reject(error);
    }

    if (
      !originalRequest ||
      error.response?.status !== 401 ||
      originalRequest._retry ||
      originalRequest.skipAuthReplay ||
      shouldSkipRefresh(originalRequest)
    ) {
      return Promise.reject(error);
    }

    const generation = originalRequest._authSessionGeneration;
    if (generation === undefined) return Promise.reject(error);

    const refreshToken = getSessionRefreshToken();
    if (isB2TestMode()) assertCurrentSession(generation);
    if (!refreshToken) {
      useAuthStore.getState().clearSession();
      return Promise.reject(error);
    }

    originalRequest._retry = true;

    const token = await refreshSession(generation, refreshToken);
    assertCurrentSession(generation);
    if (originalRequest.headers) {
      originalRequest.headers.Authorization = `Bearer ${token}`;
    }
    return client(originalRequest);
  },
);

export default client;

/**
 * Check if an API error is a "subscription required" error (JSON responses only).
 * For blob responses (download API), use getApiErrorCode() instead.
 */
export function isSubscriptionRequired(err: unknown): boolean {
  const axErr = err as { response?: { data?: { errorCode?: string } } };
  const data = axErr?.response?.data;
  if (data && typeof data === 'object' && !(data instanceof Blob) && 'errorCode' in data) {
    return data.errorCode === 'NO_ACTIVE_SUBSCRIPTION';
  }
  return false;
}

/**
 * Extract errorCode from an API error, handling both JSON and blob responses.
 */
export async function getApiErrorCode(err: unknown): Promise<string | null> {
  const axErr = err as { response?: { data?: unknown } };
  const data = axErr?.response?.data;
  if (!data) return null;

  // Blob response (e.g. download API with responseType: 'blob')
  if (data instanceof Blob) {
    try {
      const text = await data.text();
      const json = JSON.parse(text);
      return json.errorCode ?? null;
    } catch {
      return null;
    }
  }

  // JSON response
  if (typeof data === 'object' && data !== null && 'errorCode' in data) {
    return (data as { errorCode: string }).errorCode;
  }

  return null;
}

/**
 * Convert a relative upload path from the backend to a full URL.
 * e.g. "playlists/thumbnails/abc.jpg" → "/uploads/playlists/thumbnails/abc.jpg"
 */
export function toUploadUrl(path: string | null | undefined): string | null {
  if (!path) return null;
  if (path.startsWith('/') || path.startsWith('http') || path.startsWith('blob:')) return path;
  return `/uploads/${path}`;
}
