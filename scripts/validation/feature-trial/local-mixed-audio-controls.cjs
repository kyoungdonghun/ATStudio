'use strict';
const assert = require('node:assert/strict');
const { once } = require('node:events');
const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');
const { spawn } = require('node:child_process');
const { setTimeout: sleep } = require('node:timers/promises');
const { Limits, origin } = require('./local-mixed-audio.cjs');

async function controls() {
  assert.equal(origin('http://127.0.0.1:15473'), 'http://127.0.0.1:15473');
  for (const value of ['https://example.invalid', 'http://localhost:1099',
    'http://127.0.0.1:15473/path', 'http://user@127.0.0.1:15473']) {
    assert.throws(() => origin(value));
  }
  const sized = new Limits(100, 1000);
  try {
    const first = sized.reserve(60);
    first(50);
    const second = sized.reserve(45);
    assert.throws(() => sized.reserve(6), /byte-budget/);
    assert.throws(() => sized.reserve(1), /byte-budget/);
    second(20);
    assert.equal(sized.charged, 70);
    assert.equal(sized.requests, 2);
    assert.equal(sized.reserved, 0);
  } finally { sized.close(); }
  const timed = new Limits(100, 20);
  try {
    const pending = sleep(5000, undefined, { signal: timed.controller.signal });
    await assert.rejects(pending, { name: 'AbortError' });
    assert.throws(() => timed.reserve(1), /deadline/);
  } finally { timed.close(); }
  const folder = fs.mkdtempSync(path.join(os.tmpdir(), 'ats-capacity-stop-'));
  const marker = path.join(folder, 'stop');
  const manual = new Limits(100, 1000, marker);
  try {
    const stopped = once(manual.controller.signal, 'abort');
    fs.writeFileSync(marker, '', { flag: 'wx' });
    await stopped;
    assert.throws(() => manual.reserve(1), /operator-stop/);
  } finally {
    manual.close();
    fs.unlinkSync(marker);
    fs.rmdirSync(folder);
  }
  console.log('PASS loopback check, byte reserve including in-flight work, deadline and operator stop');
}

async function liveStop(config) {
  const folder = fs.mkdtempSync(path.join(os.tmpdir(), 'ats-capacity-control-'));
  const marker = path.join(folder, 'stop');
  const child = spawn(process.execPath, [path.join(__dirname, 'local-mixed-audio.cjs'),
    config, marker], { stdio: ['ignore', 'pipe', 'pipe'], windowsHide: true });
  const watchdog = setTimeout(() => child.kill(), 45_000);
  let out = '', err = '', stoppedAt;
  child.stdout.on('data', b => { out += b.toString(); });
  child.stderr.on('data', b => {
    err += b.toString();
    if (!stoppedAt && err.includes('LOCAL_DOWNLOAD_FIRST_BYTES')) {
      stoppedAt = performance.now();
      fs.writeFileSync(marker, '', { flag: 'wx' });
    }
  });
  try {
    const [code] = await once(child, 'close');
    assert.ok(stoppedAt, 'first original bytes never observed');
    assert.equal(code, 1);
    assert.ok(err.includes('LOCAL_REHEARSAL_FAILED: operator-stop'));
    assert.ok(!out.includes('"result": "PASS"'));
    const ms = Math.round(performance.now() - stoppedAt);
    assert.ok(ms < 5000, 'stop and browser cleanup took over 5 s');
    console.log('PASS original download interrupted; client and browser exited in ' + ms + ' ms');
  } finally {
    clearTimeout(watchdog);
    if (fs.existsSync(marker)) fs.unlinkSync(marker);
    fs.rmdirSync(folder);
  }
}

controls().then(() => process.argv[2] ? liveStop(path.resolve(process.argv[2])) : undefined)
  .catch(error => { console.error(error.message); process.exitCode = 1; });
