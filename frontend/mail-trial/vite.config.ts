import { fileURLToPath } from 'node:url';
import react from '@vitejs/plugin-react';
import { defineConfig } from 'vite';

const local = (path: string) => fileURLToPath(new URL(path, import.meta.url));

export default defineConfig({
  root: local('./'),
  base: '/_mail-trial/',
  publicDir: false,
  plugins: [react()],
  resolve: {
    alias: [
      { find: /^@\/api\/client$/, replacement: local('./client.ts') },
      { find: '@', replacement: local('../src') },
    ],
  },
  build: { outDir: local('../../build/mail-trial-ui') },
});
