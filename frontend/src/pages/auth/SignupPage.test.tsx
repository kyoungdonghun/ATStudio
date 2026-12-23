import { acceptRequiredSignupTerms, trialSignupPolicies } from '@/test/signupFixture';
import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import SignupPage from '@/pages/auth/SignupPage';
import {
  checkEmailAvailability,
  checkNicknameAvailability,
  checkPhoneAvailability,
  register,
  type PublicCapabilitiesResponse,
} from '@/api/auth';

const mode = vi.hoisted(() => ({ storefront: false, pcTest: false, pcNotice: 'PC TEST' }));
vi.mock('@/config/storefront', () => mode);
vi.mock('@/salesRelease/pcTest', () => mode);

const authState = {
  isAuthenticated: () => false,
};

const usePublicCapabilitiesMock = vi.fn();

vi.mock('@/store/authStore', () => ({
  useAuthStore: (selector: (state: typeof authState) => unknown) => selector(authState),
}));

vi.mock('@/api/auth', () => ({
  register: vi.fn(),
  checkEmailAvailability: vi.fn(),
  checkNicknameAvailability: vi.fn(),
  checkPhoneAvailability: vi.fn(),
}));

vi.mock('@/hooks/usePublicCapabilities', () => ({
  usePublicCapabilities: () => usePublicCapabilitiesMock(),
}));

function buildCapabilities(
  overrides: Partial<PublicCapabilitiesResponse> = {},
): PublicCapabilitiesResponse {
  return {
    passwordLoginEnabled: true,
    emailVerification: {
      enabled: true,
      deliveryMode: 'REMOTE_SMTP',
    },
    passwordReset: {
      enabled: true,
      deliveryMode: 'REMOTE_SMTP',
    },
    socialLogin: {
      google: {
        enabled: false,
        clientId: null,
        redirectUri: null,
      },
      kakao: {
        enabled: false,
        clientId: null,
        redirectUri: null,
      },
      naver: {
        enabled: false,
        clientId: null,
        redirectUri: null,
      },
    },
    testUsersEnabled: false,
    ...overrides,
  };
}

function renderPage() {
  return render(
    <MemoryRouter>
      <SignupPage />
    </MemoryRouter>,
  );
}

describe('SignupPage', () => {
  beforeEach(() => {
    mode.storefront = false;
    mode.pcTest = false;
    vi.clearAllMocks();
    authState.isAuthenticated = () => false;
    usePublicCapabilitiesMock.mockReset();
    usePublicCapabilitiesMock.mockReturnValue({
      capabilities: buildCapabilities(
        import.meta.env.VITE_APP_MODE === 'b2-test' ? { signupPolicies: trialSignupPolicies } : {},
      ),
      loading: false,
      error: '',
    });
    vi.mocked(checkEmailAvailability).mockResolvedValue({ available: true });
    vi.mocked(checkNicknameAvailability).mockResolvedValue({ available: true });
    vi.mocked(checkPhoneAvailability).mockResolvedValue({ available: true });
    vi.mocked(register).mockResolvedValue({
      id: 1,
      nickname: 'tester',
      email: 'tester@example.com',
      job: 'EDITOR',
      userType: 'INDIVIDUAL',
      isVerified: false,
      createdAt: '2026-04-18T00:00:00',
    });
  });

  it.each(['storefront', 'pcTest'] as const)('requires adult confirmation for %s', async (key) => {
    mode[key] = true;
    usePublicCapabilitiesMock.mockReturnValue({
      capabilities: buildCapabilities({ signupPolicies: trialSignupPolicies }),
      loading: false,
      error: '',
    });
    const { container } = renderPage();
    const adult = screen.getByRole('checkbox', { name: /만 19세 이상/ });
    expect(adult).not.toBeChecked();
    const fill = (label: string, value: string) =>
      fireEvent.change(screen.getByLabelText(label), { target: { value } });
    if (mode.storefront) {
      fill('닉네임', 'Buyer14');
      fill('연락처', '010-0000-0014');
      fill('직업', 'EDITOR');
    }
    fill('이메일', 'buyer@example.invalid');
    fill('비밀번호', 'password123');
    fill('비밀번호 확인', 'password123');
    fireEvent.click(screen.getByRole('checkbox', { name: '이용약관 동의 (필수)' }));
    fireEvent.click(screen.getByRole('checkbox', { name: '개인정보 수집·이용 동의 (필수)' }));
    const form = container.querySelector('form')!;
    fireEvent.submit(form);
    expect(screen.getByRole('alert')).toHaveTextContent('만 19세 이상인지 확인해 주세요.');
    expect(register).not.toHaveBeenCalled();
    fireEvent.click(adult);
    fireEvent.submit(form);
    await waitFor(() => expect(register).toHaveBeenCalledTimes(1));
    const [body] = vi.mocked(register).mock.calls[0];
    expect(body.adultConfirmed).toBe(true);
    expect(body).not.toHaveProperty('ageConfirmed');
  });

  it('previews only versioned consent and discards all checks on a revision', ({
    onTestFinished,
  }) => {
    vi.stubEnv('VITE_APP_MODE', 'sales-candidate');
    onTestFinished(() => {
      vi.unstubAllEnvs();
    });
    const view = renderPage();
    expect(screen.queryByRole('checkbox')).toBeNull();
    const update = (version: string) => {
      const signupPolicies = {
        terms: { version, text: '약관 내용' },
        privacy: { version: '2', text: '개인정보 내용' },
        marketing: { version: '3', text: '광고 안내' },
      };
      usePublicCapabilitiesMock.mockReturnValue({
        capabilities: buildCapabilities({ signupPolicies }),
        loading: false,
        error: '',
      });
      view.rerender(
        <MemoryRouter>
          <SignupPage />
        </MemoryRouter>,
      );
    };
    update('1');
    expect(screen.getByRole('checkbox', { name: /만 19세 이상/ })).not.toBeChecked();
    expect(screen.queryByText(/만 14세 이상/)).toBeNull();
    fireEvent.click(screen.getByText(/정식 판매 조건 검토안/));
    expect(screen.getByText(/한국 시각으로 환불 신청/)).toBeVisible();
    expect(screen.getByText(/요금 인상/)).toHaveTextContent('별도로 동의');
    expect(screen.getByText(/해지하면 다음 결제/)).toHaveTextContent('환불은 별도로 신청');
    expect(screen.getByText('약관 내용')).toBeInTheDocument();
    const boxes = screen.getAllByRole('checkbox');
    expect(boxes).toHaveLength(4);
    expect(boxes.filter((box) => box.hasAttribute('required'))).toHaveLength(3);
    boxes.forEach((box) => fireEvent.click(box));
    expect(screen.getByText('개인정보 내용')).toBeInTheDocument();
    expect(screen.queryByRole('textbox')).toBeNull();
    expect(document.querySelector('form, a[href^="/trial/"]')).toBeNull();
    update('1b');
    screen.getAllByRole('checkbox').forEach((box) => expect(box).not.toBeChecked());
    expect(register).not.toHaveBeenCalled();
  });

  it('explains the B2 reset and blocks signup without the policy bundle', ({ onTestFinished }) => {
    vi.stubEnv('VITE_APP_MODE', 'b2-test');
    onTestFinished(() => {
      vi.unstubAllEnvs();
    });
    usePublicCapabilitiesMock.mockReturnValue({
      capabilities: buildCapabilities(),
      loading: false,
      error: '',
    });
    renderPage();
    expect(
      screen.getByText(/탈퇴와 가오픈 종료 중 먼저 도래한 때에 시험 개인정보를 파기합니다/),
    ).toHaveTextContent('정식 오픈 후 다시 가입해 주세요.');
    expect(screen.getByRole('button', { name: '가입하기' })).toBeDisabled();
    expect(screen.getByText(/가입 정책을 불러오지 못했습니다/)).toBeInTheDocument();
    expect(register).not.toHaveBeenCalled();
  });

  it('requires an explicit B2 age declaration, terms and collection only', async ({
    onTestFinished,
  }) => {
    vi.stubEnv('VITE_APP_MODE', 'b2-test');
    onTestFinished(() => {
      vi.unstubAllEnvs();
    });
    const policies = {
      terms: { version: 'v1@terms', text: '이용약관 시험 본문' },
      privacy: { version: 'v1@privacy', text: '수집·이용 시험 본문' },
      marketing: { version: 'v1@marketing', text: '마케팅 시험 본문' },
    };
    usePublicCapabilitiesMock.mockReturnValue({
      capabilities: buildCapabilities({ signupPolicies: policies }),
      loading: false,
      error: '',
    });
    renderPage();
    const age = screen.getByRole('checkbox', { name: '만 14세 이상입니다 (필수)' });
    const terms = screen.getByRole('checkbox', { name: '이용약관 동의 (필수)' });
    const privacy = screen.getByRole('checkbox', { name: '개인정보 수집·이용 동의 (필수)' });
    const marketing = screen.getByRole('checkbox', { name: '마케팅 정보 수신 동의 (선택)' });
    for (const checkbox of [age, terms, privacy]) {
      expect(checkbox).not.toBeChecked();
      expect(checkbox).toBeRequired();
    }
    expect(marketing).not.toBeRequired();
    expect(marketing).not.toBeChecked();
    fireEvent.click(screen.getByText('개인정보 수집·이용 동의 원문 (v1)'));
    expect(screen.getByText(policies.privacy.text)).toBeVisible();
    expect(screen.queryByText(/개인정보 처리방침 원문/)).not.toBeInTheDocument();
    for (const [label, value] of [
      ['닉네임', 'tester_01'],
      ['이메일', 'age@example.invalid'],
      ['비밀번호', 'sample-password'],
      ['비밀번호 확인', 'sample-password'],
      ['연락처', '010-1234-5678'],
      ['직업', 'EDITOR'],
    ]) {
      fireEvent.change(screen.getByLabelText(label), { target: { value } });
    }
    const submit = screen.getByRole('button', { name: '가입하기' });
    fireEvent.click(submit);
    expect(screen.getByRole('alert')).toHaveTextContent('만 14세 이상인지 확인해 주세요.');
    fireEvent.click(age);
    fireEvent.click(submit);
    expect(screen.getByRole('alert')).toHaveTextContent('이용약관에 동의해주세요.');
    fireEvent.click(terms);
    fireEvent.click(submit);
    expect(screen.getByRole('alert')).toHaveTextContent('개인정보 수집·이용에 동의해 주세요.');
    fireEvent.click(privacy);
    fireEvent.click(age);
    fireEvent.click(submit);
    expect(checkEmailAvailability).not.toHaveBeenCalled();
    expect(checkPhoneAvailability).not.toHaveBeenCalled();
    expect(checkNicknameAvailability).not.toHaveBeenCalled();
    expect(register).not.toHaveBeenCalled();
    fireEvent.click(age);
    fireEvent.click(submit);
    await waitFor(() => expect(register).toHaveBeenCalledOnce());
    const submitted = vi.mocked(register).mock.calls[0][0];
    expect(submitted).toMatchObject({
      ageConfirmed: true,
      termsAgreed: true,
      termsVersion: policies.terms.version,
      privacyAgreed: true,
      privacyVersion: policies.privacy.version,
      marketingAgreed: false,
    });
    expect(submitted).not.toHaveProperty('marketingVersion');
    expect(submitted).not.toHaveProperty('birthDate');
  });

  it('links the B2 disclosures and excludes the extra business phone', async ({
    onTestFinished,
  }) => {
    vi.stubEnv('VITE_APP_MODE', 'b2-test');
    onTestFinished(() => {
      vi.unstubAllEnvs();
    });
    usePublicCapabilitiesMock.mockReturnValue({
      capabilities: buildCapabilities({
        signupPolicies: {
          terms: { version: 'v1@terms', text: '이용약관 시험 본문' },
          privacy: { version: 'v1@privacy', text: '수집·이용 시험 본문' },
          marketing: { version: 'v1@marketing', text: '마케팅 시험 본문' },
        },
      }),
      loading: false,
      error: '',
    });
    renderPage();
    fireEvent.click(screen.getByRole('button', { name: '기업' }));
    expect(screen.queryByLabelText(/회사 연락처/)).not.toBeInTheDocument();
    expect(screen.getByRole('link', { name: '개인정보처리방침' })).toHaveAttribute(
      'href',
      '/trial/privacy',
    );
    expect(screen.getByRole('link', { name: '사업자 정보' })).toHaveAttribute(
      'href',
      '/trial/terms#business',
    );
    for (const [label, value] of [
      ['닉네임', 'sample_02'],
      ['이메일', 'sample@example.invalid'],
      ['비밀번호', 'sample-password'],
      ['비밀번호 확인', 'sample-password'],
      ['연락처', '010-1234-5678'],
      ['회사명 또는 업종', '기업 테스트'],
    ]) {
      fireEvent.change(screen.getByLabelText(label), { target: { value } });
    }
    for (const item of screen.getAllByRole('checkbox')) fireEvent.click(item);
    fireEvent.click(screen.getByRole('button', { name: '가입하기' }));
    await waitFor(() => expect(register).toHaveBeenCalledOnce());
    expect(vi.mocked(register).mock.calls[0][0]).toMatchObject({
      phoneCompany: null,
      userType: 'BUSINESS',
      marketingAgreed: true,
      phonePersonal: '010-1234-5678',
    });
  });

  it('disables signup when email verification mail is unavailable', () => {
    usePublicCapabilitiesMock.mockReturnValue({
      capabilities: buildCapabilities({
        emailVerification: {
          enabled: false,
          deliveryMode: 'UNCONFIGURED',
        },
      }),
      loading: false,
      error: '',
    });

    renderPage();

    expect(
      screen.getByText(
        import.meta.env.VITE_APP_MODE === 'b2-test'
          ? /탈퇴와 가오픈 종료 중/
          : 'AT.M에 가입하고 음악을 시작하세요',
      ),
    ).toBeInTheDocument();
    expect(
      screen.getByText(
        '현재 이 환경에서는 이메일 인증 메일이 비활성화되어 있습니다. 가입 전에 운영자에게 메일 설정을 요청해주세요.',
      ),
    ).toBeInTheDocument();
    expect(screen.getByRole('button', { name: '가입하기' })).toBeDisabled();
    expect(
      screen.queryByText('* 외부 테스트 환경에서는 이메일 인증이 자동으로 건너뛰어집니다.'),
    ).not.toBeInTheDocument();
  });

  it('exposes the current member type as a selected control', () => {
    renderPage();

    expect(screen.getByRole('group', { name: '회원 유형' })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: '개인' })).toHaveAttribute('aria-pressed', 'true');
    fireEvent.click(screen.getByRole('button', { name: '기업' }));
    expect(screen.getByRole('button', { name: '기업' })).toHaveAttribute('aria-pressed', 'true');
  });

  it('renders no signup form when capability discovery fails and supports explicit retry', () => {
    const retry = vi.fn();
    usePublicCapabilitiesMock.mockReturnValue({
      capabilities: null,
      loading: false,
      error: '로그인 환경 설정을 불러오지 못했습니다.',
      retry,
      status: 'error',
    });

    renderPage();

    expect(screen.queryByLabelText('이메일')).not.toBeInTheDocument();
    expect(screen.queryByRole('button', { name: '가입하기' })).not.toBeInTheDocument();
    fireEvent.click(screen.getByRole('button', { name: '다시 시도' }));
    expect(retry).toHaveBeenCalledTimes(1);
  });

  it('shows local mail guidance instead of the old auto-skip claim', () => {
    usePublicCapabilitiesMock.mockReturnValue({
      capabilities: buildCapabilities({
        ...(import.meta.env.VITE_APP_MODE === 'b2-test'
          ? { signupPolicies: trialSignupPolicies }
          : {}),
        emailVerification: {
          enabled: true,
          deliveryMode: 'LOCAL_SMTP',
        },
      }),
      loading: false,
      error: '',
    });

    renderPage();

    expect(
      screen.getByText(
        '현재 이 환경에서는 로컬 메일 수신 환경(MailHog 등)에서만 인증 링크를 확인할 수 있습니다.',
      ),
    ).toBeInTheDocument();
    expect(screen.getByRole('button', { name: '가입하기' })).toBeEnabled();
    expect(
      screen.queryByText('* 외부 테스트 환경에서는 이메일 인증이 자동으로 건너뛰어집니다.'),
    ).not.toBeInTheDocument();
  });
  it('disables signup when the server turns off password login entirely', () => {
    usePublicCapabilitiesMock.mockReturnValue({
      capabilities: buildCapabilities({
        passwordLoginEnabled: false,
        emailVerification: {
          enabled: false,
          deliveryMode: 'REMOTE_SMTP',
        },
      }),
      loading: false,
      error: '',
    });

    renderPage();

    expect(
      screen.getByText(
        '현재 이 환경에서는 이메일 로그인과 회원가입이 비활성화되어 있습니다. 운영자에게 소셜 로그인 또는 테스트 계정을 확인해주세요.',
      ),
    ).toBeInTheDocument();
    expect(screen.getByRole('button', { name: '가입하기' })).toBeDisabled();
  });

  it('blocks submit when the phone number is already registered', async () => {
    vi.mocked(checkPhoneAvailability).mockResolvedValue({ available: false });

    renderPage();

    fireEvent.change(screen.getByLabelText('닉네임'), { target: { value: 'tester_01' } });
    fireEvent.change(screen.getByLabelText('이메일'), { target: { value: 'tester@example.com' } });
    fireEvent.change(screen.getByLabelText('비밀번호'), { target: { value: 'password123' } });
    fireEvent.change(screen.getByLabelText('비밀번호 확인'), {
      target: { value: 'password123' },
    });
    fireEvent.change(screen.getByLabelText('연락처'), {
      target: { value: '010-1234-5678' },
    });
    fireEvent.change(screen.getByLabelText('직업'), { target: { value: 'EDITOR' } });
    acceptRequiredSignupTerms();
    fireEvent.click(screen.getByRole('button', { name: '가입하기' }));

    await waitFor(() => {
      expect(checkPhoneAvailability).toHaveBeenCalledWith('010-1234-5678');
    });
    expect(screen.getByText('이미 등록된 전화번호입니다.')).toBeInTheDocument();
    expect(register).not.toHaveBeenCalled();
  });

  it('requires separate terms and privacy consent and submits the approved consent contract', async () => {
    const policies = {
      terms: { version: 'v1@terms', text: '이용약관 시험 본문' },
      privacy: { version: 'v1@privacy', text: '개인정보 시험 본문' },
      marketing: { version: 'v1@marketing', text: '마케팅 시험 본문' },
    };
    usePublicCapabilitiesMock.mockReturnValue({
      capabilities: buildCapabilities({ signupPolicies: policies }),
      loading: false,
      error: '',
    });

    renderPage();
    const trial = import.meta.env.VITE_APP_MODE === 'b2-test';
    if (trial) fireEvent.click(screen.getByRole('checkbox', { name: '만 14세 이상입니다 (필수)' }));
    fireEvent.click(screen.getByText('이용약관 원문 (v1)'));
    expect(screen.getByText(policies.terms.text)).toBeVisible();

    const terms = screen.getByRole('checkbox', { name: '이용약관 동의 (필수)' });
    const privacy = screen.getByRole('checkbox', {
      name: trial ? '개인정보 수집·이용 동의 (필수)' : '개인정보 처리방침 동의 (필수)',
    });
    const marketing = screen.getByRole('checkbox', { name: '마케팅 정보 수신 동의 (선택)' });
    expect(terms).toBeRequired();
    expect(privacy).toBeRequired();
    expect(marketing).not.toBeRequired();

    fireEvent.change(screen.getByLabelText('닉네임'), { target: { value: 'tester_01' } });
    fireEvent.change(screen.getByLabelText('이메일'), { target: { value: 'tester@example.com' } });
    fireEvent.change(screen.getByLabelText('비밀번호'), { target: { value: 'password123' } });
    fireEvent.change(screen.getByLabelText('비밀번호 확인'), {
      target: { value: 'password123' },
    });
    fireEvent.change(screen.getByLabelText('연락처'), {
      target: { value: '010-1234-5678' },
    });
    fireEvent.change(screen.getByLabelText('직업'), { target: { value: 'EDITOR' } });

    fireEvent.click(screen.getByRole('button', { name: '가입하기' }));
    expect(screen.getByText('이용약관에 동의해주세요.')).toBeInTheDocument();
    expect(register).not.toHaveBeenCalled();

    fireEvent.click(terms);
    fireEvent.click(screen.getByRole('button', { name: '가입하기' }));
    expect(
      screen.getByText(
        trial ? '개인정보 수집·이용에 동의해 주세요.' : '개인정보 처리방침에 동의해주세요.',
      ),
    ).toBeInTheDocument();
    expect(register).not.toHaveBeenCalled();

    fireEvent.click(privacy);
    fireEvent.click(marketing);
    fireEvent.click(screen.getByRole('button', { name: '가입하기' }));

    await waitFor(() =>
      expect(register).toHaveBeenCalledWith({
        nickname: 'tester_01',
        email: 'tester@example.com',
        password: 'password123',
        phonePersonal: '010-1234-5678',
        phoneCompany: null,
        job: 'EDITOR',
        companyName: undefined,
        userType: 'INDIVIDUAL',
        ...(trial ? { ageConfirmed: true } : {}),
        termsVersion: policies.terms.version,
        privacyVersion: policies.privacy.version,
        marketingVersion: policies.marketing.version,
        termsAgreed: true,
        privacyAgreed: true,
        marketingAgreed: true,
      }),
    );
  });

  it('normalizes nickname edge whitespace while preserving an internal space', async () => {
    renderPage();

    fireEvent.change(screen.getByLabelText('닉네임'), { target: { value: '  한글 닉네임  ' } });
    fireEvent.change(screen.getByLabelText('이메일'), { target: { value: 'tester@example.com' } });
    fireEvent.change(screen.getByLabelText('비밀번호'), { target: { value: 'password123' } });
    fireEvent.change(screen.getByLabelText('비밀번호 확인'), {
      target: { value: 'password123' },
    });
    fireEvent.change(screen.getByLabelText('연락처'), {
      target: { value: '010-1234-5678' },
    });
    fireEvent.change(screen.getByLabelText('직업'), { target: { value: 'EDITOR' } });
    acceptRequiredSignupTerms();
    fireEvent.click(screen.getByRole('button', { name: '가입하기' }));

    await waitFor(() => {
      expect(checkNicknameAvailability).toHaveBeenCalledWith('한글 닉네임');
      expect(register).toHaveBeenCalledWith(expect.objectContaining({ nickname: '한글 닉네임' }));
    });
  });
});
