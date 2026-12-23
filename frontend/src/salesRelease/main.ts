import { readPhase } from './hold';
import { Restricted } from './restricted';
import { createRoot } from 'react-dom/client';
import { createElement } from 'react';
import { localClient } from './requests';

declare const __SALES_RELEASE_ID__: string;
const id = __SALES_RELEASE_ID__;
void readPhase(id).then((phase) => {
  if (
    phase === 'RESTRICTED' &&
    ['http://localhost:18084', 'http://127.0.0.1:18084'].includes(location.origin)
  ) {
    const root = createRoot(document.querySelector('main')!);
    document.title = 'AT.M · 제한 시험';
    const client = localClient(id, () =>
      root.render('실행본 또는 허용 범위가 변경되었습니다. 새로고침하세요.'),
    );
    root.render(createElement(Restricted, { client }));
    return;
  }
  const status = document.getElementById('status');
  if (status)
    status.textContent = phase === 'HOLD' ? '점검 상태 확인 완료' : '서비스 상태 확인 지연';
});
