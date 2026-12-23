// Called only by sales_journey_browser.py. Keep all user input and browser errors off stdout.
const readline = require('node:readline');
const origin = 'http://127.0.0.1:18084';
let step = 'signup';
const ensure = condition => {
  if (!condition) throw Error();
};

async function run() {
  const input = readline.createInterface({ input: process.stdin, terminal: false });
  const lines = input[Symbol.asyncIterator]();
  let browser;
  try {
    const [scenario, password] = JSON.parse((await lines.next()).value);
    ensure(['mail', 'lost', 'race'].includes(scenario));
    const { chromium } = require(process.env.PLAYWRIGHT_MODULE || 'playwright');
    browser = await chromium.launch({ channel: 'chrome', headless: true,
      args: ['--disable-background-networking', '--disable-sync', '--disable-component-update'] });
    const context = await browser.newContext({ serviceWorkers: 'block', acceptDownloads: false });
    let token = '', verifies = 0, confirms = 0, downloads = 0, invalid = false;
    const upstream = [];
    await context.route('**/*', async route => {
      try {
        const request = route.request();
        const url = new URL(request.url());
        if (url.origin !== origin || url.username || url.password ||
            (await request.headerValue('referer'))?.includes('token=')) {
          invalid = true;
          return await route.abort('blockedbyclient');
        }
        if (url.pathname === '/api/auth/verify-email') {
          verifies++;
          ensure(request.method() === 'GET' && token && url.search === '?token=' + token);
        }
        if (url.pathname === '/api/tracks/1/download') downloads++;
        if (url.pathname === '/api/payments/billing-agreements/confirm') {
          confirms++;
          ensure(request.method() === 'POST' && confirms === 1);
          if (scenario !== 'mail') {
            // Two simultaneous upstream requests model a duplicate delivery of this one click.
            const count = scenario === 'race' ? 2 : 1;
            const replies = await Promise.all(Array.from({ length: count }, () =>
              route.fetch({ maxRetries: 0, maxRedirects: 0 })));
            for (const reply of replies) {
              upstream.push(reply.status());
              await reply.dispose();
            }
            return await route.abort('failed');
          }
        }
        await route.continue();
      } catch {
        invalid = true;
        await route.abort('failed').catch(() => {});
      }
    });
    const page = await context.newPage();
    page.setDefaultTimeout(25000);
    async function press(name) {
      await page.getByRole('button', { name, exact: true }).click();
      await page.waitForLoadState('networkidle');
      ensure(!invalid);
    }
    async function check(count) {
      const items = page.getByRole('checkbox');
      ensure(await items.count() === count);
      for (let n = 0; n < count; n++) await items.nth(n).check();
    }
    const heading = name => page.getByRole('heading', { name, exact: true, level: 1 }).waitFor();
    const passwordField = page.locator('input[name=password]');
    await page.goto(origin + '/sales-journey');
    await passwordField.fill(password);
    await check(3);
    await press('가입 신청');
    const manual = page.locator('input[name=token]');
    await manual.waitFor();
    step = 'verify';
    process.stdout.write('NEED_TOKEN\n');
    token = (await lines.next()).value;
    ensure(/^[0-9a-f-]{36}$/.test(token));
    if (scenario === 'mail') {
      await page.goto(origin + '/email-verify?token=' + encodeURIComponent(token));
      await page.getByRole('button', { name: '메일 인증', exact: true }).waitFor();
      ensure(page.url() === origin + '/sales-journey');
      ensure(await page.evaluate(value => ![document.documentElement.outerHTML,
        JSON.stringify(localStorage), JSON.stringify(sessionStorage)].some(s => s.includes(value)), token));
    } else {
      await manual.fill(token);
    }
    ensure(verifies === 0);
    await press('메일 인증');
    await heading('로그인');
    ensure(verifies === 1);
    step = 'login';
    await passwordField.fill(password);
    await press('로그인');
    step = 'order';
    await press('월간 주문 준비');
    await heading('동의 저장');
    await check(6);
    await press('동의 저장');
    step = 'confirm';
    await press('모의 승인');
    if (scenario !== 'mail') {
      await page.getByRole('status').filter({ hasText: '모의 승인 결과를 확인하지 못했습니다' }).waitFor();
      await heading('모의 승인');
      ensure(await page.locator('form, button').count() === 0);
      ensure(upstream.length === (scenario === 'race' ? 2 : 1) && upstream.includes(200) &&
        upstream.every(n => [200, 400, 409].includes(n)));
    } else {
      step = 'delivery';
      await press('시험 음원 받기');
      await press('다시 받기');
      await heading('로그아웃');
      await press('로그아웃');
      await heading('시험 종료');
    }
    ensure(!invalid && confirms === 1 && verifies === 1 && downloads === (scenario === 'mail' ? 2 : 0));
    await context.close();
  } finally {
    input.close();
    if (browser) await browser.close();
  }
}

run().then(() => process.stdout.write('OK\n')).catch(() => {
  process.stdout.write('FAIL ' + step + '\n');
  process.exitCode = 1;
});
