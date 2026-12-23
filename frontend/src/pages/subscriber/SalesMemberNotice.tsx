import { storefront, pricingStorefront } from '@/config/storefront';
import {
  annualRefundNotice,
  fullRefundNotice,
  expiryNotice,
  renewalRetryNotice,
} from '@/utils/purchaseTerms';

export function SalesRightsNotice() {
  if (storefront)
    return <p>합성 음원의 시험용 라이선스입니다. 실제 이용 권한은 부여되지 않습니다.</p>;
  return (
    <div>
      <p>
        현재 원본 다운로드와 재다운로드는 중단되어 있습니다. 다운로드 기록이나 라이선스 코드만으로
        현재 이용 권한을 확인할 수 없습니다.
      </p>
      <p>{expiryNotice}</p>
      <p>{fullRefundNotice}</p>
    </div>
  );
}

export function SalesPricingNotice() {
  return (
    <p>
      변경 요금에 동의하지 않거나 동의를 철회하면 변경 요금으로 갱신되지 않습니다. 현재 요금 변경
      선택은 중단되어 있습니다.
    </p>
  );
}

export function SalesSubscriptionNotice() {
  if (storefront)
    return (
      <section aria-label="모의 구독 안내">
        <p>
          모의 구독은 실제 청구나 정기 갱신이 없습니다.{' '}
          {pricingStorefront
            ? '플랜 변경과 환불 신청은 지원하지 않습니다.'
            : '이 환경에서는 구독 변경·해지·환불을 신청할 수 없습니다.'}
        </p>
        <SalesRightsNotice />
      </section>
    );
  return (
    <section aria-label="정기결제와 이용 기간">
      <h2>갱신과 해지</h2>
      <p>
        자동 갱신을 해지하면 다음 결제가 중단됩니다. 이미 결제한 기간의 마지막 날까지 이용할 수
        있으며 환불은 별도로 신청해야 합니다.
      </p>
      <p>{renewalRetryNotice}</p>
      <SalesPricingNotice />
      <p>{annualRefundNotice}</p>
      <SalesRightsNotice />
    </section>
  );
}
