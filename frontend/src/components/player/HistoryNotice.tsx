import { isPilotMode } from '@/config/pilotMode';

export default function HistoryNotice({
  status,
  retry,
}: {
  status: 'loading' | 'ready' | 'error';
  retry: () => void;
}) {
  return (
    <>
      {!isPilotMode && (
        <p>
          재생 기록은 이 브라우저에 저장됩니다. 같은 브라우저를 쓰는 다른 계정도 기록을 보고 삭제할
          수 있습니다.
        </p>
      )}
      {status === 'loading' && <p role="status">재생 기록을 확인하고 있습니다.</p>}
      {status === 'error' && (
        <div role="alert">
          재생 가능한 곡을 확인하지 못했습니다. 저장된 기록은 유지됩니다.{' '}
          <button type="button" onClick={retry}>
            다시 확인
          </button>
        </div>
      )}
    </>
  );
}
