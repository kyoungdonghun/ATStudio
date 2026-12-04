// Exercise the compiled selling UI with synthetic orders and no provider connection.
const assert = require('node:assert/strict');
const path = require('node:path');
const { chromium } = require(process.env.PLAYWRIGHT_MODULE || 'playwright');

const plan = { id: 1, name: 'STANDARD', userType: 'INDIVIDUAL', priceMonthly: 9900, priceYearly: 99000, isActive: true };
const member = { id: 1, role: 'USER', userType: 'INDIVIDUAL', email: 'local@example.invalid', nickname: 'Local fixture', isVerified: true };
const requiredLabels = [
  '나는 음원의 소유권이 아니라 선택한 범위의 비독점 이용권을 구매합니다.',
  '라이선스 기간 중 적법하게 게시한 기존 콘텐츠는 종료 후에도 유지할 수 있으나, 종료 후 신규 콘텐츠에는 사용할 수 없습니다.',
  '음원 원본 재판매·재배포, 제3자 재허락, Content ID 재등록 및 AI 학습·데이터셋 이용은 금지됩니다.',
  '음원 미리듣기와 상품조건을 확인했으며, 음원 파일 다운로드 등 디지털콘텐츠의 제공이 개시된 이후에는 관련 법령에 따라 청약철회가 제한될 수 있음을 확인합니다.',
  '정기구독 상품의 결제금액, 결제주기, 다음 결제일과 해지방법을 확인했습니다.',
];
const scenarios = [
  { name: 'test', key: 'test_ck_fixture', notice: /테스트 환경에서 첫 결제.*실제 청구는 없습니다/ },
  { name: 'live-monthly', key: 'live_ck_fixture', notice: /실제 첫 결제가 진행됩니다.*₩9,900.*매월/ },
  { name: 'live-annual', key: 'live_ck_fixture', annual: true, notice: /실제 첫 결제가 진행됩니다.*₩99,000.*매년/ },
  { name: 'card', key: 'live_ck_fixture', card: true, notice: /실제 정기결제 카드를 다시 등록합니다.*0원/ },
  { name: 'invalid', key: '', invalid: true, notice: /결제 준비 응답을 확인할 수 없습니다/ },
  { name: 'missing-renewal', key: 'live_ck_fixture', missingDate: true, invalid: true, notice: /결제 준비 응답을 확인할 수 없습니다/ },
];

async function requireReadable(locator) {
  await locator.scrollIntoViewIfNeeded();
  assert.ok(await locator.isVisible());
  const fits = await locator.evaluate(element => {
    const range = document.createRange();
    range.selectNodeContents(element);
    let left = 0;
    let right = document.documentElement.clientWidth;
    for (let parent = element; parent; parent = parent.parentElement) {
      if (getComputedStyle(parent).overflowX !== 'visible') {
        const bounds = parent.getBoundingClientRect();
        left = Math.max(left, bounds.left);
        right = Math.min(right, bounds.right);
      }
    }
    const lines = [...range.getClientRects()].filter(rect => rect.width > 0);
    return lines.length > 0 && lines.every(rect => rect.left >= left - 1 && rect.right <= right + 1);
  });
  assert.ok(fits, 'Checkout content should fit horizontally: ' + (await locator.innerText()));
}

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
      window.checkoutCalls = [];
      window.TossPayments = clientKey => ({
        payment: ({ customerKey }) => ({
          requestBillingAuth: async options => {
            window.checkoutCalls.push({ clientKey, customerKey, ...options });
          },
        }),
      });
    }, member);
    const unexpected = [];
    const cycle = scenario.annual ? 'YEARLY' : 'MONTHLY';
    const date = scenario.annual ? '2027-12-04' : '2027-01-04';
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
            expectedNextBillingDate: scenario.card || scenario.missingDate ? null : date,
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
    if (scenario.card || scenario.invalid) {
      assert.equal(await page.getByRole('checkbox').count(), 0);
    } else {
      const boxes = requiredLabels.map(name => page.getByRole('checkbox', { name, exact: true }));
      assert.equal(await page.getByRole('checkbox').count(), boxes.length);
      const content = await page.locator('body').innerText();
      assert.match(content, /다음 결제 예정일/);
      assert.match(content, /내 구독\s*→\s*구독 취소\s*→\s*취소 확정/);
      const [year, month, day] = date.split('-').map(Number);
      assert.match(content, new RegExp(year + '(?:년|[-.])\\s*0?' + month + '(?:월|[-.])\\s*0?' + day + '(?!\\d)'));
      for (const field of ['다음 결제 예정일', date, '해지 방법', '내 구독 → 구독 취소 → 취소 확정']) {
        await requireReadable(page.getByText(field, { exact: true }));
      }
      for (const [index, box] of boxes.entries()) {
        assert.equal(await box.isChecked(), false);
        assert.equal(await confirm.isEnabled(), false);
        const label = page.getByText(requiredLabels[index], { exact: true });
        await requireReadable(label);
        if (mobile) await label.tap();
        else await label.click();
        assert.equal(await box.isChecked(), true);
      }
      for (const box of boxes) {
        await box.focus();
        await page.keyboard.press('Space');
        assert.equal(await box.isChecked(), false);
        assert.equal(await confirm.isEnabled(), false);
        await page.keyboard.press('Enter');
        assert.deepEqual(await page.evaluate(() => window.checkoutCalls), []);
        await box.press('Space');
        assert.equal(await box.isChecked(), true);
      }
    }
    assert.equal(await confirm.isEnabled(), !scenario.invalid);
    assert.deepEqual(await page.evaluate(() => window.checkoutCalls), []);
    if (!scenario.invalid) {
      await confirm.focus();
      await page.keyboard.press('Enter');
      await page.waitForFunction(() => window.checkoutCalls.length > 0);
      const calls = await page.evaluate(() => window.checkoutCalls);
      assert.equal(calls.length, 1);
      assert.equal(calls[0].clientKey, scenario.key);
      assert.equal(calls[0].customerKey, 'local-member');
      assert.equal(calls[0].method, 'CARD');
      for (const destination of ['success', 'fail']) {
        const url = new URL(calls[0][destination + 'Url']);
        assert.equal(url.origin, origin);
        assert.equal(url.pathname, '/subscriptions/checkout/' + destination);
        assert.equal(url.searchParams.get('orderId'), 'local-order');
        assert.equal(url.searchParams.get('amount'), String(scenario.card ? 0 :
          scenario.annual ? plan.priceYearly : plan.priceMonthly));
        assert.equal(url.searchParams.get('purpose'), scenario.card ? 'BILLING_AGREEMENT' : null);
      }
    }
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
    build: { outDir: path.resolve('build/WI-20261204-ATS-006/ui') },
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
