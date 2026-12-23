// Run only as a child of HeldNoticeTest. The browser sees ordinary React and Spring HTTP traffic.
const assert = require('node:assert/strict');
const fs = require('node:fs/promises');
const path = require('node:path');
const {createRequire} = require('node:module');
const {createInterface} = require('node:readline');
const {chromium} = require(process.env.PLAYWRIGHT_MODULE || 'playwright');
const root = path.resolve('frontend');
const frontend = createRequire(path.join(root, 'package.json'));
const origin = 'http://127.0.0.1:19559';
const uncheckedWrites = new Set();
const mutations = [
  /^POST \/api\/auth\/login$/,
  /^POST \/api\/admin\/mail-campaigns$/,
  /^POST \/api\/admin\/mail-campaigns\/\d+\/publish$/,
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
}

async function login(page, name, password, rejected = false) {
  await visit(page, '/login');
  await page.locator('#login-email').fill(name + '@example.invalid');
  await page.locator('#login-password').fill(password);
  await response(page, 'POST', /^\/api\/auth\/login$/, () => button(page, '로그인').click(), rejected ? 401 : 200);
  if (!rejected) await page.waitForURL(url => url.pathname !== '/login');
}

async function publish(admin, kind) {
  await visit(admin, '/admin/mail-campaigns');
  if (kind === 'PRIVACY') {
    await admin.getByRole('combobox').first().selectOption('MARKETING');
    await admin.locator('input[name=reason]').fill('Synthetic advertising');
  }
  await admin.getByRole('combobox').first().selectOption(kind);
  assert.equal(await admin.locator('input[name=reason]').inputValue(), '');
  const date = days => new Date(Date.now() + 9 * 3600000 + days * 86400000).toISOString().slice(0, 10);
  for (const [name, value] of Object.entries({
    title: 'Synthetic ' + kind, revision: 'wi059', reason: 'Test',
    beforeText: 'Original', afterText: 'Revised', options: 'Read',
    sendOn: date(0), effectiveOn: date(kind === 'ADVERSE_TERMS' ? 30 : 7),
  })) await admin.locator('input[name=' + name + ']').fill(value);
  const save = () => button(admin, '초안 저장 및 대상 확인').click();
  await response(admin, 'POST', /^\/api\/admin\/mail-campaigns$/, save, 201);
  await visible(admin.getByRole('region', {name: '캠페인 검토'}), 'Synthetic ' + kind);
  await visible(admin, '현재 예상 수신자 1명');
  await checkpoint(kind + '_DRAFT');
  await response(admin, 'POST', /^\/api\/admin\/mail-campaigns\/\d+\/publish$/,
    () => button(admin, '정책 공지 게시 및 개별 발송 예약').click());
  const link = admin.getByRole('link', {name: '게시한 정책 공지 보기'});
  await link.waitFor();
  await checkpoint(kind + '_SENT');
  await link.click();
  await admin.getByText(/변경 내용: Revised/).first().waitFor();
  await visit(admin, '/admin/mail-campaigns');
  await button(admin, 'Synthetic ' + kind + ' · wi059 · 승인됨').click();
  await admin.getByText(/발송사 접수 1건/).waitFor();
  const audit = admin.getByRole('region', {name: '개별 발송 기록'});
  await audit.getByRole('combobox').selectOption('ACCEPTED');
  await audit.getByText(/발송 #\d+ · 회원 #\d+ · 발송사 접수/).waitFor();
  assert.equal(await audit.getByRole('listitem').count(), 1);
  note(kind + ' ACCEPTED 1');
}

async function main() {
  const [port, password] = (await read()).split(' ');
  assert(/^\d{1,5}$/.test(port));
  const {build, preview} = frontend('vite');
  const react = frontend('@vitejs/plugin-react').default;
  const run = process.env.HELD_NOTICE_RUN || 'wi059';
  assert(/^wi\d+(?:-[a-z0-9]+)*$/.test(run));
  const buildDir = path.resolve('build', run);
  assert.equal(await fs.realpath(buildDir), buildDir);
  const outDir = await fs.mkdtemp(path.join(buildDir, 'web-'));
  const config = {
    root, configFile: false, envDir: false, publicDir: false, logLevel: 'error',
    plugins: [react()], resolve: {alias: {'@': path.join(root, 'src')}},
    define: {'import.meta.env.VITE_AUDIO_DOWNLOADS_PAUSED': JSON.stringify('true')},
    build: {outDir, emptyOutDir: false},
    preview: {
      host: '127.0.0.1', port: 19559, strictPort: true,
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
    await publish(admin, 'TERMS');
    await publish(admin, 'PRIVACY');
    await publish(admin, 'ADVERSE_TERMS');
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
