// Run only as a child of HeldSubscriptionTest. The browser sees ordinary React and Spring HTTP traffic.
const assert = require('node:assert/strict');
const fs = require('node:fs/promises');
const path = require('node:path');
const {createRequire} = require('node:module');
const {createInterface} = require('node:readline');
const {chromium} = require(process.env.PLAYWRIGHT_MODULE || 'playwright');
const root = path.resolve('frontend');
const frontend = createRequire(path.join(root, 'package.json'));
const origin = 'http://127.0.0.1:19458';
const uncheckedWrites = new Set();
const mutations = [
  /^POST \/api\/auth\/login$/,
  /^PUT \/api\/user-subscriptions\/me$/,
  /^POST \/api\/admin\/user-subscription-corrections(\/preview|\/1\/(approve|execute))?$/,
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

async function change(page) {
  await visit(page, '/subscriptions/manage');
  const submit = async (action, next = 99000, today = 0) => {
    const reply = await response(page, 'PUT', /^\/api\/user-subscriptions\/me$/, action);
    const body = reply.request().postDataJSON();
    assert.equal(body.quotedAmount, next);
    assert.equal(body.quotedProratedAmount, today);
  };
  const select = name => page.getByRole('button', {name}).click();
  await button(page, '연간').click();
  await select(/스탠다드/);
  await submit(() => button(page, '다음 결제일부터 주기 변경').click());
  await checkpoint('YEARLY');
  await visit(page, '/subscriptions/manage');
  await button(page, '월간').click();
  await select(/디럭스/);
  await button(page, '차액 결제 후 변경').click();
  await submit(() => button(page, '8,700원 결제 및 변경 확정').click(), 18900, 8700);
  await checkpoint('UPGRADED');
  await visit(page, '/subscriptions/manage');
  await button(page, '연간').click();
  await select(/스탠다드/);
  await submit(() => button(page, '다음 결제일부터 변경 예약').click());
  await checkpoint('DOWNGRADE');
}

async function correct(page, today) {
  await visit(page, '/admin/user-subscriptions');
  const click = label => button(page, label).click();
  await click('구독 이용권 조정');
  await page.getByText(/회원에게 보낼 변경 알림을 등록합니다/).waitFor();
  await page.locator('#correction-status').selectOption('EXPIRED');
  await page.locator('#correction-expires').fill(today);
  await page.getByRole('checkbox', {name: /대기 중인 플랜/}).check();
  await page.getByRole('checkbox', {name: /로컬 자동 갱신/}).check();
  await page.locator('#correction-reason').fill('Synthetic adjustment');
  await response(page, 'POST', /corrections\/preview$/, () => click('미리보기'));
  await response(page, 'POST', /corrections$/, () => click('요청 생성'));
  await checkpoint('REQUESTED');
  await click('승인 단계로 이동');
  await response(page, 'POST', /corrections\/1\/approve$/, () => click('승인 확정'));
  await checkpoint('APPROVED');
  await click('실행 확인');
  const confirm = page.getByLabel('실행 확인 문구', {exact:true});
  await confirm.fill('wrong');
  assert(await button(page, '구독 이용권 조정 실행').isDisabled());
  await confirm.fill('구독 이용권 조정 실행');
  await response(page, 'POST', /corrections\/1\/execute$/, () => click('구독 이용권 조정 실행'));
  await checkpoint('SUCCEEDED');
}

async function main() {
  const [port, password, today] = (await read()).split(' ');
  assert(/^\d{1,5}$/.test(port));
  const {build, preview} = frontend('vite');
  const react = frontend('@vitejs/plugin-react').default;
  const buildDir = path.resolve(process.env.HELD_SUBSCRIPTION_BUILD_DIR);
  assert.equal(path.dirname(buildDir), path.resolve('build'));
  assert.equal(await fs.realpath(buildDir), buildDir);
  const outDir = await fs.mkdtemp(path.join(buildDir, 'web-'));
  const config = {
    root, configFile: false, envDir: false, publicDir: false, logLevel: 'error',
    plugins: [react()], resolve: {alias: {'@': path.join(root, 'src')}},
    define: {'import.meta.env.VITE_AUDIO_DOWNLOADS_PAUSED': JSON.stringify('true')},
    build: {outDir, emptyOutDir: false},
    preview: {
      host: '127.0.0.1', port: 19458, strictPort: true,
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
            /^\/api\/(tracks\/\d+\/(stream|download))/.test(url.pathname) ||
            (req.method() !== 'GET' && !mutations.some(re => re.test(req.method() + ' ' + url.pathname)))) {
          blocked++;
          return route.abort();
        }
        if (req.method() !== 'GET') uncheckedWrites.add(req);
        return route.continue();
      });
      return context.newPage();
    };
    const member = await newPage();
    await login(member, 'member', password);
    await change(member);
    const admin = await newPage();
    await login(admin, 'operator', password);
    await correct(admin, today);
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
