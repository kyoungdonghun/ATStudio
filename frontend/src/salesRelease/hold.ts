function record(value: unknown): value is Record<string, unknown> {
  return value !== null && typeof value === 'object' && !Array.isArray(value);
}

type Phase = 'HOLD' | 'RESTRICTED' | 'INTEGRATED';

function matches(payload: unknown, id: string, phase: Phase): boolean {
  if (!record(payload) || !record(payload.data) || Object.keys(payload.data).length !== 3)
    return false;
  const sales = payload.data.sales;
  return (
    payload.data.passwordLoginEnabled === (phase !== 'HOLD') &&
    payload.data.testUsersEnabled === false &&
    record(sales) &&
    Object.keys(sales).length === 7 &&
    sales.contractVersion === 1 &&
    sales.releaseId === id &&
    sales.environment === 'TEST' &&
    sales.phase === phase &&
    sales.signupEnabled === false &&
    sales.checkoutEnabled === false &&
    sales.downloadsEnabled === false
  );
}

export function matchesHold(payload: unknown, id: string): boolean {
  return matches(payload, id, 'HOLD');
}

export function matchesRestricted(payload: unknown, id: string): boolean {
  return matches(payload, id, 'RESTRICTED');
}

export function matchesIntegrated(payload: unknown, id: string): boolean {
  return matches(payload, id, 'INTEGRATED');
}

export function matchesProxy(response: Response, id: string, phase: Phase) {
  return response.headers.get('X-ATStudio-Sales-Mode') === phase + ' ' + id;
}

export async function readPhase(id: string, integrated = false): Promise<Phase | null> {
  const controller = new AbortController();
  const timeout = window.setTimeout(() => controller.abort(), 5000);
  try {
    const response = await fetch('/api/utils/public-capabilities', {
      method: 'GET',
      mode: 'same-origin',
      credentials: 'omit',
      redirect: 'error',
      cache: 'no-store',
      referrerPolicy: 'no-referrer',
      signal: controller.signal,
    });
    const ok =
      response.status === 200 &&
      response.headers.get('content-type')?.split(';')[0].trim().toLowerCase() ===
        'application/json';
    if (!ok) return null;
    const payload = await response.json();
    const phase = integrated
      ? matchesIntegrated(payload, id)
        ? 'INTEGRATED'
        : null
      : matchesHold(payload, id)
        ? 'HOLD'
        : matchesRestricted(payload, id)
          ? 'RESTRICTED'
          : null;
    return phase && matchesProxy(response, id, phase) ? phase : null;
  } catch {
    return null;
  } finally {
    window.clearTimeout(timeout);
  }
}

export async function checkHold(id: string) {
  return (await readPhase(id)) === 'HOLD';
}
