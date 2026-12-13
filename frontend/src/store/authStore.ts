import { create } from 'zustand';
import type { User, UserRole } from '@/types';
import { useLikeStore } from '@/store/likeStore';
import { useAlbumLikeStore } from '@/store/albumLikeStore';
import { safeStorage } from '@/utils/safeStorage';
import { isPilotMode } from '@/config/pilotMode';
import { isB2TestMode } from '@/config/appMode';
import {
  isPilotSessionStorageKey,
  PILOT_SESSION_CHANGED,
  readPilotSession,
  removePilotSession,
  savePilotSession,
  startPilotSession,
} from './pilotSession';

let pilotSession = isPilotMode ? readPilotSession() : null;
let trialRefreshToken = isB2TestMode() ? safeStorage.getItem('refreshToken') : null;

function loadUser(): User | null {
  try {
    const raw = safeStorage.getItem('user');
    return raw ? JSON.parse(raw) : null;
  } catch {
    return null;
  }
}

function loadRole(): UserRole {
  const user = loadUser();
  return user?.role ?? 'GUEST';
}

interface CurrentUserRefresh {
  sessionGeneration: number;
  userID: number;
  promise: Promise<User>;
}

let sessionGeneration = 0;
let currentUserRefresh: CurrentUserRefresh | null = null;
let logoutInFlight: {
  sessionGeneration: number;
  promise: Promise<LogoutOutcome>;
} | null = null;

export function getAuthSessionGeneration(): number {
  return sessionGeneration;
}

export function isAuthSessionCurrent(generation: number): boolean {
  return isSameAuthSession(generation) && logoutInFlight?.sessionGeneration !== generation;
}

export function isSameAuthSession(generation: number): boolean {
  if (isPilotMode) synchronizePilotSession();
  if (isB2TestMode() && !ownsTrialStorage()) return false;
  return sessionGeneration === generation;
}

function ownsTrialStorage(): boolean {
  return (
    useAuthStore.getState().accessToken === safeStorage.getItem('accessToken') &&
    trialRefreshToken === safeStorage.getItem('refreshToken')
  );
}

// A multi-key localStorage write may fail halfway through. Only remove a
// value we just wrote if it still belongs to this operation.
function discardTrialWrite(key: string, value: string) {
  if (isB2TestMode() && safeStorage.getItem(key) === value) safeStorage.removeItem(key);
}

export function getSessionRefreshToken(): string | null {
  if (isB2TestMode()) return ownsTrialStorage() ? trialRefreshToken : null;
  return isPilotMode ? (pilotSession?.refreshToken ?? null) : safeStorage.getItem('refreshToken');
}

export class ClearedTrialRefreshError extends Error {}

export function replaceSessionTokens(accessToken: string, refreshToken?: string): void {
  if (isB2TestMode() && !ownsTrialStorage()) throw new Error('Trial session replaced');
  if (isPilotMode) {
    if (!pilotSession) throw new Error('Missing pilot session');
    const next = {
      ...pilotSession,
      accessToken,
      refreshToken: refreshToken ?? pilotSession.refreshToken,
    };
    savePilotSession(next);
    pilotSession = next;
  } else {
    const accessSaved = safeStorage.setItem('accessToken', accessToken);
    if (!accessSaved || (refreshToken && !safeStorage.setItem('refreshToken', refreshToken))) {
      if (
        isB2TestMode() &&
        accessSaved &&
        safeStorage.getItem('accessToken') === accessToken &&
        safeStorage.getItem('refreshToken') === trialRefreshToken
      ) {
        if (trialRefreshToken) discardTrialWrite('refreshToken', trialRefreshToken);
        discardTrialWrite('user', JSON.stringify(useAuthStore.getState().user));
      }
      if (accessSaved) discardTrialWrite('accessToken', accessToken);
      const message = 'Failed to persist refreshed authentication session';
      if (isB2TestMode()) {
        useAuthStore.getState().clearSession();
        throw new ClearedTrialRefreshError(message);
      }
      throw new Error(message);
    }
  }
  if (isB2TestMode() && refreshToken) trialRefreshToken = refreshToken;
  useAuthStore.setState({ accessToken });
}

export const UNCONFIRMED_LOGOUT_WARNING =
  '서버 로그아웃 확인에 실패했습니다. 이 기기에서는 로그아웃되었습니다.';

export interface LogoutOutcome {
  serverConfirmed: boolean;
}

function advanceSessionGeneration(): void {
  sessionGeneration += 1;
  if (isPilotMode) window.dispatchEvent(new Event(PILOT_SESSION_CHANGED));
}

interface AuthState {
  user: User | null;
  trialStatus: 'unknown' | 'required' | 'accepted';
  requireTrialConsent: () => void;
  accessToken: string | null;
  role: UserRole;
  stageTokens: (accessToken: string, refreshToken: string) => void;
  login: (accessToken: string, user: User, refreshToken?: string | null) => void;
  updateUser: (user: User) => boolean;
  refreshCurrentUser: () => Promise<User>;
  logout: () => Promise<LogoutOutcome>;
  clearSession: () => void;
  isAuthenticated: () => boolean;
}

export const useAuthStore = create<AuthState>((set, get) => ({
  // Never trust a stored acceptance, including one from another trial version.
  trialStatus: 'unknown',
  requireTrialConsent: () => {
    if (get().trialStatus === 'required' || !get().accessToken) return;
    advanceSessionGeneration();
    set({ trialStatus: 'required' });
  },
  user: isPilotMode ? (pilotSession?.user ?? null) : loadUser(),
  accessToken: isPilotMode
    ? (pilotSession?.accessToken ?? null)
    : safeStorage.getItem('accessToken'),
  role: isPilotMode ? (pilotSession?.user.role ?? 'GUEST') : loadRole(),

  stageTokens: (accessToken: string, refreshToken: string) => {
    const stagedGeneration = sessionGeneration + 1;
    get().clearSession();
    // Clearing notifies subscribers synchronously; a newer session owns any subsequent writes.
    if (!isAuthSessionCurrent(stagedGeneration)) return;

    const accessTokenStored = safeStorage.setItem('accessToken', accessToken);
    const refreshTokenStored = safeStorage.setItem('refreshToken', refreshToken);
    if (!accessTokenStored || !refreshTokenStored) {
      if (accessTokenStored) discardTrialWrite('accessToken', accessToken);
      if (refreshTokenStored) discardTrialWrite('refreshToken', refreshToken);
      get().clearSession();
      throw new Error('Failed to stage authentication tokens');
    }

    if (isB2TestMode()) trialRefreshToken = refreshToken;
    set({ accessToken });
  },

  login: (accessToken: string, user: User, refreshToken) => {
    if (isPilotMode) {
      pilotSession = startPilotSession(user, accessToken, refreshToken ?? null);
      advanceSessionGeneration();
      useLikeStore.setState({ likedIds: new Set(), loaded: false });
      set({ accessToken, user, role: user.role });
      return;
    }
    advanceSessionGeneration();
    const accessTokenStored = safeStorage.setItem('accessToken', accessToken);
    let refreshTokenStored = true;
    if (refreshToken !== undefined || isB2TestMode()) {
      if (refreshToken) {
        refreshTokenStored = safeStorage.setItem('refreshToken', refreshToken);
      } else {
        safeStorage.removeItem('refreshToken');
      }
    }
    const serialized = JSON.stringify(user);
    const userStored = safeStorage.setItem('user', serialized);
    if (!accessTokenStored || !refreshTokenStored || !userStored) {
      if (accessTokenStored) discardTrialWrite('accessToken', accessToken);
      if (refreshTokenStored && refreshToken) discardTrialWrite('refreshToken', refreshToken);
      if (userStored) discardTrialWrite('user', serialized);
      get().clearSession();
      throw new Error('Failed to persist authentication session');
    }
    if (isB2TestMode()) trialRefreshToken = refreshToken || null;
    set({
      accessToken,
      user,
      role: user.role,
      trialStatus:
        user.trialConsentRequired === true
          ? 'required'
          : user.trialConsentRequired === false
            ? 'accepted'
            : 'unknown',
    });
  },

  updateUser: (user: User) => {
    if (isB2TestMode() && !ownsTrialStorage()) return false;
    if (isPilotMode) {
      if (!pilotSession || user.id !== pilotSession.user.id) return false;
      const next = { ...pilotSession, user };
      savePilotSession(next);
      pilotSession = next;
    } else if (!get().accessToken || !safeStorage.setItem('user', JSON.stringify(user))) {
      return false;
    }

    set({ user, role: user.role });
    return true;
  },

  refreshCurrentUser: () => {
    const sessionAccessToken = get().accessToken;
    const sessionUserID = get().user?.id;
    const initiatingSessionGeneration = sessionGeneration;
    if (
      !sessionAccessToken ||
      sessionUserID === undefined ||
      !isAuthSessionCurrent(initiatingSessionGeneration)
    ) {
      return Promise.reject(
        new Error('Cannot refresh current user without an authenticated session'),
      );
    }
    if (
      currentUserRefresh?.sessionGeneration === initiatingSessionGeneration &&
      currentUserRefresh.userID === sessionUserID
    ) {
      return currentUserRefresh.promise;
    }

    const promise = (async () => {
      const { fetchMe } = await import('@/api/auth');
      if (!isAuthSessionCurrent(initiatingSessionGeneration)) {
        throw new Error('Stale current-user refresh result');
      }
      const refreshedUser = await fetchMe();
      const currentSession = get();
      if (
        !isAuthSessionCurrent(initiatingSessionGeneration) ||
        currentSession.user?.id !== sessionUserID ||
        refreshedUser.id !== sessionUserID
      ) {
        throw new Error('Stale current-user refresh result');
      }
      if (!get().updateUser(refreshedUser)) {
        throw new Error('Failed to persist refreshed user');
      }
      return refreshedUser;
    })();

    const refresh = {
      sessionGeneration: initiatingSessionGeneration,
      userID: sessionUserID,
      promise,
    };
    currentUserRefresh = refresh;
    const clearRefresh = () => {
      if (currentUserRefresh === refresh) currentUserRefresh = null;
    };
    void promise.then(clearRefresh, clearRefresh);

    return promise;
  },

  logout: () => {
    if (!isSameAuthSession(sessionGeneration)) return Promise.resolve({ serverConfirmed: false });
    if (logoutInFlight?.sessionGeneration === sessionGeneration) return logoutInFlight.promise;

    // Invalidate pending refreshes before awaiting server revocation.
    advanceSessionGeneration();
    const initiatingSessionGeneration = sessionGeneration;

    const promise = (async (): Promise<LogoutOutcome> => {
      let serverConfirmed = false;
      try {
        const { logoutSession } = await import('@/api/auth');
        if (isSameAuthSession(initiatingSessionGeneration)) {
          serverConfirmed = (await logoutSession()) === 'confirmed';
        }
      } catch {
        serverConfirmed = false;
      } finally {
        if (isSameAuthSession(initiatingSessionGeneration)) get().clearSession();
      }
      return { serverConfirmed };
    })();

    const logout = { sessionGeneration: initiatingSessionGeneration, promise };
    logoutInFlight = logout;
    const clearLogoutInFlight = () => {
      if (logoutInFlight === logout) logoutInFlight = null;
    };
    void promise.then(clearLogoutInFlight, clearLogoutInFlight);
    return promise;
  },

  clearSession: () => {
    advanceSessionGeneration();
    if (isPilotMode) {
      if (pilotSession) removePilotSession(pilotSession.id);
      pilotSession = null;
    } else if (!isB2TestMode() || ownsTrialStorage()) {
      safeStorage.removeItem('accessToken');
      safeStorage.removeItem('refreshToken');
      safeStorage.removeItem('user');
    }
    trialRefreshToken = null;
    set({ accessToken: null, user: null, role: 'GUEST', trialStatus: 'unknown' });

    // Reset only user-dependent stores. Public playback survives session changes.
    useLikeStore.setState({ likedIds: new Set(), loaded: false });
    useAlbumLikeStore.setState({ likedAlbumIds: new Set(), loaded: false });
  },

  isAuthenticated: () => get().accessToken !== null,
}));

// Check on storage notification and at private request/response boundaries;
// suspended tabs may receive the browser's storage event after resuming work.
function synchronizePilotSession(): void {
  const next = readPilotSession();
  if (
    next?.id === pilotSession?.id &&
    next?.accessToken === pilotSession?.accessToken &&
    next?.refreshToken === pilotSession?.refreshToken &&
    next?.user.role === pilotSession?.user.role &&
    next?.user.nickname === pilotSession?.user.nickname
  )
    return;
  if (next?.id !== pilotSession?.id || next?.user.role !== pilotSession?.user.role) {
    advanceSessionGeneration();
    useLikeStore.setState({ likedIds: new Set(), loaded: false });
  }
  pilotSession = next;
  useAuthStore.setState({
    user: next?.user ?? null,
    accessToken: next?.accessToken ?? null,
    role: next?.user.role ?? 'GUEST',
  });
}

if (isPilotMode && typeof window !== 'undefined') {
  window.addEventListener('storage', (event) => {
    if (isPilotSessionStorageKey(event.key)) synchronizePilotSession();
  });
}
