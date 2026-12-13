import { useState } from 'react';
import { isB2TestMode } from '@/config/appMode';

export const TRIAL_DOCUMENT_GUIDE =
  '가오픈에서는 시험용 모의 서류만 첨부하세요. 실제 서류와 개인정보는 파일 이름이나 내용에 넣지 마세요.';

export function useTrialDocuments(files: File[], submitting: boolean) {
  const trial = isB2TestMode();
  // Selection updates create a new array, so approval never transfers to a different set.
  const [confirmedFiles, setConfirmedFiles] = useState<File[] | null>(null);
  const confirmed = confirmedFiles === files;
  return {
    trial,
    blocked: trial && !confirmed,
    confirmation: trial && (
      <label>
        <input
          type="checkbox"
          checked={confirmed}
          disabled={files.length === 0 || submitting}
          onChange={(event) => setConfirmedFiles(event.target.checked ? files : null)}
          required
        />{' '}
        첨부한 파일이 실제 개인정보가 없는 모의 서류임을 확인했습니다.
      </label>
    ),
  };
}
