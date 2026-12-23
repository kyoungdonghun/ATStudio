import type { ClientRequest, IncomingHttpHeaders } from 'node:http';
import { readFileSync } from 'node:fs';
import { isIP } from 'node:net';
import { defineConfig } from 'vitest/config';
import { loadEnv, type ProxyOptions, type UserConfig } from 'vite';
import react from '@vitejs/plugin-react';
import { resolve } from 'path';

export const INTERNAL_CLIENT_IP_HEADER = 'X-ATStudio-Client-IP';

const LOCAL_ALLOWED_HOSTS = ['localhost', '127.0.0.1'] as const;
const CLOUDFLARE_CLIENT_IP_HEADER = 'cf-connecting-ip';

interface ProxySourceRequest {
  headers: IncomingHttpHeaders;
  socket: {
    remoteAddress?: string;
  };
}

type ProxyHeaderTarget = Pick<ClientRequest, 'removeHeader' | 'setHeader'>;

export function parseAcceptancePublicHost(publicBaseUrl: string | undefined): string | undefined {
  if (!publicBaseUrl) {
    return undefined;
  }
  if (publicBaseUrl !== publicBaseUrl.trim()) {
    throw new Error('APP_PUBLIC_BASE_URL must be an absolute HTTPS root origin.');
  }

  let url: URL;
  try {
    url = new URL(publicBaseUrl);
  } catch {
    throw new Error('APP_PUBLIC_BASE_URL must be an absolute HTTPS root origin.');
  }

  if (
    url.protocol !== 'https:' ||
    !url.hostname ||
    url.username ||
    url.password ||
    url.pathname !== '/' ||
    url.search ||
    url.hash ||
    publicBaseUrl.endsWith('/')
  ) {
    throw new Error('APP_PUBLIC_BASE_URL must be an absolute HTTPS root origin.');
  }

  return url.hostname.toLowerCase();
}

export function buildAllowedHosts(publicBaseUrl: string | undefined): string[] {
  const publicHost = parseAcceptancePublicHost(publicBaseUrl);
  return [...new Set(publicHost ? [...LOCAL_ALLOWED_HOSTS, publicHost] : LOCAL_ALLOWED_HOSTS)];
}

export function validateSingleIpLiteral(value: unknown): string | undefined {
  if (
    typeof value !== 'string' ||
    value.length === 0 ||
    value.length > 64 ||
    value !== value.trim() ||
    /[\s,%[\]]/.test(value) ||
    isIP(value) === 0
  ) {
    return undefined;
  }
  return value;
}

export function resolveProxyClientIp(
  request: ProxySourceRequest,
  acceptanceMode: boolean,
): string | undefined {
  const candidate = acceptanceMode
    ? request.headers[CLOUDFLARE_CLIENT_IP_HEADER]
    : request.socket.remoteAddress;
  return validateSingleIpLiteral(candidate);
}

export function rewriteProxyIdentityHeaders(
  proxyRequest: ProxyHeaderTarget,
  request: ProxySourceRequest,
  acceptanceMode: boolean,
): void {
  for (const headerName of Object.keys(request.headers)) {
    const normalizedName = headerName.toLowerCase();
    if (
      normalizedName === 'forwarded' ||
      normalizedName.startsWith('x-forwarded-') ||
      normalizedName === INTERNAL_CLIENT_IP_HEADER.toLowerCase()
    ) {
      proxyRequest.removeHeader(headerName);
    }
  }
  proxyRequest.removeHeader(CLOUDFLARE_CLIENT_IP_HEADER);
  proxyRequest.removeHeader(INTERNAL_CLIENT_IP_HEADER);

  const clientIp = resolveProxyClientIp(request, acceptanceMode);
  if (clientIp) {
    proxyRequest.setHeader(INTERNAL_CLIENT_IP_HEADER, clientIp);
  }
}

function createProxyOptions(acceptanceMode: boolean, candidate: boolean): ProxyOptions {
  return {
    target: candidate ? 'http://127.0.0.1:18082' : 'http://127.0.0.1:8080',
    changeOrigin: true,
    xfwd: false,
    configure(proxy) {
      proxy.on('proxyReq', (proxyRequest, request) => {
        rewriteProxyIdentityHeaders(proxyRequest, request, acceptanceMode);
      });
    },
  };
}

export function createViteConfig(
  environment: Record<string, string | undefined>,
  mode?: string,
): UserConfig {
  const journey = mode === 'sales-journey';
  const pc = mode === 'sales-pc-test';
  const storefront = mode === 'sales-storefront';
  const integrated = mode === 'sales-integrated' || storefront;
  if (
    journey ||
    pc ||
    environment.ATS_SALES_RELEASE_ID === 'ats-pc-15-20261220' ||
    environment.VITE_APP_MODE === 'sales-pc-test' ||
    environment.VITE_APP_MODE === 'sales-journey' ||
    environment.VITE_APP_MODE === 'sales-storefront' ||
    integrated ||
    mode === 'sales-release' ||
    environment.VITE_APP_MODE === 'sales-release' ||
    environment.VITE_APP_MODE === 'sales-integrated'
  ) {
    const id = environment.ATS_SALES_RELEASE_ID;
    if (
      (journey && id !== 'ats-local-14r-20261220') ||
      (!journey && !integrated && !pc && mode !== 'sales-release') ||
      (pc && id !== 'ats-pc-15-20261220') ||
      (!pc && id === 'ats-pc-15-20261220') ||
      (storefront &&
        id !== 'ats-local-15r-20261220' &&
        id !== 'ats-local-16-20261220' &&
        id !== 'ats-local-18-20261220') ||
      (integrated && !storefront && id !== 'ats-local-13r-20261220') ||
      (storefront && environment.VITE_AUDIO_DOWNLOADS_PAUSED !== undefined) ||
      (environment.VITE_APP_MODE && environment.VITE_APP_MODE !== mode) ||
      environment.APP_PUBLIC_BASE_URL ||
      (environment.VITE_AUDIO_DOWNLOADS_PAUSED !== undefined &&
        environment.VITE_AUDIO_DOWNLOADS_PAUSED !== 'true') ||
      !id ||
      !/^[a-z0-9][a-z0-9-]{7,63}$/.test(id)
    ) {
      throw new Error('Sales release requires an isolated build and a valid ATS_SALES_RELEASE_ID.');
    }
    // Separate HTML entry ensures a failed check cannot boot the ordinary SPA.
    const root = resolve(
      __dirname,
      pc
        ? 'sales-pc-test'
        : storefront
          ? 'sales-storefront'
          : journey
            ? 'sales-journey'
            : integrated
              ? 'sales-integrated'
              : 'sales-release',
    );
    const outDir = resolve(
      __dirname,
      pc
        ? 'dist-sales-pc-test'
        : storefront
          ? 'dist-sales-storefront'
          : journey
            ? 'dist-sales-journey'
            : integrated
              ? 'dist-sales-integrated'
              : 'dist-sales-release',
    );
    return {
      root,
      publicDir: false,
      envDir: false,
      resolve: {
        alias: {
          ...(pc && { '@/router': resolve(__dirname, 'src/salesRelease/pcRouter.tsx') }),
          ...(storefront && {
            '@/utils/tossPayments': resolve(__dirname, 'src/salesRelease/localBilling.ts'),
          }),
          '@': resolve(__dirname, 'src'),
        },
      },
      define: {
        ...(pc && {
          'import.meta.env.VITE_APP_MODE': JSON.stringify('sales-pc-test'),
          'import.meta.env.VITE_AUDIO_DOWNLOADS_PAUSED': JSON.stringify('true'),
        }),
        __LOCAL_STOREFRONT__: JSON.stringify(storefront),
        __SALES_RELEASE_ID__: JSON.stringify(id),
        ...(integrated && {
          'import.meta.env.VITE_APP_MODE': JSON.stringify('sales-integrated'),
          __SALES_ROUTES__: JSON.stringify(
            readFileSync(
              resolve(
                __dirname,
                storefront && id === 'ats-local-18-20261220'
                  ? '../src/salesRelease/resources/pricing-routes.txt'
                  : storefront
                    ? '../src/salesRelease/resources/journey-routes.txt'
                    : '../src/salesRelease/resources/integrated-routes.txt',
              ),
              'utf8',
            )
              .trim()
              .split(/\r?\n/),
          ),
        }),
      },
      build: { outDir, emptyOutDir: true, sourcemap: false },
      plugins: [
        react(),
        {
          name: 'atstudio-sales-release',
          configResolved(config) {
            if (
              config.command !== 'build' ||
              resolve(config.root) !== root ||
              resolve(config.root, config.build.outDir) !== outDir ||
              config.base !== '/' ||
              config.publicDir ||
              config.build.sourcemap
            ) {
              throw new Error('Sales release requires its dedicated build output.');
            }
          },
          generateBundle() {
            this.emitFile({ type: 'asset', fileName: 'release-id.txt', source: id });
          },
        },
      ],
    };
  }
  const candidate = mode === 'sales-candidate' || environment.VITE_APP_MODE === 'sales-candidate';
  const publicBaseUrl = environment.APP_PUBLIC_BASE_URL;
  if (
    candidate &&
    (publicBaseUrl ||
      (environment.VITE_APP_MODE && environment.VITE_APP_MODE !== 'sales-candidate'))
  ) {
    throw new Error('The local sales candidate requires its own mode and a loopback host.');
  }
  if (
    environment.VITE_AUDIO_DOWNLOADS_PAUSED !== undefined &&
    !['true', 'false'].includes(environment.VITE_AUDIO_DOWNLOADS_PAUSED)
  ) {
    throw new Error('VITE_AUDIO_DOWNLOADS_PAUSED must be true or false.');
  }
  const acceptanceMode = parseAcceptancePublicHost(publicBaseUrl) !== undefined;
  const local = {
    host: '127.0.0.1',
    strictPort: true,
    allowedHosts: buildAllowedHosts(publicBaseUrl),
    proxy: {
      '/api': createProxyOptions(acceptanceMode, candidate),
      '/uploads': createProxyOptions(acceptanceMode, candidate),
    },
  };

  return {
    plugins: [react()],
    resolve: {
      alias: {
        '@': resolve(__dirname, 'src'),
      },
    },
    server: { ...local, port: candidate ? 15173 : 5173 },
    ...(candidate && {
      preview: { ...local, port: 14173 },
      define: { 'import.meta.env.VITE_APP_MODE': JSON.stringify('sales-candidate') },
      build: { outDir: 'dist-sales-candidate' },
    }),
    test: {
      environment: 'jsdom',
      setupFiles: './src/test/setup.ts',
      css: true,
      coverage: {
        provider: 'v8',
        reportsDirectory: 'coverage',
        reporter: ['text', 'html', 'json-summary'],
        include: ['src/**/*.{ts,tsx}'],
        exclude: ['src/**/*.d.ts', 'src/**/*.test.{ts,tsx}', 'src/test/**', 'src/main.tsx'],
        thresholds: {
          statements: 80,
          lines: 80,
          functions: 80,
          branches: 70,
        },
      },
    },
  };
}

export default defineConfig(({ mode }) => {
  const environment = {
    ...loadEnv(mode, process.cwd(), ''),
    ...process.env,
  };
  return createViteConfig(environment, mode);
});
