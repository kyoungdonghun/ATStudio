import { storefront } from '@/config/storefront';
import { isPilotMode } from '@/config/pilotMode';
/** Build-time presentation mode. Backend policy must be enabled separately. */
export const isListeningMode = import.meta.env.VITE_APP_MODE === 'listening' || isPilotMode;

export function isB2TestMode(): boolean {
  return import.meta.env.VITE_APP_MODE === 'b2-test';
}

export function isIntegratedSales(): boolean {
  return import.meta.env.VITE_APP_MODE === 'sales-integrated';
}

export function isReadOnlyCandidate(): boolean {
  return import.meta.env.VITE_APP_MODE === 'sales-candidate';
}

export function isSalesCandidate(): boolean {
  return isReadOnlyCandidate() || isIntegratedSales();
}

// Neither rehearsal can opt out. Ordinary builds can pause downloads without changing payment mode.
export function audioDownloadsPaused(): boolean {
  return (
    isB2TestMode() ||
    (isSalesCandidate() && !storefront) ||
    import.meta.env.VITE_AUDIO_DOWNLOADS_PAUSED === 'true'
  );
}

export const PILOT_GRANT_NOTICE =
  '지인 시험 이용권은 자동 갱신되지 않습니다. 만료 후 새 구독을 신청할 수 있습니다.';

export const B2_LICENSE_NOTICE =
  '가오픈 체험용 라이선스입니다. 정식 판매용 라이선스로 전환되지 않습니다.';

export const B2_RETENTION_NOTICE =
  '탈퇴와 가오픈 종료 중 먼저 도래한 때에 시험 개인정보를 파기합니다. 별도 보존 근거가 있는 기록만 분리 보관합니다. 정식 오픈 후 다시 가입해 주세요.';

export const B2_USAGE_NOTICE =
  '가오픈 음원은 시험 제작과 내부 확인에만 사용할 수 있습니다. 외부 게시·납품·광고에는 정식 이용권이 필요합니다.';

export function isListeningOperatorPath(pathname: string): boolean {
  return pathname === '/login' || pathname === '/admin' || pathname.startsWith('/admin/');
}

export function isListeningVisitor(method?: string, url?: string): boolean {
  if (isPilotMode) {
    const path = url?.split('?')[0] ?? '';
    const verb = method?.toLowerCase();
    if (
      verb === 'get' &&
      /^\/(?:tracks(?:\/[1-9]\d*(?:\/stream)?)?|tags(?:\/available)?)$/.test(path)
    )
      return true;
    if (verb === 'post' && path === '/tracks/batch') return true;
    if (
      (verb === 'get' && /^\/(?:likes|playlists(?:\/(?:capacity|[1-9]\d*))?)$/.test(path)) ||
      ((verb === 'post' || verb === 'delete') && /^\/likes\/[1-9]\d*$/.test(path)) ||
      (verb === 'post' && /^\/playlists(?:\/[1-9]\d*\/tracks)?$/.test(path)) ||
      (verb === 'put' && /^\/playlists\/[1-9]\d*(?:\/tracks)?$/.test(path)) ||
      (verb === 'delete' && /^\/playlists\/[1-9]\d*(?:\/tracks\/[1-9]\d*)?$/.test(path))
    )
      return false;
    if (
      verb === 'get' &&
      /^\/(tracks\/[1-9]\d*\/download|licenses\/(me|[1-9]\d*)|downloads\/history|utils\/download-count|users\/me)$/.test(
        path,
      )
    )
      return false;
    if (verb === 'post' && path === '/auth/logout') return false;
  }
  return isListeningMode && !isListeningOperatorPath(window.location.pathname);
}
