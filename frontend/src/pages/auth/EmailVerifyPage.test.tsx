import { fireEvent, render, screen } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import EmailVerifyPage from '@/pages/auth/EmailVerifyPage';

const resendMock = vi.fn();
const verifyEmailMock = vi.fn();

vi.mock('@/api/auth', () => ({
  resendVerification: (...args: unknown[]) => resendMock(...args),
  verifyEmail: (...args: unknown[]) => verifyEmailMock(...args),
}));

describe('EmailVerifyPage', () => {
  beforeEach(() => {
    verifyEmailMock.mockReset();
  });

  it('hides an unsafe backend message behind the fixed invalid-token mapping', async () => {
    verifyEmailMock.mockRejectedValue({
      response: {
        status: 400,
        data: {
          errorCode: 'INVALID_TOKEN',
          message: 'private provider token diagnostics',
        },
      },
    });

    render(
      <MemoryRouter initialEntries={['/verify-email?token=unsafe-token']}>
        <EmailVerifyPage />
      </MemoryRouter>,
    );

    expect(await screen.findByText('유효하지 않거나 만료된 인증 링크입니다.')).toBeInTheDocument();
    expect(screen.queryByText('private provider token diagnostics')).not.toBeInTheDocument();
  });

  it('accepts a manual resend request and shows neutral guidance', async () => {
    resendMock.mockResolvedValue(undefined);
    render(
      <MemoryRouter>
        <EmailVerifyPage />
      </MemoryRouter>,
    );
    fireEvent.change(screen.getByLabelText('가입한 이메일'), {
      target: { value: 'a@example.invalid' },
    });
    fireEvent.click(screen.getByRole('button', { name: '인증 메일 다시 요청' }));
    expect(resendMock).toHaveBeenCalledWith('a@example.invalid');
    expect(await screen.findByText(/인증 대기 중인 계정이면/)).toBeInTheDocument();
  });

  it('shows deterministic no-token guidance for an unverified password login', () => {
    render(
      <MemoryRouter
        initialEntries={[
          {
            pathname: '/email-verify',
            state: {
              source: 'unverified-login',
              message: 'private account verification diagnostics',
            },
          },
        ]}
      >
        <EmailVerifyPage />
      </MemoryRouter>,
    );

    expect(verifyEmailMock).not.toHaveBeenCalled();
    expect(screen.getByRole('heading', { name: '이메일 인증' })).toBeInTheDocument();
    expect(
      screen.getByText(
        '이메일 인증을 완료한 후 로그인할 수 있습니다. 가입할 때 받은 이메일의 인증 링크를 클릭해주세요.',
      ),
    ).toBeInTheDocument();
    expect(screen.queryByText('private account verification diagnostics')).not.toBeInTheDocument();
  });
});
