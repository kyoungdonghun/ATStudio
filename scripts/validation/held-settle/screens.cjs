// Run only as a child of SettlementBrowserTest. The browser sees ordinary React and Spring HTTP traffic.
const assert = require('node:assert/strict');
const fs = require('node:fs/promises');
const path = require('node:path');
const {createRequire} = require('node:module');
const {createInterface} = require('node:readline');
const {chromium} = require(process.env.PLAYWRIGHT_MODULE || 'playwright');
const root = path.resolve('frontend');
const frontend = createRequire(path.join(root, 'package.json'));
const origin = 'http://127.0.0.1:19452';
const uncheckedWrites = new Set();
let dropImportResponse = false;
let lostImportKey;
const mutations = [
  /^POST \/api\/auth\/login$/,
  /^POST \/api\/admin\/payments\/settlements\/(import|reconcile)$/,
  /^PUT \/api\/admin\/payments\/reconciliation-incidents\/1\/status$/,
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

async function response(page, method, path, action, expected = 200, filter = () => true) {
  const [reply] = await Promise.all([
    page.waitForResponse(r => r.request().method() === method && path.test(new URL(r.url()).pathname)
      && filter(new URL(r.url()).searchParams)),
    action(),
  ]);
  note(method + ' ' + new URL(reply.url()).pathname + ' ' + reply.status());
  assert([].concat(expected).includes(reply.status()));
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

async function operation(page, label, confirm, path, expected = 200) {
  await button(page, label).click();
  return response(page, 'POST', path, () => button(page.getByRole('dialog'), confirm).click(), expected);
}

async function totals(page, reply, imported, duplicates, failed) {
  const {data} = await reply.json();
  assert.equal(data.totalRows, imported + duplicates + failed);
  assert.equal(data.importedRows, imported);
  assert.equal(data.skippedDuplicateRows, duplicates);
  assert.equal(data.failedRows, failed);
  if (failed) {
    assert.equal(data.errors.length, 1);
    assert.match(data.errors[0].message, /^gross_amount .*at most 2 fraction digits/);
  }
  for (const [label, value] of Object.entries({imported, duplicates, failed})) {
    await page.locator('span').filter({hasText: new RegExp('^' + label + '$')})
      .locator('..').getByText(String(value), {exact: true}).waitFor();
  }
  note('imported=' + imported + ' duplicates=' + duplicates + ' rejected=' + failed);
}

async function settlements(page, yesterday) {
  await visit(page, '/admin/payments');
  await button(page, '정산').click();
  const csv = 'provider,provider_payment_key,order_id,gross_amount,net_settlement_amount,settlement_base_date\n' +
    'TOSS,fixture52-1,alias52-1,9900,9900,2026-08-01\n';
  const invalid = 'TOSS,fixture52-2,local52-2,9900.001,9900,2026-08-01\n';
  const select = async rows => {
    await page.locator('input[type=file]').setInputFiles({
      name: 'synthetic.csv', mimeType: 'text/csv', buffer: Buffer.from(rows),
    });
    await page.getByPlaceholder('정산 import 근거').fill(' Synthetic review ');
  };
  const upload = async rows => {
    await select(rows);
    return operation(page, '정산 import', '가져오기', /^\/api\/admin\/payments\/settlements\/import$/);
  };
  const matched = page.getByRole('row').filter({hasText: 'alias52-1'});
  await totals(page, await upload(csv + invalid), 1, 0, 1);
  await visible(matched, 'MATCHED');
  await visible(page, '정산 import가 부분 완료되었습니다. 실패 1건을 확인해주세요.');
  await checkpoint('CSV');
  await totals(page, await upload(csv), 0, 1, 0);
  await visible(page, '정산 파일 import가 완료되었습니다.');
  await checkpoint('DUPLICATE');

  const reconcile = expected => operation(page, '누락 후보 확인', '확인',
    /^\/api\/admin\/payments\/settlements\/reconcile$/, expected);
  const dates = page.locator('input[type=date]');
  await dates.first().fill('2026-08-02');
  await dates.last().fill('2026-08-01');
  await reconcile(400);
  await visible(page, '정산 누락 후보 확인에 실패했습니다.');
  await checkpoint('INVALID_RANGE');
  await dates.first().fill(yesterday);
  await dates.last().fill(yesterday);
  await totals(page, await reconcile(200), 0, 1, 0);
  await checkpoint('END_OF_DAY');
  await dates.first().fill('');
  await dates.last().fill('');
  await visible(matched, 'MATCHED');
  await totals(page, await reconcile(200), 1, 1, 0);
  const missing = page.getByRole('row').filter({hasText: 'local52-2'});
  await visible(missing, 'PROVIDER_SETTLEMENT_NOT_FOUND');
  await checkpoint('GAP');
  await totals(page, await reconcile(200), 0, 2, 0);
  await visible(missing, 'PROVIDER_SETTLEMENT_NOT_FOUND');
  await checkpoint('REPEATED');

  // Drop the reply after the real Spring transaction, then observe only a same-key recovery GET.
  await select(csv.replace('alias52-1', 'local52-1') + 'TOSS,fixture52-2,local52-1,9900,9900,2026-08-01\n');
  await button(page, '정산 import').click();
  dropImportResponse = true;
  const recovered = await response(page, 'GET', /^\/api\/admin\/payments\/settlement-import-attempts\/recovery$/,
    () => button(page.getByRole('dialog'), '가져오기').click());
  assert(lostImportKey && recovered.request().headers()['idempotency-key'] === lostImportKey);
  const {data} = await recovered.json();
  assert.deepEqual([data.state, data.totalRows, data.importedRows, data.failedRows], ['COMPLETED', 2, 2, 0]);
  await visible(page, '정산 import 완료 결과를 복구했습니다.');
  const direct = page.getByRole('row').filter({hasText: 'local52-1'});
  await visible(direct, 'MISMATCHED');
  await visible(direct, 'MATCHED');
  await checkpoint('RECOVERED');
}

async function incident(page) {
  const stale = await page.context().newPage();
  await visit(stale, '/admin/payments');
  await button(stale, '결제 점검 이슈').click();
  const olderRow = stale.getByRole('row').filter({hasText: 'AMOUNT_MISMATCH'});
  await olderRow.locator('textarea').fill('Stale edit');
  await button(page, '결제 점검 이슈').click();
  const row = page.getByRole('row').filter({hasText: 'AMOUNT_MISMATCH'});
  const save = async (tab, target, status, memo, expected) => {
    await target.locator('select').selectOption(status);
    await target.locator('textarea').fill(memo);
    return response(tab, 'PUT', /^\/api\/admin\/payments\/reconciliation-incidents\/1\/status$/,
      () => button(target, '저장').click(), expected);
  };
  await row.locator('span').filter({hasText: /^OPEN$/}).waitFor();
  const reply = await save(page, row, 'RESOLVED', 'Synthetic resolved', 200);
  const {data} = await reply.json();
  assert.equal(data.status, 'RESOLVED');
  assert.match(data.revision, /^[0-9a-f]{64}$/);
  // The initial OPEN-only view drops the row after saving it.
  await row.waitFor({state: 'detached'});
  const selectResolved = async tab => {
    const loaded = await response(tab, 'GET', /^\/api\/admin\/payments\/reconciliation-incidents$/,
      () => tab.locator('select').filter({has: tab.locator('option[value=""]')}).selectOption('RESOLVED'),
      200, params => params.get('status') === 'RESOLVED');
    assert.equal((await loaded.json()).dataList[0].revision, data.revision);
  };
  await selectResolved(page);
  await row.locator('span').filter({hasText: /^RESOLVED$/}).waitFor();
  await checkpoint('RESOLVED');
  const refreshOpen = stale.waitForResponse(reply => reply.request().method() === 'GET' &&
    new URL(reply.url()).pathname === '/api/admin/payments/reconciliation-incidents' &&
    new URL(reply.url()).searchParams.get('status') === 'OPEN');
  const rejected = await response(stale, 'PUT', /^\/api\/admin\/payments\/reconciliation-incidents\/1\/status$/,
    () => button(olderRow, '저장').click(), 409);
  assert.equal((await rejected.json()).errorCode, 'PAYMENT_INCIDENT_CHANGED');
  await visible(stale, '이슈가 변경되어 저장하지 않았습니다. 최신 내용을 확인해주세요.');
  assert.deepEqual((await (await refreshOpen).json()).dataList, []);
  await olderRow.waitFor({state: 'detached'});
  await checkpoint('STALE');
  await selectResolved(stale);
  // Two tabs submit the same memo change against one revision. Exactly one write may commit.
  const reloaded = [page, stale].map(tab => tab.waitForResponse(reply =>
    reply.request().method() === 'GET' && new URL(reply.url()).pathname === '/api/admin/payments/reconciliation-incidents'));
  const updates = await Promise.all([
    save(page, row, 'RESOLVED', 'Synthetic revised', [200, 409]),
    save(stale, olderRow, 'RESOLVED', 'Synthetic revised', [200, 409]),
  ]);
  assert.deepEqual(updates.map(reply => reply.status()).sort(), [200, 409]);
  const winner = (await updates.find(reply => reply.status() === 200).json()).data;
  assert.notEqual(winner.revision, data.revision);
  for (const refreshed of await Promise.all(reloaded)) {
    const fresh = (await refreshed.json()).dataList[0];
    assert.equal(fresh.revision, winner.revision);
    assert.equal(fresh.resolutionNote, 'Synthetic revised');
  }
  await stale.close();
  await checkpoint('EDITED');
  await save(page, row, 'OPEN', 'Synthetic denied', 403);
  await visible(page, '결제 점검 이슈 상태를 저장하지 못했습니다.');
  await checkpoint('DENIED');
}

async function main() {
  const [port, password, yesterday] = (await read()).split(' ');
  assert(/^\d{1,5}$/.test(port));
  const {build, preview} = frontend('vite');
  const react = frontend('@vitejs/plugin-react').default;
  const buildDir = path.resolve('build/wi055');
  assert.equal(await fs.realpath(buildDir), buildDir);
  const outDir = await fs.mkdtemp(path.join(buildDir, 'web-'));
  const config = {
    root, configFile: false, envDir: false, publicDir: false, logLevel: 'error',
    plugins: [react()], resolve: {alias: {'@': path.join(root, 'src')}},
    define: {'import.meta.env.VITE_AUDIO_DOWNLOADS_PAUSED': JSON.stringify('true')},
    build: {outDir, emptyOutDir: false},
    preview: {
      host: '127.0.0.1', port: 19452, strictPort: true,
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
      await context.route('**/*', async route => {
        const req = route.request();
        const url = new URL(req.url());
        if (url.origin !== origin || url.username || url.password ||
            /^\/api\/(payments|tracks\/\d+\/(stream|download))/.test(url.pathname) ||
            (req.method() !== 'GET' && !mutations.some(re => re.test(req.method() + ' ' + url.pathname)))) {
          blocked++;
          return route.abort();
        }
        if (req.method() !== 'GET') uncheckedWrites.add(req);
        if (dropImportResponse && req.method() === 'POST' && url.pathname === '/api/admin/payments/settlements/import') {
          dropImportResponse = false;
          lostImportKey = req.headers()['idempotency-key'];
          const result = await route.fetch({maxRedirects: 0, maxRetries: 0});
          note('POST ' + url.pathname + ' ' + result.status() + ' response dropped');
          assert.equal(result.status(), 200);
          assert.deepEqual((await result.json()).data.statusCounts, {MATCHED: 1, MISMATCHED: 1});
          assert(uncheckedWrites.delete(req));
          return route.abort();
        }
        return route.continue();
      });
      return context.newPage();
    };
    const admin = await newPage();
    await login(admin, 'operator', password);
    await settlements(admin, yesterday);
    await incident(admin);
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
