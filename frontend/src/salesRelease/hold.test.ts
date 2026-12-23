import { afterEach, describe, expect, it, vi } from 'vitest';
import { checkHold, matchesHold } from './hold';

const id = 'ats-local-20261220';
const sales = {
  contractVersion: 1,
  releaseId: id,
  environment: 'TEST',
  phase: 'HOLD',
  signupEnabled: false,
  checkoutEnabled: false,
  downloadsEnabled: false,
};
const payload = { data: { passwordLoginEnabled: false, testUsersEnabled: false, sales } };

afterEach(() => vi.unstubAllGlobals());

describe('sales maintenance contract', () => {
  it('only confirms the exact hold state', () => {
    expect(matchesHold(payload, id)).toBe(true);
    for (const value of [null, {}, { data: [] }, { sales }, { data: { sales: [] } }]) {
      expect(matchesHold(value, id)).toBe(false);
    }
    for (const key of Object.keys(sales)) {
      const partial = Object.fromEntries(Object.entries(sales).filter(([name]) => name !== key));
      expect(matchesHold({ data: { ...payload.data, sales: partial } }, id)).toBe(false);
    }
  });

  it.each([
    { releaseId: 'stale-release' },
    { contractVersion: true },
    { contractVersion: 2 },
    { environment: 'LIVE' },
    { phase: 'RESTRICTED' },
    { phase: 'OPEN' },
    { signupEnabled: true },
    { checkoutEnabled: true },
    { downloadsEnabled: true },
    { downloadsEnabled: 'false' },
    { unknown: false },
  ])('rejects contract drift %o', (changes) => {
    expect(matchesHold({ data: { ...payload.data, sales: { ...sales, ...changes } } }, id)).toBe(
      false,
    );
  });

  it('makes one anonymous same-origin request without redirects or cache', async () => {
    const request = vi
      .fn()
      .mockResolvedValue(
        Response.json(payload, { headers: { 'X-ATStudio-Sales-Mode': 'HOLD ' + id } }),
      );
    vi.stubGlobal('fetch', request);
    await expect(checkHold(id)).resolves.toBe(true);
    expect(request).toHaveBeenCalledTimes(1);
    expect(request).toHaveBeenCalledWith(
      '/api/utils/public-capabilities',
      expect.objectContaining({
        method: 'GET',
        mode: 'same-origin',
        credentials: 'omit',
        redirect: 'error',
        cache: 'no-store',
        referrerPolicy: 'no-referrer',
      }),
    );
  });
  it('rejects mixed application and proxy identities', async () => {
    for (const mode of ['', 'RESTRICTED ' + id, 'HOLD stale', 'HOLD ' + id + ', HOLD ' + id]) {
      vi.stubGlobal(
        'fetch',
        vi
          .fn()
          .mockResolvedValue(
            Response.json(payload, { headers: { 'X-ATStudio-Sales-Mode': mode } }),
          ),
      );
      await expect(checkHold(id)).resolves.toBe(false);
    }
    expect(matchesHold({ data: { ...payload.data, passwordLoginEnabled: true } }, id)).toBe(false);
    expect(matchesHold({ data: { ...payload.data, testUsersEnabled: true } }, id)).toBe(false);
  });

  it('keeps the hold unconfirmed on failure, invalid JSON and incorrect content type', async () => {
    const request = vi
      .fn()
      .mockRejectedValueOnce(new Error('offline'))
      .mockResolvedValueOnce(Response.json(payload, { status: 503 }))
      .mockResolvedValueOnce(new Response('{', { headers: { 'Content-Type': 'application/json' } }))
      .mockResolvedValueOnce(new Response(JSON.stringify(payload)));
    vi.stubGlobal('fetch', request);
    for (let i = 0; i < 4; i++) await expect(checkHold(id)).resolves.toBe(false);
    expect(request).toHaveBeenCalledTimes(4);
  });
});
