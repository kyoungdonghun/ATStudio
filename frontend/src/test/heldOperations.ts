import { expect, vi } from 'vitest';
import client from '@/api/client';

// Read the same inventory as the backend probes. Nothing here opens a connection.
const { readFileSync } = await vi.importActual<{
  readFileSync(path: string, encoding: 'utf8'): string;
}>('node:fs');

export function pricingRoutes() {
  const routes = readFileSync('../src/salesRelease/resources/pricing-routes.txt', 'utf8')
    .trim()
    .split(/\r?\n/);
  expect(new Set(routes).size).toBe(132);
  return routes;
}

export async function expectHeldOperations(message: string) {
  const [header, ...rows] = readFileSync('../scripts/validation/sales_held_operations.psv', 'utf8')
    .trim()
    .split(/\r?\n/);
  expect(header.split('|')[1]).toBe('operation');
  const operations = rows.map((row) => row.split('|')[1]);
  expect(operations).toHaveLength(37);
  expect(new Set(operations).size).toBe(37);
  // The fixture's ordinary adapter should see a permitted read in the same session.
  await expect(client.get('/subscriptions')).resolves.toMatchObject({ status: 200 });
  const adapter = vi.fn(async () => {
    throw Error('A held request reached the adapter');
  });
  for (const operation of operations) {
    const [method, template] = operation.split(' ');
    const url = template
      .slice(4)
      .replace('{provider}', 'google')
      .replace('{key}', 'COMPANY_CERT_GUIDE')
      .replace(/\{\w+\}/g, '1');
    await expect(client.request({ method, url, adapter }), operation).rejects.toThrow(message);
  }
  expect(adapter).not.toHaveBeenCalled();
}
