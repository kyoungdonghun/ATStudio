// Run only as a child of HeldRefundTest. The browser sees ordinary React and Spring HTTP traffic.
const assert = require('node:assert/strict');
const fs = require('node:fs/promises');
const path = require('node:path');
const {createRequire} = require('node:module');
const {createInterface} = require('node:readline');
const {chromium} = require(process.env.PLAYWRIGHT_MODULE || 'playwright');
const root = path.resolve('frontend');
const frontend = createRequire(path.join(root, 'package.json'));
const origin = 'http://127.0.0.1:19451';
const uncheckedWrites = new Set();
const mutations = [
  /^POST \/api\/auth\/login$/,
  /^POST \/api\/admin\/payments\/(refunds|entitlement-corrections)(\/1\/(approve|execute))?$/,
  /^POST \/api\/admin\/payments\/entitlement-corrections\/2\/approve$/,
  /^POST \/api\/admin\/payments\/entitlement-correction-preview$/,
];
const lines = createInterface({input: process.stdin, terminal: false})[Symbol.asyncIterator]();
const read = async () => (await lines.next()).value;
const button = (scope, name) => scope.getByRole('button', {name, exact: true});
const visible = (scope, text) => scope.getByText(text, {exact: true}).waitFor();
const visit = (page, path) => page.goto(origin + path);
const note = text => console.log('UI ' + text);
const checkpoint = async name => {
  console.log(name);
  assert.equal(await read(), 'ok');
};

async function response(page, method, path, action, expected = 200) {
  const [reply] = await Promise.all([
    page.waitForResponse(r => r.request().method() === method && path.test(new URL(r.url()).pathname)),
    action(),
  ]);
  note(method + ' ' + new URL(reply.url()).pathname + ' ' + reply.status());
  assert.equal(reply.status(), expected);
  if (method !== 'GET') assert(uncheckedWrites.delete(reply.request()));
  return reply;
}

async function login(page, name, password) {
  await visit(page, '/login');
  await page.locator('#login-email').fill(name + '@example.invalid');
  await page.locator('#login-password').fill(password);
  await response(page, 'POST', /^\/api\/auth\/login$/, () => button(page, '로그인').click(), 200);
  await page.waitForURL(url => url.pathname !== '/login');
}

const open = async (page, tab) => {
  await visit(page, '/admin/payments');
  await button(page, tab).first().click();
};

async function approve(page, correction, stale = false) {
  await visible(page, 'REQUESTED');
  await page.getByPlaceholder('승인/실행 메모').fill('Synthetic review');
  await button(page, '승인').click();
  const route = correction ? /^\/api\/admin\/payments\/entitlement-corrections\/1\/approve$/
    : /^\/api\/admin\/payments\/refunds\/1\/approve$/;
  await response(page, 'POST', route, () => button(page.getByRole('dialog'), '승인').click(), stale ? 400 : 200);
  await visible(page, stale ? '구독 이용권 조정 요청을 승인하지 못했습니다.'
    : correction ? '구독 이용권 조정 요청이 승인되었습니다.' : '환불 요청이 승인되었습니다.');
  if (!stale) await visible(page, 'APPROVED');
  await checkpoint(stale ? 'APPROVAL_REJECTED' : correction ? 'CORRECTION_APPROVED' : 'REFUND_APPROVED');
}

async function execute(page, stale, correction, pending = false) {
  const label = correction ? '구독 이용권 조정' : '환불';
  const submit = async (tab, phrase) => {
    tab.once('dialog', dialog => dialog.accept(phrase));
    await button(tab, '실행').click();
  };
  await open(stale, label);
  await visible(stale, 'APPROVED');
  await submit(page, 'wrong');
  assert.equal(uncheckedWrites.size, 0);
  await checkpoint(correction ? 'CORRECTION_WRONG_PHRASE' : 'REFUND_WRONG_PHRASE');
  const route = correction ? /^\/api\/admin\/payments\/entitlement-corrections\/1\/execute$/
    : /^\/api\/admin\/payments\/refunds\/1\/execute$/;
  await response(page, 'POST', route, () => submit(page, label + ' 실행'));
  if (pending) {
    const confirmPending = async tab => {
      await visible(tab, 'PENDING_PROVIDER_CONFIRMATION');
      await visible(tab, 'REFUND_PROVIDER_EXCEPTION');
      assert(await button(tab, '실행').isDisabled());
      assert(await button(tab.getByRole('row').filter({hasText: 'local-synthetic-51'}), '구독 이용권 조정').isDisabled());
      assert.equal(uncheckedWrites.size, 0);
    };
    const detail = /^\/api\/admin\/payments\/refunds\/1$/;
    await visible(page, '환불 처리 결과를 확정할 수 없습니다. 상태를 다시 확인해주세요.');
    await confirmPending(page);
    await checkpoint('PENDING');
    await response(page, 'GET', detail, () => button(page, '상태 다시 확인').click());
    await confirmPending(page);
    await checkpoint('PENDING_READ');
    await response(stale, 'GET', detail, () => submit(stale, '환불 실행'));
    await visible(stale, '환불 실행 가능 상태를 확인할 수 없습니다.');
    await confirmPending(stale);
    await checkpoint('PENDING_STALE');
    await open(page, '환불');
    await confirmPending(page);
    await button(page, '상태 다시 확인').waitFor();
    await page.getByPlaceholder('subscriptionPaymentId').fill('1');
    await response(page, 'GET', /^\/api\/admin\/payments\/refund-preview\/1$/,
      () => button(page, '환불 미리보기').click());
    await visible(page, 'No refundable amount remains.');
    assert(await button(page, '환불 요청 생성').isDisabled());
    await checkpoint('PENDING_RELOADED');
    return;
  }
  await visible(page, correction ? '구독 이용권 조정 결과가 확인되었습니다.' : '환불 실행 결과가 확인되었습니다.');
  await visible(page, 'SUCCEEDED');
  await checkpoint(correction ? 'CORRECTED' : 'REFUNDED');
  // The stale tab re-reads the committed record before allowing a new POST.
  const readPath = correction ? /^\/api\/admin\/payments\/entitlement-corrections\/1$/
    : /^\/api\/admin\/payments\/refunds\/1$/;
  await response(stale, 'GET', readPath, () => submit(stale, label + ' 실행'));
  await visible(stale, correction ? '구독 이용권 조정이 이미 완료된 상태입니다.' : '환불이 이미 완료된 상태입니다.');
  await visible(stale, 'SUCCEEDED');
  assert(await button(stale, '실행').isDisabled());
  assert.equal(uncheckedWrites.size, 0);
  await checkpoint(correction ? 'CORRECTION_STALE' : 'REFUND_STALE');
}

async function previewCorrection(page, today, target = '1') {
  await open(page, '구독 이용권 조정');
  await page.getByPlaceholder('succeeded refund id').fill('1');
  await page.getByLabel('대상 플랜').selectOption(target);
  await page.getByLabel('목표 주기').selectOption('MONTHLY');
  await page.getByLabel('목표 상태').selectOption('EXPIRED');
  await page.getByLabel('목표 만료일').fill(today);
  await page.getByLabel('예약 변경 제거').check();
  await page.getByLabel('로컬 자동결제 취소').check();
  await page.getByPlaceholder('환불 후 구독 이용권 조정 근거').fill('Synthetic adjustment');
  await response(page, 'POST', /^\/api\/admin\/payments\/entitlement-correction-preview$/,
    () => button(page, '구독 이용권 조정 미리보기').click());
}

async function replaceInvalidTarget(admin, today) {
  const request = async (target, stage) => {
    await previewCorrection(admin, today, target);
    await visible(admin, '실행 가능');
    await button(admin, '구독 이용권 조정 요청 생성').click();
    await response(admin, 'POST', /^\/api\/admin\/payments\/entitlement-corrections$/,
      () => button(admin.getByRole('dialog'), '요청 생성').click());
    await visible(admin, '구독 이용권 조정 요청이 생성되었습니다.');
    await checkpoint(stage);
  };
  await request('2', 'CORRECTION_REQUESTED');
  await approve(admin, true);
  // The fixture deactivates only the alternative synthetic plan after approval.
  admin.once('dialog', dialog => dialog.accept('구독 이용권 조정 실행'));
  const reply = await response(admin, 'POST', /^\/api\/admin\/payments\/entitlement-corrections\/1\/execute$/,
    () => button(admin, '실행').click());
  const {data} = await reply.json();
  assert.equal(data.status, 'FAILED');
  assert.equal(data.failureCode, 'TARGET_PLAN_INACTIVE');
  await visible(admin, '구독 이용권 조정이 최종 실패 상태로 확인되었습니다.');
  assert.equal(await admin.getByText('구독 이용권 조정 결과가 확인되었습니다.', {exact: true}).count(), 0);
  await visible(admin, 'TARGET_PLAN_INACTIVE');
  assert(await button(admin, '실행').isDisabled());
  await checkpoint('INVALID_TARGET_FAILED');
  await request('1', 'REPLACEMENT_REQUESTED');
  const next = admin.getByRole('row').filter({hasText: 'REQUESTED'});
  await next.getByPlaceholder('승인/실행 메모').fill('Synthetic replacement review');
  await button(next, '승인').click();
  await response(admin, 'POST', /^\/api\/admin\/payments\/entitlement-corrections\/2\/approve$/,
    () => button(admin.getByRole('dialog'), '승인').click());
  await visible(admin, '구독 이용권 조정 요청이 승인되었습니다.');
  await open(admin, '구독 이용권 조정');
  await visible(admin, 'APPROVED');
  await visible(admin, 'FAILED');
  const failed = admin.getByRole('row').filter({hasText: 'TARGET_PLAN_INACTIVE'});
  assert(await button(failed, '실행').isDisabled());
  assert(await button(admin.getByRole('row').filter({hasText: 'APPROVED'}), '실행').isEnabled());
  await checkpoint('REPLACEMENT_APPROVED');
}

async function journey(admin, today, scenario) {
  await open(admin, '환불');
  await admin.getByPlaceholder('subscriptionPaymentId').fill('1');
  await response(admin, 'GET', /^\/api\/admin\/payments\/refund-preview\/1$/,
    () => button(admin, '환불 미리보기').click());
  await admin.getByPlaceholder('고객 문의/incident/승인 근거').fill('Synthetic request');
  await button(admin, '환불 요청 생성').click();
  await response(admin, 'POST', /^\/api\/admin\/payments\/refunds$/,
    () => button(admin.getByRole('dialog'), '요청 생성').click());
  await visible(admin, '환불 요청이 생성되었습니다.');
  await checkpoint('REFUND_REQUESTED');
  const stale = await admin.context().newPage();
  await approve(admin, false);
  await execute(admin, stale, false, scenario === 'pending');
  if (scenario === 'invalidated') return replaceInvalidTarget(admin, today);
  if (scenario === 'pending') {
    await previewCorrection(admin, today);
    await visible(admin, 'Only succeeded refund records can receive entitlement correction.');
    assert(await button(admin, '구독 이용권 조정 요청 생성').isDisabled());
    return checkpoint('PENDING_NO_CORRECTION');
  }

  for (const page of [admin, stale]) {
    await previewCorrection(page, today);
    await visible(page, '실행 가능');
    await visible(page, 'ACTIVE -> CANCELLED');
    await button(page, '구독 이용권 조정 요청 생성').click();
  }
  for (const page of [admin, stale]) {
    await response(page, 'POST', /^\/api\/admin\/payments\/entitlement-corrections$/,
      () => button(page.getByRole('dialog'), '요청 생성').click(), page === stale ? 409 : 200);
    await visible(page, page === stale ? '구독 이용권 조정 요청을 생성하지 못했습니다.' : '구독 이용권 조정 요청이 생성되었습니다.');
    await checkpoint(page === stale ? 'DUPLICATE_REJECTED' : 'CORRECTION_REQUESTED');
  }
  await open(stale, '구독 이용권 조정');
  await visible(stale, 'REQUESTED');
  await approve(admin, true);
  await approve(stale, true, true);
  await execute(admin, stale, true);
  await open(admin, '구독 이용권 조정');
  await visible(admin, 'SUCCEEDED');
  await visible(admin, 'MONTHLY / EXPIRED');
  assert(await button(admin, '실행').isDisabled());
  await checkpoint('RELOADED');
  await previewCorrection(admin, today);
  await visible(admin, 'Entitlement correction target is identical to the current subscription state.');
  assert(await button(admin, '구독 이용권 조정 요청 생성').isDisabled());
  await checkpoint('IDENTICAL_BLOCKED');
}

async function main() {
  const [port, password, today, scenario] = (await read()).split(' ');
  assert(/^\d{1,5}$/.test(port));
  const {build, preview} = frontend('vite');
  const react = frontend('@vitejs/plugin-react').default;
  const buildDir = path.resolve(process.env.HELD_REFUND_BUILD_DIR);
  assert.equal(path.dirname(buildDir), path.resolve('build'));
  assert.equal(await fs.realpath(buildDir), buildDir);
  const outDir = await fs.mkdtemp(path.join(buildDir, 'web-'));
  const config = {
    root, configFile: false, envDir: false, publicDir: false, logLevel: 'error',
    plugins: [react()], resolve: {alias: {'@': path.join(root, 'src')}},
    define: {'import.meta.env.VITE_AUDIO_DOWNLOADS_PAUSED': JSON.stringify('true')},
    build: {outDir, emptyOutDir: false},
    preview: {
      host: '127.0.0.1', port: 19451, strictPort: true,
      headers: {'Content-Security-Policy': "default-src 'self' blob: data:; style-src 'self' 'unsafe-inline'; connect-src 'self'"},
      proxy: {'/api': {target: 'http://127.0.0.1:' + port, changeOrigin: true}},
    },
  };
  let server, browser;
  let blocked = 0, errors = 0;
  try {
    await build(config);
    server = await preview(config);
    browser = await chromium.launch({channel: 'chrome', headless: true, args: [
      '--disable-background-networking', '--disable-sync', '--disable-component-update',
      '--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1',
    ]});
    note('Chrome ' + browser.version());
    const newPage = async () => {
      const context = await browser.newContext({serviceWorkers: 'block', viewport: {width: 1440, height: 960}});
      context.setDefaultTimeout(15000);
      context.on('page', page => page.on('pageerror', () => errors++));
      await context.route('**/*', route => {
        const req = route.request();
        const url = new URL(req.url());
        if (url.origin !== origin || url.username || url.password ||
            /^\/api\/(payments|tracks\/\d+\/(stream|download))/.test(url.pathname) ||
            (req.method() !== 'GET' && !mutations.some(re => re.test(req.method() + ' ' + url.pathname)))) {
          blocked++;
          return route.abort();
        }
        if (req.method() !== 'GET') uncheckedWrites.add(req);
        return route.continue();
      });
      return context.newPage();
    };
    const admin = await newPage();
    await login(admin, 'operator', password);
    await journey(admin, today, scenario);
    assert.equal(uncheckedWrites.size, 0);
    assert.equal(blocked, 0);
    assert.equal(errors, 0);
  } finally {
    await browser?.close();
    await server?.close();
    assert.equal(path.dirname(await fs.realpath(outDir)), buildDir);
    await fs.rm(outDir, {recursive: true});
  }
}

main().catch(error => {
  console.error(error.name, error.stack?.split('\n').filter(line => line.includes('screens.cjs')).join('\n'));
  process.exitCode = 1;
}).finally(() => process.stdin.destroy());
