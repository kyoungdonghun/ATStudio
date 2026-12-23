// Disposable pilot fixture only. Node 22+, Playwright and a local Chrome.
'use strict';
const assert = require('node:assert/strict');
const fs = require('node:fs');
const http = require('node:http');
const os = require('node:os');
const path = require('node:path');
const { createHash, randomUUID } = require('node:crypto');
const { setTimeout: sleep } = require('node:timers/promises');
const { once } = require('node:events');

const MiB = 1024 * 1024;
const cap = 256 * MiB;
const timeCap = 300_000;
const clock = () => Math.round(performance.now());
const hash = bytes => createHash('sha256').update(bytes).digest('hex');

class Limits {
  constructor(maxBytes, maxMs, stopFile) {
    this.max = maxBytes;
    this.charged = 0;
    this.reserved = 0;
    this.requests = 0;
    this.controller = new AbortController();
    this.deadline = setTimeout(() => this.stop('deadline'), maxMs);
    if (stopFile) {
      this.poll = setInterval(() => { if (fs.existsSync(stopFile)) this.stop('operator-stop'); }, 30);
    }
  }
  stop(reason) {
    if (!this.controller.signal.aborted) this.controller.abort(new Error(reason));
  }
  reserve(size) {
    this.controller.signal.throwIfAborted();
    if (this.charged + this.reserved + size > this.max) {
      this.stop('byte-budget');
      this.controller.signal.throwIfAborted();
    }
    this.reserved += size;
    this.requests++;
    return used => {
      this.reserved -= size;
      this.charged += used;
      if (used > size) {
        this.stop('response-limit');
        this.controller.signal.throwIfAborted();
      }
    };
  }
  close() {
    clearInterval(this.poll);
    clearTimeout(this.deadline);
    this.stop('finished');
  }
}

function origin(raw) {
  const url = new URL(raw);
  assert.equal(url.protocol, 'http:');
  assert.equal(url.hostname, '127.0.0.1');
  assert.ok(url.port && !url.username && !url.password && url.href === url.origin + '/');
  return url.origin;
}

async function run(configFile, stopFile) {
  configFile = fs.realpathSync(configFile);
  const fixture = path.dirname(configFile);
  assert.equal(path.dirname(fixture), fs.realpathSync(os.tmpdir()), 'expected disposable target directory');
  assert.match(path.basename(fixture), /^ats-local-load-[\w-]+$/);
  assert.equal(path.basename(configFile), 'client.json');
  const cfg = JSON.parse(fs.readFileSync(configFile, 'utf8').replace(/^\uFEFF/, ''));
  const base = origin(cfg.baseUrl);
  assert.ok(Number.isSafeInteger(cfg.trackId) && cfg.trackId > 0);
  const audioRoot = path.join(fixture, 'public', 'tracks', 'audio');
  assert.equal(fs.realpathSync(cfg.expectedOriginalPath), path.join(audioRoot, 'rehearsal.wav'));
  assert.equal(fs.realpathSync(cfg.expectedStreamPath), path.join(audioRoot, 'rehearsal.mp3'));
  assert.notEqual(path.resolve(stopFile), path.resolve(cfg.stopFile), 'client stop and target shutdown must differ');
  const fixtureSize = fs.statSync(cfg.expectedOriginalPath).size;
  assert.ok(fixtureSize >= 4 * MiB && fixtureSize <= 24 * MiB);
  const wav = fs.readFileSync(cfg.expectedOriginalPath);
  assert.equal(wav.toString('ascii', 0, 4), 'RIFF');
  const streamSize = fs.statSync(cfg.expectedStreamPath).size;
  assert.ok(streamSize > 0 && streamSize < 8 * MiB);
  if (fs.existsSync(stopFile)) throw new Error('stop file already present');
  const limits = new Limits(cap, timeCap, stopFile);
  const signal = limits.controller.signal;
  const interrupt = () => limits.stop('operator-stop');
  process.on('SIGINT', interrupt);
  process.on('SIGTERM', interrupt);
  let browser, mediaServer;
  const metrics = { routes: [], mediaRequests: 0, mediaBytes: 0 };
  const stream = '/api/tracks/' + cfg.trackId + '/stream';
  const original = '/api/tracks/' + cfg.trackId + '/download';
  const defaultHeaders = { 'Accept-Encoding': 'identity', 'X-ATStudio-Client-IP': '192.0.2.55' };
  let reportFault;
  const crashed = new Promise((_, reject) => { reportFault = reject; });
  crashed.catch(() => {});
  signal.addEventListener('abort', () => reportFault(signal.reason), { once: true });

  // Reserve the entire possible response, outgoing body and a header allowance
  // before admission. The receipt reports payload separately from that allowance.
  async function request(route, { label, body, headers = {}, max = MiB, status = 200, pace = false } = {}) {
    const sent = body?.length || 0;
    const settle = limits.reserve(sent + max + 8192);
    const start = clock();
    let received = 0;
    try {
      const res = await fetch(base + route, { method: body ? 'POST' : 'GET', redirect: 'error', signal,
        headers: { ...defaultHeaders, ...headers }, body });
      assert.equal(res.status, status, label + ' status ' + res.status);
      const chunks = [];
      for await (const chunk of res.body) {
        if (pace && received === 0) process.stderr.write('LOCAL_DOWNLOAD_FIRST_BYTES\n');
        received += chunk.byteLength;
        assert.ok(received <= max, label + ' body exceeds reserve');
        chunks.push(chunk);
        if (pace) {
          const delay = start + received / MiB * 1000 - clock();
          if (delay > 0) await sleep(delay, undefined, { signal });
        }
      }
      const end = clock();
      metrics.routes.push({ label, ms: end - start, sent, received, status });
      return { bytes: Buffer.concat(chunks), start, end };
    } finally {
      settle(sent + received + 8192);
    }
  }
  const read = async (route, options) => JSON.parse((await request(route, options)).bytes);
  const admin = { Authorization: 'Bearer ' + cfg.adminToken };
  const member = { Authorization: 'Bearer ' + cfg.memberToken };
  try {
    for (const [label, url, match] of [
      ['list', '/api/tracks?size=10', true],
      ['search', '/api/tracks?keyword=' + encodeURIComponent(cfg.searchTerm || 'Rehearsal'), true],
      ['absent-search', '/api/tracks?keyword=no-match-' + randomUUID(), false],
    ]) {
      const result = await read(url, { label });
      assert.equal(result.dataList.some(t => t.id === cfg.trackId), match, label);
    }
    // Only the instrumented media element uses this streaming forwarder. Preserve
    // ranges, status, length and bytes; downstream close cancels its upstream GET.
    const pendingMedia = new Set();
    mediaServer = http.createServer((req, res) => {
      if (req.url === '/' && req.method === 'GET') {
        res.writeHead(200, { 'Content-Type': 'text/html', 'Cache-Control': 'no-store' });
        return res.end('<!doctype html><title>Local audio rehearsal</title><audio></audio>');
      }
      if (req.url.split('?')[0] !== '/audio' || req.method !== 'GET') { res.writeHead(404); return res.end(); }
      const local = new AbortController();
      const cleanup = () => local.abort();
      res.on('close', cleanup);
      async function forward() {
        const settle = limits.reserve(streamSize + 8192);
        let received = 0;
        try {
          const h = { ...defaultHeaders };
          if (req.headers.range) h.Range = req.headers.range;
          const scoped = AbortSignal.any([signal, local.signal]);
          const response = await fetch(base + stream, { headers: h, signal: scoped, redirect: 'error' });
          assert.ok([200, 206].includes(response.status), 'stream status ' + response.status);
          if (h.Range) assert.equal(response.status, 206);
          const out = {};
          for (const key of ['content-type', 'content-length', 'content-range', 'accept-ranges']) {
            if (response.headers.has(key)) out[key] = response.headers.get(key);
          }
          res.writeHead(response.status, out);
          metrics.mediaRequests++;
          for await (const chunk of response.body) {
            received += chunk.byteLength;
            assert.ok(received <= streamSize);
            if (!res.write(chunk)) await once(res, 'drain', { signal: scoped });
          }
          res.end();
        } catch (error) {
          if (!local.signal.aborted && !signal.aborted) reportFault(error);
          res.destroy();
        } finally {
          res.off('close', cleanup);
          metrics.mediaBytes += received;
          settle(received + 8192);
        }
      }
      const done = forward().catch(reportFault);
      pendingMedia.add(done);
      done.finally(() => pendingMedia.delete(done));
    });
    mediaServer.listen(0, '127.0.0.1');
    await once(mediaServer, 'listening');
    const mediaOrigin = 'http://127.0.0.1:' + mediaServer.address().port;
    const { chromium } = require(process.env.PLAYWRIGHT_MODULE || 'playwright');
    browser = await chromium.launch({ executablePath: process.env.CHROME_PATH, headless: true,
      args: ['--disable-background-networking','--disable-component-update','--autoplay-policy=no-user-gesture-required'] });
    const context = await browser.newContext({ serviceWorkers: 'block' });
    await context.route('**/*', route => {
      const u = new URL(route.request().url());
      return u.origin === mediaOrigin && ['/', '/audio'].includes(u.pathname)
        ? route.continue() : route.abort();
    });
    const page = await context.newPage();
    await page.goto(mediaOrigin);
    async function startPlayback() {
      return page.evaluate(async () => {
        const a = document.querySelector('audio');
        clearInterval(window.playbackProbe);
        a.pause(); a.removeAttribute('src'); a.load();
        const state = { playing: false, plannedSeek: false, waiting: 0, stalled: 0, longestNoAdvanceMs: 0 };
        let previousPosition = a.currentTime;
        let lastAdvance = performance.now();
        window.playbackProbe = setInterval(() => {
          const now = performance.now();
          if (!state.playing || a.paused || a.seeking || state.plannedSeek || a.currentTime > previousPosition + .01) {
            lastAdvance = now;
          } else {
            state.longestNoAdvanceMs = Math.max(state.longestNoAdvanceMs, Math.round(now - lastAdvance));
          }
          previousPosition = a.currentTime;
        }, 150);
        a.onplaying = () => { state.playing = true; };
        a.onwaiting = () => { if (state.playing && !state.plannedSeek && !a.seeking) state.waiting++; };
        a.onstalled = () => { if (state.playing && !state.plannedSeek) state.stalled++; };
        window.observed = state;
        const start = performance.now();
        a.src = '/audio?run=' + start;
        await a.play();
        return Math.round(performance.now() - start);
      });
    }
    async function seek() {
      return page.evaluate(async () => {
        const a = document.querySelector('audio');
        const target = a.duration / 2;
        if (!(target > 5)) throw new Error('media duration');
        const start = performance.now();
        window.observed.plannedSeek = true;
        const done = new Promise(resolve => a.addEventListener('seeked', resolve, { once: true }));
        a.currentTime = target;
        await done;
        while (a.currentTime < target + 0.08) await new Promise(r => setTimeout(r, 15));
        window.observed.plannedSeek = false;
        return Math.round(performance.now() - start);
      });
    }
    const baselineStartMs = await Promise.race([startPlayback(), crashed]);
    const baselineSeekMs = await Promise.race([seek(), crashed]);
    await page.evaluate(() => document.querySelector('audio').pause());
    const download = request(original, { label: 'download', headers: member, max: fixtureSize, pace: true });
    download.catch(reportFault);
    const mixedStartMs = await Promise.race([startPlayback(), crashed]);
    const beginPosition = await page.evaluate(() => document.querySelector('audio').currentTime);
    const boundary = 'ATS' + randomUUID();
    const fields = { title: 'Loopback conversion ' + randomUUID(), bpm: '90', tonality: 'C' };
    const parts = Object.entries(fields).map(([key, value]) => Buffer.from(
      '--' + boundary + '\r\nContent-Disposition: form-data; name="' + key + '"\r\n\r\n' + value + '\r\n'));
    parts.push(Buffer.from('--' + boundary + '\r\nContent-Disposition: form-data; name="audioFile"; filename="synthetic.wav"\r\nContent-Type: audio/wav\r\n\r\n'),
      wav, Buffer.from('\r\n--' + boundary + '--\r\n'));
    const upload = await request('/api/tracks', { label: 'upload', body: Buffer.concat(parts), status: 201,
      headers: { ...admin, 'Content-Type': 'multipart/form-data; boundary=' + boundary } });
    const track = JSON.parse(upload.bytes).data;
    assert.ok(Number.isSafeInteger(track.id) && track.id !== cfg.trackId);
    const states = [];
    function observe(state) {
      if (state && state !== states.at(-1)?.state) states.push({ state, at: clock() });
    }
    observe(track.audioProcessing?.state);
    const offset = Math.floor(streamSize / 2);
    let observedSeekStart, seeking, sample;
    const processing = '/api/tracks/admin/' + track.id + '/audio-processing';
    let processingReply;
    do {
      processingReply = (await read(processing, { label: 'processing', headers: admin })).data;
      observe(processingReply.state);
      assert.ok(['READY', 'PENDING', 'PROCESSING'].includes(processingReply.state));
      if (!seeking && processingReply.state === 'PROCESSING') {
        observedSeekStart = clock();
        seeking = seek();
        seeking.catch(reportFault);
        sample = request(stream, { label: 'midpoint-range', status: 206, max: 4096,
          headers: { Range: 'bytes=' + offset + '-' + (offset + 4095) } });
        sample.catch(reportFault);
      }
      if (processingReply.state !== 'READY') await sleep(125, undefined, { signal });
    } while (processingReply.state !== 'READY');
    const ready = clock();
    assert.equal(processingReply.streamReady, true);
    assert.ok(seeking && sample, 'processing interval not observed for concurrent seek');
    const [file, mixedSeekMs, range] = await Promise.race([Promise.all([download, seeking, sample]), crashed]);
    assert.equal(hash(file.bytes), hash(wav), 'original digest');
    assert.deepEqual(range.bytes, fs.readFileSync(cfg.expectedStreamPath).subarray(offset, offset + 4096));
    const play = await page.evaluate(() => {
      const a = document.querySelector('audio');
      const metrics = { position: a.currentTime, duration: a.duration, active: !a.paused && !a.ended,
        waiting: window.observed.waiting, stalled: window.observed.stalled,
        longestNoAdvanceMs: window.observed.longestNoAdvanceMs };
      clearInterval(window.playbackProbe);
      a.pause(); a.removeAttribute('src'); a.load();
      return metrics;
    });
    assert.ok(play.active && play.position > play.duration / 2 + 0.08 && beginPosition < play.duration / 2);
    assert.equal(play.waiting, 0, 'unexpected waiting after playback');
    assert.equal(play.stalled, 0, 'unexpected stall after playback');
    assert.ok(play.longestNoAdvanceMs < 750, 'playback stopped advancing');
    assert.ok(states.some(s => s.state !== 'READY'), 'conversion transition not witnessed');
    const overlapMs = Math.min(file.end, ready) - Math.max(file.start, upload.start);
    assert.ok(overlapMs > 0 && observedSeekStart >= file.start && observedSeekStart < file.end);
    await Promise.all([...pendingMedia]);
    signal.throwIfAborted();
    const pollCount = metrics.routes.filter(r => r.label === 'processing').length;
    const summary = { result: 'PASS', baselineStartMs, baselineSeekMs, mixedStartMs, mixedSeekMs,
      postSeekPositionSeconds: Math.round(play.position * 100) / 100, durationSeconds: Math.round(play.duration),
      unexpectedWaiting: play.waiting, stalled: play.stalled,
      longestObservedNoAdvanceMs: play.longestNoAdvanceMs, originalSHA256Matched: true,
      conversionStates: states.map(s => s.state), uploadThroughReadyMs: ready - upload.start,
      acceptedThroughReadyMs: ready - upload.end, downloadAndUploadThroughReadyOverlapMs: overlapMs,
      observedProcessingToReadyMs: ready - observedSeekStart,
      rangeFinishedBeforeReady: range.end <= ready, processingPolls: pollCount,
      mediaRequests: metrics.mediaRequests, mediaBodyBytes: metrics.mediaBytes,
      routes: metrics.routes.filter(r => r.label !== 'processing'),
      applicationRequestBodyBytes: metrics.routes.reduce((s, r) => s + r.sent, 0),
      applicationResponseBodyBytes: metrics.routes.reduce((s, r) => s + r.received, metrics.mediaBytes),
      requests: limits.requests, meteredBytesIncludingPerRequestReserve: limits.charged,
      downloadClientPaceBytesPerSecond: MiB };
    return summary;
  } catch (error) {
    if (signal.aborted) throw signal.reason;
    throw error;
  } finally {
    limits.close();
    if (browser) await browser.close();
    if (mediaServer?.listening) { mediaServer.closeAllConnections(); await new Promise(resolve => mediaServer.close(resolve)); }
    process.off('SIGINT', interrupt);
    process.off('SIGTERM', interrupt);
  }
}

module.exports = { Limits, origin };
if (require.main === module) {
  const [config, stopFile] = process.argv.slice(2);
  if (!config || !stopFile) throw new Error('Usage: node local-mixed-audio.cjs <private-fixture-json> <operator-stop-file>');
  run(path.resolve(config), path.resolve(stopFile)).then(report => console.log(JSON.stringify(report, null, 2)))
    .catch(error => { console.error('LOCAL_REHEARSAL_FAILED:', error.message); process.exitCode = 1; });
}
