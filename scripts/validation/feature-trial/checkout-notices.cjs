// Exercise the compiled selling UI with synthetic orders and no provider connection.
const assert = require('node:assert/strict');
const path = require('node:path');
const { chromium } = require(process.env.PLAYWRIGHT_MODULE || 'playwright');

const plan = { id: 1, name: 'STANDARD', userType: 'INDIVIDUAL', priceMonthly: 9900, priceYearly: 99000, isActive: true };
const member = { id: 1, role: 'USER', userType: 'INDIVIDUAL', email: 'local@example.invalid', nickname: 'Local fixture', isVerified: true };
const scenarios = [
  { name: 'test', key: 'test_ck_fixture', notice: /테스트 환경에서 첫 결제.*실제 청구는 없습니다/ },
  { name: 'live-monthly', key: 'live_ck_fixture', notice: /실제 첫 결제가 진행됩니다.*₩9,900.*매월/ },
  { name: 'live-annual', key: 'live_ck_fixture', annual: true, notice: /실제 첫 결제가 진행됩니다.*₩99,000.*매년/ },
  { name: 'card', key: 'live_ck_fixture', card: true, notice: /실제 정기결제 카드를 다시 등록합니다.*0원/ },
  { name: 'invalid', key: '', invalid: true, notice: /결제 준비 응답을 확인할 수 없습니다/ },
];

async function check(browser, origin, size, scenario) {
  const mobile = size === 'mobile';
  const context = await browser.newContext({
    viewport: mobile ? { width: 390, height: 844 } : { width: 1440, height: 900 },
    isMobile: mobile, hasTouch: mobile, serviceWorkers: 'block',
  });
  try {
    await context.addInitScript(user => {
      localStorage.setItem('user', JSON.stringify(user));
      localStorage.setItem('accessToken', 'local-checkout-fixture');
    }, member);
    const unexpected = [];
    const cycle = scenario.annual ? 'YEARLY' : 'MONTHLY';
    const purpose = scenario.card ? 'BILLING_AGREEMENT' : 'SUBSCRIBE';
    let orders = 0;
    await context.route('**/*', route => {
      const req = route.request();
      const url = new URL(req.url());
      if (url.href === 'https://cdn.jsdelivr.net/gh/orioncactus/pretendard@v1.3.9/dist/web/static/pretendard.css')
        return route.fulfill({ contentType: 'text/css', body: '' });
      if (url.origin === origin) {
        if (!url.pathname.startsWith('/api/')) return route.continue();
        if (req.method() === 'GET') {
          if (url.pathname === '/api/users/me') return route.fulfill({ json: { data: member } });
          if (url.pathname === '/api/user-subscriptions/me') {
            return scenario.card
              ? route.fulfill({ json: { data: { id: 1, subscription: plan, billingCycle: cycle, status: 'ACTIVE' } } })
              : route.fulfill({ status: 404, json: { code: 'SUBSCRIPTION_NOT_FOUND' } });
          }
          if (url.pathname === '/api/subscriptions') return route.fulfill({ json: { dataList: [plan] } });
          if (['/api/likes', '/api/albums/likes'].includes(url.pathname))
            return route.fulfill({ json: { dataList: [] } });
        }
        if (req.method() === 'POST' && url.pathname === '/api/payments/billing-agreements/prepare') {
          orders++;
          assert.deepEqual(req.postDataJSON(), { subscriptionId: plan.id, billingCycle: cycle, purpose });
          return route.fulfill({ json: { data: {
            orderId: 'local-order', provider: 'TOSS', purpose, agreementStatus: 'READY',
            subscriptionId: plan.id, billingCycle: cycle, currency: 'KRW',
            amount: scenario.card ? 0 : scenario.annual ? plan.priceYearly : plan.priceMonthly,
            expiresAt: new Date(Date.now() + 300000).toISOString(),
            checkout: { type: 'TOSS_BILLING_AUTH', method: 'CARD', clientKey: scenario.key,
              customerKey: 'local-member', successUrl: origin + '/subscriptions/checkout/success',
              failUrl: origin + '/subscriptions/checkout/fail' },
          } } });
        }
      }
      unexpected.push(req.method() + ' ' + url.origin + url.pathname);
      return route.abort();
    });
    const page = await context.newPage();
    await page.goto(origin + '/subscriptions/checkout?' + new URLSearchParams({
      planId: '1', userType: 'INDIVIDUAL', billingCycle: cycle, purpose,
    }));
    try {
      await page.getByText(scenario.notice).first().waitFor({ timeout: 5000 });
    } catch (e) {
      throw new Error([size, scenario.name, page.url(), await page.locator('body').innerText(), unexpected].join('\n'), { cause: e });
    }
    const confirm = page.getByRole('button', { name: scenario.card ? '카드 등록하기' : '결제수단 등록 및 첫 결제하기', exact: true });
    assert.equal(await confirm.isEnabled(), !scenario.invalid);
    const body = await page.locator('body').innerText();
    if (scenario.name !== 'test') assert.doesNotMatch(body, /테스트 환경/);
    if (scenario.invalid) assert.doesNotMatch(body, /실제 첫 결제가 진행됩니다/);
    assert.equal(orders, 1);
    assert.deepEqual(unexpected, []);
    console.log('PASS', size, scenario.name);
  } finally {
    await context.close();
  }
}

async function main() {
  const { preview } = await import('../../../frontend/node_modules/vite/dist/node/index.js');
  const server = await preview({ configFile: false, root: path.resolve('frontend'),
    build: { outDir: path.resolve('build/WI-20261124-ATS-016/ui') },
    preview: { host: '127.0.0.1', port: 0 }, logLevel: 'error' });
  try {
    const origin = 'http://127.0.0.1:' + server.httpServer.address().port;
    const browser = await chromium.launch({ executablePath: process.env.CHROME_PATH, headless: true,
      args: ['--disable-background-networking', '--disable-component-update'] });
    try {
      for (const size of ['desktop', 'mobile'])
        for (const scenario of scenarios) await check(browser, origin, size, scenario);
    } finally {
      await browser.close();
    }
  } finally {
    await server.close();
    assert.equal(server.httpServer.listening, false);
  }
}
main().catch(error => { console.error(error); process.exitCode = 1; });
