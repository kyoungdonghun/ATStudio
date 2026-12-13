// Test-only reverse proxy for the local sales browser fixture.
import { fileURLToPath } from 'node:url';
import path from 'node:path';
import { access } from 'node:fs/promises';
import { preview } from '../../../frontend/node_modules/vite/dist/node/index.js';

const root = fileURLToPath(new URL('../../../frontend/', import.meta.url));
const b2Run = process.env.ATSTUDIO_B2_QA_RUN;
if (b2Run !== undefined && !/^b2-[0-9]{14}$/.test(b2Run)) throw new Error('Invalid B2 QA run');
const outDir = path.resolve(root, b2Run
  ? process.env.ATSTUDIO_TRIAL_LIFECYCLE === 'yes'
    ? '../build/WI-20261212-ATS-013/b2-verified'
    : '../build/WI-20261212-ATS-009/b2-final'
  : '../build/WI-20261124-ATS-013/ui');
await access(path.join(outDir, 'index.html'));
process.chdir(root);

const target = 'http://127.0.0.1:19412';
const server = await preview({
  root,
  configFile: path.join(root, 'vite.config.ts'),
  build: { outDir },
  // Vite merges the target into each existing proxy, preserving the project's
  // forwarded identity header handling. Preview inherits server.proxy.
  server: { proxy: {
    '/api': { target, changeOrigin: false },
    '/uploads': { target, changeOrigin: false },
  } },
  preview: {
    host: '127.0.0.1',
    port: 19413,
    strictPort: true,
    headers: {
      'X-Content-Type-Options': 'nosniff',
      'Referrer-Policy': 'no-referrer',
      'X-Frame-Options': 'DENY',
    },
  },
});
server.printUrls();
// Lease the listener to the invoking process's input, allowing a clean stop
// without terminating unrelated development servers.
process.stdin.resume();
process.stdin.once('end', () => server.close());
process.stdin.once('data', () => { process.stdin.pause(); server.close(); });
