import { storefront, release, localOrigin } from '../config/storefront';
import { checkPolicy } from './journey';
declare const __SALES_RELEASE_ID__: string;
async function start() {
  if (!storefront || __SALES_RELEASE_ID__ !== release || location.origin !== localOrigin)
    throw Error();
  const marker = 'STOREFRONT ' + release;
  const response = await fetch('/api/utils/public-capabilities', {
    headers: { 'X-ATStudio-App-Mode': marker },
    mode: 'same-origin',
    redirect: 'error',
    credentials: 'omit',
    cache: 'no-store',
    referrerPolicy: 'no-referrer',
    signal: AbortSignal.timeout(5000),
  });
  if (
    response.status !== 200 ||
    response.headers.get('X-ATStudio-Sales-Mode') !== marker ||
    response.headers.get('content-type')?.split(';')[0] !== 'application/json'
  )
    throw Error();
  checkPolicy(await response.json(), release === 'ats-local-15r-20261220' ? undefined : release);
  await import('../main');
}
void start().catch(() => {
  document.getElementById('root')!.textContent = '판매 시험 환경을 확인할 수 없습니다.';
});
