// Run only as a child of HeldRecoveryTest. The browser sees ordinary React and Spring HTTP traffic.
const assert = require('node:assert/strict');
const fs = require('node:fs/promises');
const path = require('node:path');
const {createRequire} = require('node:module');
const {createInterface} = require('node:readline');
const {chromium} = require(process.env.PLAYWRIGHT_MODULE || 'playwright');
const root = path.resolve('frontend');
const frontend = createRequire(path.join(root, 'package.json'));
const origin = 'http://127.0.0.1:19453';
const uncheckedWrites = new Set();
const mutations = [
  /^POST \/api\/auth\/login$/,
  /^POST \/api\/auth\/(resend-verification|forgot-password|reset-password)$/,
];
const lines = createInterface({input: process.stdin, terminal: false})[Symbol.asyncIterator]();
const read = async () => (await lines.next()).value;
const button = (scope, name) => scope.getByRole('button', {name, exact: true});
const visible = (scope, text) => scope.getByText(text, {exact: true}).waitFor();
const visit = (page, path) => page.goto(origin + path);
const note = text => console.log('UI ' + text);
const checkpoint = async (name, link = false) => {
  console.log(name);
  const value = await read();
  if (!link) return assert(value === 'ok');
  assert(new URL(value).origin === origin);
  return value;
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

async function login(page, name, password, rejected = false) {
  await visit(page, '/login');
  await page.locator('#login-email').fill(name + '@example.invalid');
  await page.locator('#login-password').fill(password);
  await response(page, 'POST', /^\/api\/auth\/login$/, () => button(page, '로그인').click(), rejected ? 401 : 200);
  if (!rejected) await page.waitForURL(url => url.pathname !== '/login');
}


async function recovery(newPage, password, next) {
  const page = await newPage();
  const resend = async stage => {
    await visit(page, '/email-verify');
    const account = stage === 'ABSENT' ? 'missing' : 'member';
    await page.locator('#resend-email').fill(account + '@example.invalid');
    const reply = await response(page, 'POST', /^\/api\/auth\/resend-verification$/,
      () => button(page, '인증 메일 다시 요청').click(), 204);
    assert((reply.headers()['content-length'] ?? '0') === '0');
    await visible(page, '인증 대기 중인 계정이면 메일을 받을 수 있습니다. 최근 요청했다면 1분 후 다시 시도해 주세요.');
    return checkpoint(stage, stage === 'RESENT');
  };
  await resend('ABSENT');
  await resend('RESEND_UNCONFIRMED');
  await resend('COOLDOWN');
  const verification = await resend('RESENT');
  await response(page, 'GET', /^\/api\/auth\/verify-email$/, () => page.goto(verification));
  await visible(page, '이메일 인증이 완료되었습니다.');
  await checkpoint('VERIFIED');
  await resend('ALREADY_VERIFIED');
  await login(await newPage(), 'member', password);
  await checkpoint('SIGNED_IN');

  let generic;
  const forgot = async stage => {
    await visit(page, '/login');
    await page.getByRole('link', {name: '비밀번호 찾기', exact: true}).click();
    const account = stage === 'UNKNOWN' ? 'missing' : 'member';
    await page.locator('#reset-email').fill(account + '@example.invalid');
    const reply = await response(page, 'POST', /^\/api\/auth\/forgot-password$/,
      () => button(page, '재설정 링크 발송').click());
    await visible(page, '비밀번호 재설정 요청을 접수했습니다.');
    const body = await reply.text();
    assert(JSON.parse(body).message === '비밀번호 재설정 요청을 접수했습니다.');
    if (stage === 'UNKNOWN') generic = body;
    else assert(body === generic);
    return checkpoint(stage, stage !== 'UNKNOWN' && stage !== 'RESET_UNCONFIRMED');
  };
  const change = async (link, stage, status) => {
    await page.goto(link);
    const input = stage === 'CHANGED' ? next : password;
    await page.locator('#new-password').fill(input);
    await page.locator('#confirm-password').fill(input);
    const reply = await response(page, 'POST', /^\/api\/auth\/reset-password$/,
      () => button(page, '비밀번호 변경').click(), status);
    if (status === 200) await visible(page, '비밀번호가 성공적으로 변경되었습니다.');
    else {
      const result = await reply.json();
      assert(result.errorCode === (status === 401 ? 'TOKEN_EXPIRED' : 'INVALID_TOKEN'));
      await visible(page, status === 401
        ? '비밀번호 재설정에 실패했습니다. 링크를 확인하고 다시 시도해주세요.'
        : '유효하지 않거나 만료된 재설정 링크입니다.');
    }
    await checkpoint(stage);
  };

  await forgot('UNKNOWN');
  await change(await forgot('EXPIRY_SETUP'), 'EXPIRED', 401);
  const previous = await forgot('REQUESTED');
  await forgot('RESET_UNCONFIRMED');
  const current = await forgot('REPLACED');
  await change(previous, 'SUPERSEDED', 400);
  await page.goto(current);
  await page.locator('#new-password').fill(next);
  await page.locator('#confirm-password').fill(password);
  await button(page, '비밀번호 변경').click();
  await visible(page, '비밀번호가 일치하지 않습니다.');
  assert.equal(uncheckedWrites.size, 0);
  await checkpoint('MISMATCH');
  await change(current, 'CHANGED', 200);
  await change(current, 'REUSED', 400);

  const fresh = await newPage();
  await login(fresh, 'member', password, true);
  await visible(fresh, '이메일 또는 비밀번호가 일치하지 않습니다.');
  await checkpoint('OLD_LOGIN');
  await login(fresh, 'member', next);
  await visit(fresh, '/profile');
  await fresh.getByRole('heading', {level: 1, name: '내 계정'}).waitFor();
  await checkpoint('NEW_LOGIN');
}

async function main() {
  const [port, password, next] = (await read()).split(' ');
  assert(/^\d{1,5}$/.test(port));
  const {build, preview} = frontend('vite');
  const react = frontend('@vitejs/plugin-react').default;
  const buildDir = path.resolve('build/wi056');
  assert.equal(await fs.realpath(buildDir), buildDir);
  const outDir = await fs.mkdtemp(path.join(buildDir, 'web-'));
  const config = {
    root, configFile: false, envDir: false, publicDir: false, logLevel: 'silent',
    plugins: [react()], resolve: {alias: {'@': path.join(root, 'src')}},
    define: {'import.meta.env.VITE_AUDIO_DOWNLOADS_PAUSED': JSON.stringify('true')},
    build: {outDir, emptyOutDir: false},
    preview: {
      host: '127.0.0.1', port: 19453, strictPort: true,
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
    await recovery(newPage, password, next);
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
  console.error('UI failed at', error.stack?.match(/screens\.cjs:\d+:\d+/g));
  process.exitCode = 1;
}).finally(() => process.stdin.destroy());
