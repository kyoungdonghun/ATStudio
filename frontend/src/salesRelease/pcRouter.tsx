import { createBrowserRouter, Navigate } from 'react-router-dom';
import LoginPage from '@/pages/auth/LoginPage';
import SignupPage from '@/pages/auth/SignupPage';
import EmailVerifyPage from '@/pages/auth/EmailVerifyPage';
import { Checkout, Home } from './PcPages';

export const router = createBrowserRouter([
  { path: '/', element: <Home /> },
  { path: '/login', element: <LoginPage /> },
  { path: '/signup', element: <SignupPage /> },
  { path: '/email-verify', element: <EmailVerifyPage /> },
  ...['', '/success', '/fail'].map((suffix) => ({
    path: '/subscriptions/checkout' + suffix,
    element: <Checkout key={suffix} />,
  })),
  { path: '*', element: <Navigate to="/" replace /> },
]);
