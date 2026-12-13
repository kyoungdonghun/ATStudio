import { fireEvent, screen } from '@testing-library/react';

export const trialSignupPolicies = {
  terms: { version: 'v1@terms', text: '이용약관 시험 본문' },
  privacy: { version: 'v1@privacy', text: '수집·이용 시험 본문' },
  marketing: { version: 'v1@marketing', text: '마케팅 시험 본문' },
};

export function acceptRequiredSignupTerms() {
  const trial = import.meta.env.VITE_APP_MODE === 'b2-test';
  if (trial) fireEvent.click(screen.getByRole('checkbox', { name: '만 14세 이상입니다 (필수)' }));
  fireEvent.click(screen.getByRole('checkbox', { name: '이용약관 동의 (필수)' }));
  fireEvent.click(
    screen.getByRole('checkbox', {
      name: trial ? '개인정보 수집·이용 동의 (필수)' : '개인정보 처리방침 동의 (필수)',
    }),
  );
}
