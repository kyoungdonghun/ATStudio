import { readPhase } from './hold';

declare const __SALES_RELEASE_ID__: string;
const id = __SALES_RELEASE_ID__;
const mount = document.getElementById('root')!;
async function start() {
  if (
    !['http://localhost:18084', 'http://127.0.0.1:18084'].includes(location.origin) ||
    (await readPhase(id, true)) !== 'INTEGRATED'
  ) {
    throw Error();
  }
  if (location.pathname === '/sales-lab') {
    const [{ createRoot }, { createElement }, { Restricted }, { localClient }] = await Promise.all([
      import('react-dom/client'),
      import('react'),
      import('./restricted'),
      import('./requests'),
    ]);
    const root = createRoot(mount);
    const client = localClient(id, () => root.render('시험 세션이 종료되었습니다.'), true);
    root.render(createElement(Restricted, { client }));
    return;
  }
  await import('../main');
}
void start().catch(() => {
  mount.textContent = '판매 시험 환경을 확인할 수 없습니다.';
});
