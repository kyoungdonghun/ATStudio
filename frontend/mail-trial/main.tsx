import { useState, type FormEvent } from 'react';
import { createRoot } from 'react-dom/client';
import { BrowserRouter, Route, Routes } from 'react-router-dom';
import { login } from '@/api/auth';
import { getLoginErrorMessage } from '@/api/authError';
import EmailVerifyPage from '@/pages/auth/EmailVerifyPage';
import PasswordResetPage from '@/pages/auth/PasswordResetPage';
import '@/styles/tokens.css';

export function TestLogin() {
  const [result, setResult] = useState('');
  const [busy, setBusy] = useState(false);
  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (busy) return;
    const form = event.currentTarget;
    const data = new FormData(form);
    setBusy(true);
    try {
      const response = await login({
        email: String(data.get('email')).trim(),
        password: String(data.get('password')),
      });
      setResult(
        response.accessToken && response.refreshToken
          ? '시험 계정 로그인 성공'
          : '로그인 응답 오류',
      );
    } catch (error) {
      setResult(getLoginErrorMessage(error));
    } finally {
      form.reset();
      setBusy(false);
    }
  }
  return (
    <form onSubmit={submit}>
      <h1>시험 계정 로그인 확인</h1>
      <label>
        이메일 <input type="email" name="email" required autoComplete="off" />
      </label>
      <label>
        비밀번호 <input type="password" name="password" required autoComplete="off" />
      </label>
      <button disabled={busy}>로그인 확인</button>
      <p role="status">{result}</p>
    </form>
  );
}

createRoot(document.getElementById('root')!).render(
  <BrowserRouter basename="/_mail-trial">
    <Routes>
      <Route path="/email-verify" element={<EmailVerifyPage />} />
      <Route path="/password-reset" element={<PasswordResetPage />} />
      <Route path="/login" element={<TestLogin />} />
    </Routes>
  </BrowserRouter>,
);
