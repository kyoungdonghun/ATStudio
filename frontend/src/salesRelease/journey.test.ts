import { afterEach, expect, it, vi } from 'vitest';
import { checkPolicy, email, identity, openJourney } from './journey';
import { purchaseConfirmations, renewalConsent, cancellationMethod } from '../utils/purchaseTerms';

const doc = { version: 'demo', text: 'Fixture' };
const signupPolicies = { terms: doc, privacy: doc, marketing: doc };
const sales = {
  releaseId: identity,
  environment: 'TEST',
  phase: 'JOURNEY',
  contractVersion: 1,
  signupEnabled: true,
  checkoutEnabled: true,
  downloadsEnabled: true,
};
const data = { sales, signupPolicies, passwordLoginEnabled: true, testUsersEnabled: false };
const marker = 'JOURNEY ' + identity;
function reply(body: unknown = { data }, version = marker, status = 200) {
  return Response.json(body, { status, headers: { 'X-ATStudio-Sales-Mode': version } });
}
const buyer = {
  id: 4,
  nickname: 'Buyer14',
  email,
  role: 'USER',
  userType: 'INDIVIDUAL',
  isVerified: false,
};
const token = '00000000-0000-4000-8000-000000000001';
const verified = { message: '이메일 인증이 완료되었습니다.' };
const session = { data: { accessToken: 'fake', tokenType: 'Bearer', expiresIn: 300 } };
function local() {
  vi.stubGlobal('location', { origin: 'http://127.0.0.1:18084', pathname: '/' });
  const fetcher = vi.fn(async (path: string, _opts: RequestInit) => {
    if (path === '/api/users') return reply({ data: buyer }, marker, 201);
    if (path === '/api/auth/verify-email?token=' + token) return reply(verified);
    if (path === '/api/utils/public-capabilities') return reply();
    throw Error();
  });
  vi.stubGlobal('fetch', fetcher);
  return fetcher;
}
afterEach(() => {
  vi.restoreAllMocks();
  vi.unstubAllGlobals();
});

it.each([
  { environment: 'LIVE' },
  { phase: 'INTEGRATED' },
  { releaseId: 'old' },
  { signupEnabled: false },
  { checkoutEnabled: false },
  { downloadsEnabled: false },
  { contractVersion: 2 },
])('rejects incompatible app %j', (overrides) => {
  expect(() => checkPolicy({ data: { ...data, sales: { ...sales, ...overrides } } })).toThrow();
});
it('requires valid policies', () => {
  expect(checkPolicy({ data })).toEqual(signupPolicies);
  expect(() =>
    checkPolicy({
      data: {
        ...data,
        signupPolicies: { ...signupPolicies, terms: { text: '', version: 'test' } },
      },
    }),
  ).toThrow();
});
it('rejects other origins before I/O', async () => {
  const fetcher = local();
  vi.stubGlobal('location', { origin: 'https://example.invalid', pathname: '/' });
  await expect(openJourney(identity)).rejects.toThrow();
  expect(fetcher).not.toHaveBeenCalled();
});
it('rejects changing proxy before signup', async () => {
  const fetcher = local();
  const client = await openJourney(identity);
  fetcher.mockResolvedValueOnce(reply({ data }, 'INTEGRATED old'));
  await expect(client.signup('synthetic', true)).rejects.toThrow();
  expect(fetcher.mock.calls.map(([url]) => url)).toEqual(
    Array(2).fill('/api/utils/public-capabilities'),
  );
});
it('does not submit signup without an adult declaration', async () => {
  const fetcher = local();
  const client = await openJourney(identity);
  await expect(client.signup('synthetic', false)).rejects.toThrow();
  expect(fetcher.mock.calls.map(([url]) => url)).toEqual(['/api/utils/public-capabilities']);
});
it('binds the signup to fixed fixture and policy', async () => {
  const fetcher = local();
  const client = await openJourney(identity);
  await client.signup('synthetic', true);
  const [uri, opts] = fetcher.mock.calls[2];
  expect(uri).toBe('/api/users');
  expect(opts).toMatchObject({
    method: 'POST',
    redirect: 'error',
    mode: 'same-origin',
    credentials: 'omit',
    headers: { 'X-ATStudio-App-Mode': marker },
  });
  expect(JSON.parse(String(opts.body))).toMatchObject({
    email,
    adultConfirmed: true,
    termsAgreed: true,
    privacyAgreed: true,
    marketingAgreed: false,
    termsVersion: 'demo',
    privacyVersion: 'demo',
  });
});
it('refuses a different owner before offering plans', async () => {
  const fetcher = local();
  const client = await openJourney(identity);
  await client.signup('synthetic', true);
  await client.verify(token);
  fetcher
    .mockResolvedValueOnce(reply())
    .mockResolvedValueOnce(reply(session))
    .mockResolvedValueOnce(reply())
    .mockResolvedValueOnce(reply({ data: { ...buyer, id: 3, isVerified: true } }));
  await expect(client.login('synthetic')).rejects.toThrow();
  expect(fetcher.mock.calls[8][0]).toBe('/api/users/me');
});

it.each([200, 202, 206])('stops on ambiguous signup status %i', async (status) => {
  const fetcher = local();
  const client = await openJourney(identity);
  fetcher
    .mockResolvedValueOnce(reply())
    .mockResolvedValueOnce(reply({ data: buyer }, marker, status));
  await expect(client.signup('synthetic', true)).rejects.toThrow();
  await expect(client.signup('synthetic', true)).rejects.toThrow();
  await expect(client.verify(token)).rejects.toThrow();
  expect(fetcher).toHaveBeenCalledTimes(3);
});

it('rejects unexpected verification payload and repeated or concurrent submission', async () => {
  const fetcher = local();
  const client = await openJourney(identity);
  const result = client.signup('synthetic', true);
  await expect(client.signup('synthetic', true)).rejects.toThrow();
  await result;
  await expect(client.signup('synthetic', true)).rejects.toThrow();
  fetcher.mockResolvedValueOnce(reply()).mockResolvedValueOnce(reply({ message: 'Unknown' }));
  await expect(client.verify(token)).rejects.toThrow();
  await expect(client.login('synthetic')).rejects.toThrow();
  expect(fetcher).toHaveBeenCalledTimes(5);
});

function fromMail(search: string) {
  const replaceState = vi.fn();
  vi.stubGlobal('history', { replaceState });
  vi.stubGlobal('location', {
    origin: 'http://127.0.0.1:18084',
    pathname: '/email-verify',
    search,
    hash: '',
  });
  return replaceState;
}
it.each([
  '',
  '?token=invalid',
  '?other=' + token,
  '?token=' + token + '&token=' + token,
  '?token=' + token + '&extra=1',
])('rejects and clears malformed verification links %s', async (search) => {
  const fetcher = local();
  const clear = fromMail(search);
  await expect(openJourney(identity)).rejects.toThrow();
  expect(clear).toHaveBeenCalledWith(null, '', '/sales-journey');
  expect(fetcher).not.toHaveBeenCalled();
});
it('scrubs the mail URL before I/O and requires an explicit one-time action', async () => {
  const fetcher = local();
  const clear = fromMail('?token=' + token);
  const client = await openJourney(identity);
  expect(clear.mock.invocationCallOrder[0]).toBeLessThan(fetcher.mock.invocationCallOrder[0]);
  expect(client.mailLink).toBe(true);
  await expect(client.signup('synthetic', true)).rejects.toThrow();
  expect(fetcher).toHaveBeenCalledTimes(1);
  await client.verify('');
  await expect(client.verify('')).rejects.toThrow();
  expect(fetcher).toHaveBeenCalledTimes(3);
  expect(fetcher.mock.calls[2][1]).toMatchObject({
    headers: { 'X-ATStudio-App-Mode': marker },
    referrerPolicy: 'no-referrer',
  });
  expect(sessionStorage.length + localStorage.length).toBe(0);
});

const plan = {
  id: 1,
  name: 'STANDARD',
  userType: 'INDIVIDUAL',
  priceMonthly: 9900,
  isActive: true,
  downloadPerDay: 5,
  maxPlaylists: 1,
  maxWhitelistChannels: 1,
};
const quote = {
  quoteId: 'quoted',
  planName: plan.name,
  userType: plan.userType,
  termsVersion: 'candidate-terms-20261219',
  rightsVersion: 'candidate-rights-20261219',
  priceVersion: 'candidate-0-0-0',
  monthlyListPrice: 9900,
  nextAmount: 9900,
  downloadPerDay: 5,
  maxPlaylists: 1,
  maxWhitelistChannels: 1,
  rightsScope: '개인 채널 일반 영상',
  confirmations: purchaseConfirmations,
  renewalConsent,
  cancellationMethod,
};
const order = {
  orderId: 'monthly',
  provider: 'TOSS',
  purpose: 'SUBSCRIBE',
  agreementStatus: 'READY',
  subscriptionId: 1,
  billingCycle: 'MONTHLY',
  amount: 9900,
  currency: 'KRW',
  expiresAt: '2099-01-01T12:30:00',
  expectedNextBillingDate: '2099-02-01',
  purchaseQuote: quote,
  checkout: {
    type: 'TOSS_BILLING_AUTH',
    method: 'CARD',
    clientKey: 'test_ck_local_inert',
    customerKey: 'fixture',
  },
};
const sub = {
  id: 7,
  userId: buyer.id,
  userNickname: buyer.nickname,
  subscription: plan,
  billingCycle: 'MONTHLY',
  status: 'ACTIVE',
  startedAt: '2099-01-01',
  expiresAt: '2099-02-01',
};
const approved = {
  orderId: order.orderId,
  provider: 'TOSS',
  orderStatus: 'DONE',
  agreementStatus: 'ACTIVE',
  nextBillingAt: sub.expiresAt,
  subscription: sub,
};
const sha = '81fd3fb74688f7a9d9cd5392d1e4dfa68354ced183bb074c8d263eecb7089128';
const item = {
  id: 9,
  track: { id: 1, title: 'Demo' },
  licenseCode: token,
  issuedAt: '2099-01-01T12:01:00',
};
const period = {
  orderId: order.orderId,
  audioSha256: sha,
  audioGeneration: 2,
  title: item.track.title,
  planName: plan.name,
  userType: plan.userType,
  rightsScope: quote.rightsScope,
  rightsVersion: quote.rightsVersion,
  termsVersion: quote.termsVersion,
  startsOn: sub.startedAt,
  endsOn: sub.expiresAt,
  validUntil: sub.expiresAt,
  revoked: false,
  recordedAt: item.issuedAt,
};
const detail = { ...item, user: { id: buyer.id, nickname: buyer.nickname }, periods: [period] };

async function prepared() {
  const now = vi.spyOn(Date, 'now').mockReturnValue(Date.parse('2099-01-01T03:00:00Z'));
  const fetcher = local();
  const client = await openJourney(identity);
  await client.signup('synthetic', true);
  await client.verify(token);
  function respond(body: unknown, status = 200) {
    fetcher.mockResolvedValueOnce(reply()).mockResolvedValueOnce(reply(body, marker, status));
  }
  respond(session);
  respond({ data: { ...buyer, isVerified: true } });
  respond({ dataList: [plan] });
  await client.login('synthetic');
  respond({ data: order }, 201);
  await client.prepare();
  respond({ data: quote.quoteId });
  await client.consent();
  return { client, fetcher, respond, now };
}

it('blocks approval if the quote expired during capability refresh', async () => {
  const { client, fetcher, now } = await prepared();
  fetcher.mockImplementationOnce(async () => {
    now.mockReturnValue(Date.parse('2099-01-01T03:30:00Z'));
    return reply();
  });
  await expect(client.confirm()).rejects.toThrow();
  expect(fetcher.mock.calls.some(([path]) => path.endsWith('/confirm'))).toBe(false);
});
it('stops after a lost approval response without retrying or requesting a file', async () => {
  const { client, fetcher } = await prepared();
  fetcher.mockResolvedValueOnce(reply()).mockRejectedValueOnce(Error());
  await expect(client.confirm()).rejects.toThrow();
  await expect(client.confirm()).rejects.toThrow();
  await expect(client.receive()).rejects.toThrow();
  expect(fetcher.mock.calls.filter(([path]) => path.endsWith('/confirm'))).toHaveLength(1);
  expect(fetcher.mock.calls.some(([path]) => path.endsWith('/download'))).toBe(false);
});
it.each([
  { orderId: 'other' },
  { orderStatus: 'PENDING_PROVIDER_CONFIRMATION' },
  { subscription: null },
  { subscription: { ...sub, userId: 3 } },
  { nextBillingAt: '2099-02-02' },
])('rejects conflicting confirmation %j', async (patch) => {
  const { client, respond } = await prepared();
  respond({ data: { ...approved, ...patch } });
  await expect(client.confirm()).rejects.toThrow();
  await expect(client.receive()).rejects.toThrow();
});
it.each([
  { id: 8 },
  { userId: 3 },
  { status: 'EXPIRED' },
  { expiresAt: '2098-01-01' },
  { billingCycle: 'YEARLY' },
  { subscription: { ...plan, priceMonthly: 1 } },
  { pilotGrantProtected: true },
])('rejects stale or mismatched current subscription %j', async (patch) => {
  const { client, respond } = await prepared();
  respond({ data: approved });
  respond({ data: { ...sub, ...patch } });
  await expect(client.confirm()).rejects.toThrow();
  await expect(client.receive()).rejects.toThrow();
});

async function approvedClient() {
  const { client, fetcher, respond } = await prepared();
  respond({ data: approved });
  respond({ data: sub });
  await client.confirm();
  // The browser replay independently computes the real WAV digest.
  const digest = vi.fn(
    async () => Uint8Array.from(sha.match(/../g)!, (h) => parseInt(h, 16)).buffer,
  );
  vi.stubGlobal('crypto', { subtle: { digest } });
  const headers = { 'X-ATStudio-Sales-Mode': marker, 'Content-Type': 'application/octet-stream' };
  function file(record: unknown = detail) {
    fetcher
      .mockResolvedValueOnce(reply())
      .mockResolvedValueOnce(new Response('fixture', { headers }));
    respond({ dataList: [item] });
    respond({ data: record });
  }
  return { client, fetcher, digest, file, headers };
}
it('rejects wrong WAV even if both server evidence and content would agree', async () => {
  const { client, digest, file, fetcher } = await approvedClient();
  digest.mockResolvedValueOnce(new Uint8Array(32).buffer);
  file({ ...detail, periods: [{ ...period, audioSha256: '0'.repeat(64) }] });
  await expect(client.receive()).rejects.toThrow();
  expect(fetcher.mock.calls.some(([path]) => path.endsWith('/licenses/me'))).toBe(false);
});
it.each([
  { orderId: 'other' },
  { revoked: true },
  { revoked: undefined },
  { supersededAtKst: item.issuedAt },
  { validUntil: '2098-12-29' },
  { rightsVersion: 'old' },
  { rightsScope: 'unlimited' },
  { audioGeneration: 1 },
  { audioSha256: '0'.repeat(64) },
  { termsVersion: 'old' },
  { planName: 'PREMIUM' },
])('rejects license evidence %j', async (patch) => {
  const { client, file } = await approvedClient();
  file({ ...detail, periods: [{ ...period, ...patch }] });
  await expect(client.receive()).rejects.toThrow();
  await expect(client.receive()).rejects.toThrow();
});
it('rejects mismatched license owner', async () => {
  const { client, file } = await approvedClient();
  file({ ...detail, user: { ...detail.user, id: 3 } });
  await expect(client.receive()).rejects.toThrow();
});
it('requires repeated delivery to retain the same issuance and original record', async () => {
  const { client, file } = await approvedClient();
  file();
  await client.receive();
  file({ ...detail, periods: [{ ...period, recordedAt: '2099-01-01T12:02:00' }] });
  await expect(client.receive()).rejects.toThrow();
});
it('supports an SMTP retry buyer ID through both receipts and requires a confirmed logout', async () => {
  const { client, file, fetcher, headers } = await approvedClient();
  file();
  expect((await client.receive()).license.id).toBe(item.id);
  file();
  expect((await client.receive()).license.id).toBe(item.id);
  await expect(client.receive()).rejects.toThrow();
  fetcher.mockResolvedValueOnce(new Response(null, { status: 204, headers }));
  await client.logout();
  await expect(client.logout()).rejects.toThrow();
  expect(fetcher).toHaveBeenCalledTimes(32);
});
