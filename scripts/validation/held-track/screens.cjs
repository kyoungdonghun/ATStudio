// Run only as a child of HeldTrackTest. The browser sees ordinary React and Spring HTTP traffic.
const assert = require('node:assert/strict');
const fs = require('node:fs/promises');
const path = require('node:path');
const {createRequire} = require('node:module');
const {createInterface} = require('node:readline');
const {chromium} = require(process.env.PLAYWRIGHT_MODULE || 'playwright');
const root = path.resolve('frontend');
const frontend = createRequire(path.join(root, 'package.json'));
const origin = 'http://127.0.0.1:19460';
const uncheckedWrites = new Set();
const mutations = [
  /^POST \/api\/auth\/login$/,
  /^POST \/api\/tracks(\/admin\/1\/audio-processing\/retry)?$/,
  /^PUT \/api\/tracks\/1$/,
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


function tone(hz) {
  const buffer = Buffer.alloc(44 + 44100 * 4);
  buffer.write('RIFF');
  buffer.writeUInt32LE(buffer.length - 8, 4);
  buffer.write('WAVEfmt ', 8);
  buffer.writeUInt32LE(16, 16);
  buffer.writeUInt16LE(1, 20);
  buffer.writeUInt16LE(1, 22);
  buffer.writeUInt32LE(44100, 24);
  buffer.writeUInt32LE(88200, 28);
  buffer.writeUInt16LE(2, 32);
  buffer.writeUInt16LE(16, 34);
  buffer.write('data', 36);
  buffer.writeUInt32LE(buffer.length - 44, 40);
  for (let i = 0; i < 88200; i++) buffer.writeInt16LE(Math.round(9000 * Math.sin(i * hz * Math.PI * 2 / 44100)), 44 + i * 2);
  return {name: 'synthetic.wav', mimeType: 'audio/wav', buffer};
}

async function journey(page) {
  const edit = () => visit(page, '/admin/tracks/1/edit');
  const save = () => response(page, 'PUT', /^\/api\/tracks\/1$/, () => button(page, '저장').click());
  const toggle = async stage => {
    if (stage === 'ACTIVE') await edit();
    if (stage === 'RESTORED') {
      await visible(page, '변환 취소');
      assert.equal(await page.locator('#track-edit-title').inputValue(), 'Revised while converting');
    }
    await button(page, '음원 활성 상태').click();
    const reply = await save();
    const body = reply.request().postDataBuffer().toString();
    assert.deepEqual([...body.matchAll(/name="([^"]+)"/g)].map(m => m[1]), ['isActive']);
    await page.waitForLoadState();
    const audio = await page.evaluate(async () => {
      const response = await fetch('/api/tracks/1/stream');
      if (!response.ok) return response.status;
      const context = new OfflineAudioContext(1, 44100, 44100);
      const decoded = await context.decodeAudioData(await response.arrayBuffer());
      return decoded.duration;
    });
    if (stage === 'INACTIVE') assert.equal(audio, 404);
    else assert(audio > 1.9 && audio < 2.1);
    note('Stream ' + stage + ' ' + audio);
    await checkpoint(stage);
  };
  await visit(page, '/admin/tracks/upload');
  await page.locator('input[type=file][multiple]').setInputFiles(tone(440));
  await page.getByPlaceholder('BPM을 입력해주세요').fill('120');
  await page.locator('select[id^=track-upload-tonality]').selectOption({index:1});
  await response(page, 'POST', /^\/api\/tracks$/, () => button(page, '업로드').click(), 201);
  await checkpoint('UPLOAD');
  await edit();
  assert(await button(page, '음원 활성 상태').isDisabled());
  assert.equal(await page.evaluate(async () => (await fetch('/api/tracks/1/stream')).status), 404);
  await response(page, 'POST', /\/audio-processing\/retry$/, () => button(page, '음원 변환 재시도').click(), 202);
  await checkpoint('RETRY');
  await toggle('ACTIVE');
  await edit();
  await page.locator('input[aria-label="오디오 파일"]').setInputFiles(tone(220));
  await save();
  await visible(page, '수정 요청 접수 완료');
  await checkpoint('REPLACEMENT');
  await toggle('INACTIVE');
  await toggle('RESTORED');
}

async function main() {
  const [port, password] = (await read()).split(' ');
  assert(/^\d{1,5}$/.test(port));
  const {build, preview} = frontend('vite');
  const react = frontend('@vitejs/plugin-react').default;
  const buildDir = path.resolve(process.env.HELD_TRACK_BUILD_DIR);
  assert.equal(path.dirname(buildDir), path.resolve('build'));
  assert.equal(await fs.realpath(buildDir), buildDir);
  const outDir = await fs.mkdtemp(path.join(buildDir, 'web-'));
  const config = {
    root, configFile: false, envDir: false, publicDir: false, logLevel: 'error',
    plugins: [react()], resolve: {alias: {'@': path.join(root, 'src')}},
    define: {'import.meta.env.VITE_AUDIO_DOWNLOADS_PAUSED': JSON.stringify('true')},
    build: {outDir, emptyOutDir: false},
    preview: {
      host: '127.0.0.1', port: 19460, strictPort: true,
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
            /^\/api\/(payments|tracks\/\d+\/download)/.test(url.pathname) ||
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
    await journey(admin);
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
  console.error(error.name, error.message.split('\n')[0].slice(0,140), error.stack?.split('\n').filter(line => line.includes('screens.cjs')).join('\n'));
  process.exitCode = 1;
}).finally(() => process.stdin.destroy());
