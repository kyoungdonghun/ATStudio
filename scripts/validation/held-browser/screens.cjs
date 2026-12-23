// Run only as a child of HeldBrowserTest. The browser sees ordinary React and Spring HTTP traffic.
const assert = require('node:assert/strict');
const fs = require('node:fs/promises');
const path = require('node:path');
const {createRequire} = require('node:module');
const {createInterface} = require('node:readline');
const {chromium} = require(process.env.PLAYWRIGHT_MODULE || 'playwright');
const root = path.resolve('frontend');
const frontend = createRequire(path.join(root, 'package.json'));
const origin = 'http://127.0.0.1:19444';
const uncheckedWrites = new Set();
const mutations = [
  /^POST \/api\/auth\/login$/,
  /^POST \/api\/admin\/mail-campaigns$/,
  /^POST \/api\/company-certifications(\/me\/documents)?$/,
  /^PUT \/api\/company-certifications\/\d+$/,
  /^PUT \/api\/users\/me\/(marketing|password)$/,
  /^POST \/api\/whitelist-channels(\/\d+\/request)?$/,
  /^DELETE \/api\/whitelist-channels\/\d+$/,
  /^POST \/api\/admin\/payments\/refunds(\/\d+\/approve)?$/,
  /^PUT \/api\/admin\/settings\/COMPANY_CERT_GUIDE$/,
  /^POST \/api\/admin\/whitelist-channels\/export$/,
  /^PUT \/api\/admin\/whitelist-channels\/\d+\/status$/,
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

async function channelStatus(admin, before, after, label, member) {
  await admin.getByRole('combobox').first().selectOption(before);
  const row = admin.getByRole('row').filter({hasText: 'Synthetic44'});
  await row.locator('select').selectOption(after);
  await row.locator('textarea').fill('Synthetic review');
  await button(row, '저장').click();
  await response(admin, 'PUT', /^\/api\/admin\/whitelist-channels\/\d+\/status$/,
    () => button(admin.getByRole('dialog'), '변경').click());
  await visible(admin, '상태가 저장되었습니다.');
  await member.reload();
  await visible(member.getByRole('article'), label);
  await checkpoint(after);
}

async function channelJourney(member, admin) {
  const memberPath = '/whitelist-channels';
  await visit(member, '/admin/whitelist-channels');
  await member.waitForURL(origin + '/');
  assert.equal(await button(member, 'CSV 내보내기').count(), 0);
  await checkpoint('DENIED');
  await visit(member, memberPath);
  await member.locator('#whitelist-channel-name').fill('Synthetic44');
  await member.locator('#whitelist-channel-url').fill('https://www.youtube.com/@synthetic44');
  await response(member, 'POST', /^\/api\/whitelist-channels$/, () => button(member, '채널 저장').click(), 201);
  await visible(member.getByRole('article'), '저장됨');
  await checkpoint('DRAFT');
  // Two real tabs have both observed the draft before its first submission.
  const stale = await member.context().newPage();
  await visit(stale, memberPath);
  await visible(stale.getByRole('article'), '저장됨');
  for (const page of [member, stale]) {
    await response(page, 'POST', /^\/api\/whitelist-channels\/\d+\/request$/,
      () => button(page, '등록 요청').click());
    await visible(page, '화이트리스트 등록 요청이 접수되었습니다.');
    await checkpoint(page === member ? 'PENDING' : 'STALE');
  }
  await stale.close();
  await visit(admin, '/admin/whitelist-channels');
  await visible(admin.getByRole('row').filter({hasText: 'Synthetic44'}).getByRole('cell').nth(2), '등록 요청');
  await button(admin, 'CSV 내보내기').click();
  const [download] = await Promise.all([
    admin.waitForEvent('download'),
    response(admin, 'POST', /^\/api\/admin\/whitelist-channels\/export$/,
      () => button(admin.getByRole('dialog'), '내보내기').click()),
  ]);
  const csv = await fs.readFile(await download.path());
  assert(csv.includes('Synthetic44') && csv.includes('member@example.invalid'));
  await checkpoint('EXPORTED');
  const redownload = async () => {
    const [again] = await Promise.all([
      admin.waitForEvent('download'),
      response(admin, 'GET', /^\/api\/admin\/whitelist-channels\/exports\/\d+$/,
        () => button(admin, '다시 받기').click()),
    ]);
    return fs.readFile(await again.path());
  };
  const replay = await redownload();
  if (!csv.equals(replay)) {
    // This synthetic row has no commas or quoted text inside the fields. Never print values.
    const split = file => file.toString().trimEnd().split('\n').map(row => row.split(','));
    const [names, original] = split(csv);
    const [, actual] = split(replay);
    for (const [i, name] of names.entries()) {
      if (original[i] !== actual[i]) {
        const places = value => value.match(/\.(\d+)/)?.[1].length ?? 0;
        note('CSV mismatch ' + name + ' decimal places ' + places(original[i]) + ' vs ' + places(actual[i]));
      }
    }
  }
  assert(csv.equals(replay));
  await checkpoint('REDOWNLOADED');
  await channelStatus(admin, 'EXPORTED', 'REGISTERED', '등록 완료', member);
  await button(member, '해제 요청').click();
  await response(member, 'DELETE', /^\/api\/whitelist-channels\/\d+$/,
    () => button(member.getByRole('dialog'), '해제 요청').click(), 204);
  await visible(member, '해제 요청 처리 중');
  await checkpoint('REMOVAL');
  await channelStatus(admin, 'REMOVAL_REQUESTED', 'CANCELLED', '해제 완료', member);
  assert(csv.equals(await redownload()));
  await checkpoint('ARCHIVE');
}

async function preferences(member, admin) {
  await visit(admin, '/admin/settings');
  await admin.locator('textarea').fill('Synthetic guide');
  await response(admin, 'PUT', /^\/api\/admin\/settings\/COMPANY_CERT_GUIDE$/,
    () => button(admin, '저장').click());
  await visible(admin, '설정이 저장되었습니다.');
  await admin.reload();
  assert.equal(await admin.locator('textarea').inputValue(), 'Synthetic guide');
  await checkpoint('SETTINGS');
  await visit(member, '/marketing/preferences');
  for (const [action, label, stage] of [
    ['위 내용에 동의하고 광고 이메일 받기', '수신 동의', 'OPTIN'],
    ['수신 동의 철회', '수신 안 함', 'OPTOUT'],
  ]) {
    await response(member, 'PUT', /^\/api\/users\/me\/marketing$/, () => button(member, action).click());
    await member.reload();
    await visible(member, '현재 상태 · ' + label);
    await checkpoint(stage);
  }
}

async function changePassword(member, password, next, newPage) {
  await visit(member, '/profile');
  await button(member.locator('nav'), '비밀번호 변경').click();
  const fields = member.locator('input[type=password]');
  for (const [i, value] of [password, next, next].entries()) await fields.nth(i).fill(value);
  await response(member, 'PUT', /^\/api\/users\/me\/password$/,
    () => button(member, '비밀번호 변경').last().click(), 204);
  await visible(member, '비밀번호가 변경되었습니다.');
  await checkpoint('PASSWORD');
  const fresh = await newPage();
  await login(fresh, 'member', password, true);
  await login(fresh, 'member', next);
  await visit(fresh, '/profile');
  await fresh.getByRole('heading', {level: 1, name: '내 계정'}).waitFor();
  await checkpoint('LOGIN');
}

async function refundReview(admin) {
  const open = async page => {
    await visit(page, '/admin/payments');
    await button(page, '환불').first().click();
  };
  await open(admin);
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
  await open(stale);
  for (const page of [admin, stale]) {
    await page.getByPlaceholder('승인/실행 메모').fill('Synthetic review');
    await button(page, '승인').click();
  }
  for (const page of [admin, stale]) {
    await response(page, 'POST', /^\/api\/admin\/payments\/refunds\/\d+\/approve$/,
      () => button(page.getByRole('dialog'), '승인').click(), page === stale ? 400 : 200);
    await visible(page, page === stale ? '환불 요청을 승인하지 못했습니다.' : '환불 요청이 승인되었습니다.');
    if (page === stale) {
      await open(page);
      await button(page, '승인').waitFor();
      assert(await button(page, '승인').isDisabled());
    }
    await checkpoint(page === stale ? 'APPROVAL_REJECTED' : 'REFUND_APPROVED');
  }
}

async function certification(business, admin) {
  const document = name => ({
    name, mimeType: 'application/pdf',
    buffer: Buffer.from('%PDF-1.7\n% ' + name + '\n1 0 obj\n<<>>\nendobj\n%%EOF\n'),
  });
  await visit(business, '/company-certification/apply');
  await visible(business, 'Synthetic guide');
  await business.locator('input[type=file]').setInputFiles(document('synthetic.pdf'));
  await response(business, 'POST', /^\/api\/company-certifications$/,
    () => button(business, '신청하기').click(), 201);
  await visible(business, '심사중');
  await checkpoint('APPLIED');
  for (const review of ['보완 요청', '승인']) {
    await visit(admin, '/admin/company-certifications');
    await button(admin, '상세').click();
    await visible(admin.getByRole('dialog'), review === '승인' ? 'revision.pdf' : 'synthetic.pdf');
    await button(admin.getByRole('dialog'), review).click();
    const modal = admin.getByRole('dialog', {name: review + ' 처리'});
    if (review === '보완 요청') {
      await button(modal, review).click();
      await visible(modal, '보완 요청 사유를 입력해주세요.');
      await checkpoint('MISSING_REASON');
    }
    await modal.locator('textarea').fill('Synthetic review');
    await response(admin, 'PUT', /^\/api\/company-certifications\/\d+$/, () => button(modal, review).click());
    await business.reload();
    await visible(business, review);
    await visible(business, 'Synthetic review');
    await checkpoint(review === '승인' ? 'CERTIFIED' : 'REVISION');
    if (review === '보완 요청') {
      await business.locator('input[type=file]').setInputFiles(document('revision.pdf'));
      await response(business, 'POST', /^\/api\/company-certifications\/me\/documents$/,
        () => button(business, '보완 서류 제출').click());
      await visible(business, '심사중');
      await checkpoint('RESUBMITTED');
    }
  }
}

// Draft only. The allowlist excludes publication, dispatch and all schedule changes.
async function draft(admin) {
  await visit(admin, '/admin/mail-campaigns');
  const date = days => new Date(Date.now() + days * 86400000).toISOString().slice(0, 10);
  for (const [name, value] of Object.entries({
    title: 'Synthetic terms', revision: 'wi048', reason: 'Test',
    beforeText: 'Original', afterText: 'Revised', options: 'Read',
    sendOn: date(2), effectiveOn: date(7),
  })) await admin.locator('input[name=' + name + ']').fill(value);
  const save = () => button(admin, '초안 저장 및 대상 확인').click();
  await response(admin, 'POST', /^\/api\/admin\/mail-campaigns$/, save, 201);
  await visible(admin.getByRole('region', {name: '캠페인 검토'}), 'Synthetic terms');
  await checkpoint('MAIL_DRAFT');
  await response(admin, 'POST', /^\/api\/admin\/mail-campaigns$/, save, 409);
  await visible(admin, '이미 등록한 캠페인 버전입니다.');
  await admin.reload();
  await button(admin, 'Synthetic terms · wi048 · 초안').waitFor();
  await checkpoint('DUPLICATE_DRAFT');
}

async function main() {
  const [port, password, next] = (await read()).split(' ');
  assert(/^\d{1,5}$/.test(port));
  const {build, preview} = frontend('vite');
  const react = frontend('@vitejs/plugin-react').default;
  const buildDir = path.resolve('build/wi044');
  assert.equal(await fs.realpath(buildDir), buildDir);
  const outDir = await fs.mkdtemp(path.join(buildDir, 'web-'));
  const config = {
    root, configFile: false, envDir: false, publicDir: false, logLevel: 'error',
    plugins: [react()], resolve: {alias: {'@': path.join(root, 'src')}},
    define: {'import.meta.env.VITE_AUDIO_DOWNLOADS_PAUSED': JSON.stringify('true')},
    build: {outDir, emptyOutDir: false},
    preview: {
      host: '127.0.0.1', port: 19444, strictPort: true,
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
    const member = await newPage(), admin = await newPage();
    await login(member, 'member', password);
    await login(admin, 'operator', password);
    await channelJourney(member, admin);
    await preferences(member, admin);
    await changePassword(member, password, next, newPage);
    await refundReview(admin);
    const business = await newPage();
    await login(business, 'business', password);
    await certification(business, admin);
    await draft(admin);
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
