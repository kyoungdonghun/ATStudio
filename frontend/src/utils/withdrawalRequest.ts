import type { QuestionDetail } from '@/api/questions';

export const withdrawalRequest = {
  title: '회원 탈퇴 요청',
  content: '회원 탈퇴를 요청합니다. 미사용 기간과 환불 가능 여부를 확인한 뒤 처리해 주세요.',
  category: 'PRIVACY_DELETION',
  isPublic: false,
} as const;

export function pendingWithdrawal(ticket: QuestionDetail) {
  return (
    ticket.category === withdrawalRequest.category &&
    ticket.title === withdrawalRequest.title &&
    ticket.content === withdrawalRequest.content &&
    ticket.isPublic === false &&
    (ticket.status === 'OPEN' || ticket.status === 'IN_PROGRESS')
  );
}
