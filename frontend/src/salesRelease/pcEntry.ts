import { bootstrapPc } from './pcTest';

void bootstrapPc()
  .then(() => import('../main'))
  .catch(() => {
    history.replaceState(null, '', '/');
    document.getElementById('root')!.textContent =
      '지정된 PC 시험 환경과 가입 안내를 확인할 수 없습니다.';
  });
