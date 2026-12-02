// Check the compiled trial UI and its request boundary without network access.
const assert = require('node:assert/strict');
const path = require('node:path');
const { chromium } = require(process.env.PLAYWRIGHT_MODULE || 'playwright');

const origin = 'https://trial.invalid';
const prefix = '/_mail-trial';
const root = path.resolve(__dirname, '../../../build/mail-trial-ui');

async function main() {
  const browser = await chromium.launch({
    ...(process.env.CHROME_PATH && { executablePath: process.env.CHROME_PATH }),
  });
  try {
    const context = await browser.newContext({ serviceWorkers: 'block' });
    await context.addInitScript(() => localStorage.setItem('accessToken', 'pilot-marker'));
    const seen = [];
    const errors = [];
    await context.route('**/*', async route => {
      const req = route.request();
      const url = new URL(req.url());
      try {
        assert.equal(url.origin, origin);
        assert.ok(url.pathname.startsWith(prefix + '/'));
        assert.equal(req.headers().authorization, undefined);
        const uri = url.pathname.slice(prefix.length);
        if (['/email-verify', '/password-reset', '/login'].includes(uri)) {
          return route.fulfill({ path: path.join(root, 'index.html'), contentType: 'text/html' });
        }
        if (/^\/assets\/[\w-]+\.(js|css)$/.test(uri)) {
          return route.fulfill({ path: path.join(root, uri.slice(1)) });
        }
        const key = req.method() + ' ' + uri;
        seen.push(key);
        let data;
        switch (key) {
          case 'GET /api/auth/verify-email':
            assert.equal(url.searchParams.get('token'), 'fixture-one');
            break;
          case 'GET /api/utils/public-capabilities':
            data = { passwordLoginEnabled: true, passwordReset: { enabled: true, deliveryMode: 'NCP_MAIL' } };
            break;
          case 'POST /api/auth/reset-password':
            assert.deepEqual(req.postDataJSON(), { token: 'fixture-two', newPassword: 'new-synthetic-value' });
            break;
          case 'POST /api/auth/login':
            assert.deepEqual(req.postDataJSON(), { email: 'fixture@example.invalid', password: 'new-synthetic-value' });
            data = { accessToken: 'test-token', refreshToken: 'test-refresh' };
            break;
          default:
            throw Error(key);
        }
        return route.fulfill({ json: { data } });
      } catch (error) {
        errors.push(String(error));
        return route.abort();
      }
    });
    const page = await context.newPage();
    page.on('pageerror', err => errors.push(String(err)));
    await page.goto(origin + prefix + '/email-verify?token=fixture-one');
    await page.getByRole('heading', { name: '인증 완료' }).waitFor();
    await page.goto(origin + prefix + '/password-reset?token=fixture-two');
    await page.getByLabel('새 비밀번호', { exact: true }).fill('new-synthetic-value');
    await page.getByLabel('비밀번호 확인', { exact: true }).fill('new-synthetic-value');
    await page.getByRole('button', { name: '비밀번호 변경' }).click();
    await page.getByRole('heading', { name: '비밀번호 변경 완료' }).waitFor();
    await page.getByRole('link', { name: '로그인하러 가기' }).click();
    await page.getByLabel('이메일').fill('fixture@example.invalid');
    await page.getByLabel('비밀번호').fill('new-synthetic-value');
    await page.getByRole('button', { name: '로그인 확인' }).click();
    await page.getByText('시험 계정 로그인 성공').waitFor();
    assert.equal(await page.evaluate(() => localStorage.getItem('accessToken')), 'pilot-marker');
    assert.deepEqual(seen, ['GET /api/auth/verify-email', 'GET /api/utils/public-capabilities',
      'POST /api/auth/reset-password', 'POST /api/auth/login']);
    assert.deepEqual(errors, []);
    console.log('PASS: verification, capabilities, reset, login, request and session isolation');
  } finally {
    await browser.close();
  }
}
main().catch(err => { console.error(err); process.exitCode = 1; });
