import { storefront, localOrigin, isLocalReturn } from '../config/storefront';
export async function loadTossPaymentsSdk() {
  return (key: string) => ({
    payment: ({ customerKey }: { customerKey: string }) => ({
      async requestBillingAuth({
        successUrl,
        failUrl,
        method,
      }: {
        successUrl: string;
        failUrl: string;
        method: string;
      }) {
        const success = new URL(successUrl),
          fail = new URL(failUrl);
        if (
          !storefront ||
          location.origin !== localOrigin ||
          key !== 'test_ck_local_inert' ||
          typeof customerKey !== 'string' ||
          !customerKey.trim() ||
          method !== 'CARD' ||
          success.origin !== localOrigin ||
          fail.origin !== localOrigin ||
          success.pathname !== '/subscriptions/checkout/success' ||
          fail.pathname !== '/subscriptions/checkout/fail' ||
          success.username ||
          success.password ||
          success.hash ||
          fail.username ||
          fail.password ||
          fail.hash ||
          success.search !== fail.search ||
          !isLocalReturn(success.searchParams, false)
        )
          throw Error('로컬 주문 조건을 확인하세요.');
        success.searchParams.set('authKey', 'mock-journey-14');
        success.searchParams.set('customerKey', customerKey);
        location.replace(success.href);
      },
    }),
  });
}
