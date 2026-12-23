import type { SubscriptionPlan } from '@/api/subscriptions';

export const previewRightsVersion = 'candidate-rights-20261219';

// The preview does not create a quote. Keep the six draft scopes in sync with SalesOrderEvidence.scope.
export function planScope(plan: SubscriptionPlan) {
  switch (plan.name) {
    case 'STANDARD':
      return plan.userType === 'BUSINESS'
        ? '자사 채널 일반 영상만 허용 (고객 납품 및 광고 제외)'
        : '개인 채널 일반 영상';
    case 'DELUXE':
      return '프리랜서·소기업 작업 및 고객 납품 콘텐츠';
    case 'PREMIUM':
      return plan.userType === 'BUSINESS'
        ? '기업·브랜드·광고 콘텐츠'
        : '개인 채널 콘텐츠 (고객 광고 제외)';
    default:
      return null;
  }
}

export const purchaseConfirmations = [
  '나는 음원의 소유권이 아니라 선택한 범위의 비독점 이용권을 구매합니다.',
  '라이선스 기간 중 적법하게 게시한 기존 콘텐츠는 종료 후에도 유지할 수 있으나, 종료 후 신규 콘텐츠에는 사용할 수 없습니다.',
  '음원 원본 재판매·재배포, 제3자 재허락, Content ID 재등록 및 AI 학습·데이터셋 이용은 금지됩니다.',
  '음원 미리듣기와 상품조건을 확인했으며, 음원 파일 다운로드 등 디지털콘텐츠의 제공이 개시된 이후에는 관련 법령에 따라 청약철회가 제한될 수 있음을 확인합니다.',
  '정기구독 상품의 결제금액, 결제주기, 다음 결제일과 해지방법을 확인했습니다.',
];

export const renewalConsent = '표시된 결제 주기와 금액에 따른 정기결제 및 자동갱신에 동의합니다.';
export const cancellationMethod = '내 구독 → 구독 취소 → 취소 확정';

export const downloadHoldNotice =
  '표시된 다운로드 한도와 관계없이 현재 원본 다운로드·재다운로드는 중단되어 있습니다.';

export const renewalTermsNotice =
  '자동갱신을 해지하면 다음 결제가 중단됩니다. 이미 결제한 기간의 마지막 날까지 이용할 수 있으며 환불은 별도로 신청해야 합니다. 요금 인상이나 무료에서 유료로 변경할 때는 별도로 동의해야 변경된 요금으로 갱신됩니다.';

export const renewalRetryNotice =
  '갱신 결제 실패가 확인된 경우에만 원래 결제 예정일에서 3일 뒤(D+3)까지 첫 시도 포함 최대 3회 결제를 시도합니다. 결과가 불확실하면 다시 청구하지 않고 기존 주문을 확인합니다. 해지하면 이후 재시도를 중단합니다. 재시도 기간에는 이용 기간이 연장되지 않으며, 만료 후 갱신되면 실제 승인일부터 다시 이용할 수 있습니다.';

export const expiryNotice =
  '마지막 유료 이용일이 지나면 유예 없이 신규 사용과 원본 다운로드·재다운로드는 중단됩니다. 정상 만료 전 이용 기간 안에 적법하게 제작하고 처음 게시한 영상은 원래 허용된 범위에서 유지할 수 있습니다. 만료 후 채널 화이트리스트는 유지되지 않습니다. 미공개 영상의 첫 게시, 실질적 재편집·재업로드, 다른 채널이나 프로젝트에서의 사용에는 새 이용권이 필요합니다.';

export const fullRefundNotice =
  '이용권 자체가 전액 환불되면 해당 이용권은 종료됩니다. 약관 제21조 제9항에 따라 해당 파일을 삭제하고 기존 영상은 게시를 중단하거나 음원을 교체하거나 별도로 합의해 주세요. 부분 환불은 별도 권리 정정 결과를 확인해 주세요. 중복 청구액 반환은 정상 구매에 영향을 주지 않습니다.';

export const annualRefundNotice =
  '연간 결제액의 월 환산액은 가격 비교용입니다. 일반 연간 중도해지 시 한국 시각으로 환불 신청을 접수한 날까지 온전히 지난 개월 수에 구매 당시 월 정상가를 곱해 실결제액에서 뺍니다. 갱신 결제가 늦게 승인돼도 개월 수는 원래 갱신일부터 계산합니다. 한 달 미만의 나머지 일수는 공제하지 않습니다. 별도 구매해 사용한 부가서비스 금액과 이미 환급한 금액도 한 번씩 빼며 최저 환급액은 0원입니다. 신청 후 추가 이용이나 해당 기간 중 상향 변경이 있으면 별도로 검토합니다.';
