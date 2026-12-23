import { isB2TestMode, isSalesCandidate } from '@/config/appMode';
import type { WhitelistChannelStatus } from '@/types';

export const TRIAL_CHANNEL_NOTICE =
  '가오픈 중에는 채널 ID와 영상 주소를 내부에서만 확인합니다. 외부 Content ID 업체에 보내거나 등록하지 않습니다.';

const labels: Record<WhitelistChannelStatus, string> = {
  DRAFT: '저장됨',
  PENDING: '등록 요청',
  EXPORTED: '외부 처리 중',
  REGISTERED: '등록 완료',
  REVISION_REQUESTED: '수정 요청',
  REJECTED: '반려',
  CANCELLED: '해제 완료',
  REMOVAL_REQUESTED: '해제 요청',
};

const trialLabels: Record<WhitelistChannelStatus, string> = {
  ...labels,
  PENDING: '내부 확인 요청',
  EXPORTED: '내부 검토용 CSV 생성',
  REGISTERED: '내부 확인 완료',
};

export function channelStatus(status: WhitelistChannelStatus): string {
  if (isSalesCandidate()) {
    if (status === 'EXPORTED') return 'CSV 생성';
    if (status === 'REGISTERED' || status === 'CANCELLED') return `${labels[status]} (내부 기록)`;
  }
  return (isB2TestMode() ? trialLabels : labels)[status];
}
