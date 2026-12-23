import client from '@/api/client';
import type { ApiResponse, PagedResponse } from '@/types';

/* ── Response types ── */

export interface LicenseTrack {
  id: number;
  title: string;
  bpm?: number;
  tonality?: string;
}

export interface LicenseListItem {
  id: number;
  track: LicenseTrack;
  licenseCode: string;
  issuedAt: string;
}

export interface LicensePeriod {
  orderId: string;
  planName: string;
  userType: string;
  rightsScope: string;
  rightsVersion: string;
  termsVersion: string;
  startsOn: string;
  endsOn: string;
  title: string;
  isrc: string | null;
  audioGeneration: number;
  audioSha256: string;
  recordedAt: string;
  validUntil?: string;
  revoked?: boolean;
  supersededAtKst?: string | null;
}

export interface LicenseDetail {
  periods?: LicensePeriod[] | null;
  id: number;
  track: LicenseTrack;
  licenseCode: string;
  issuedAt: string;
  user: { id: number; nickname: string };
}

/* ── API functions ── */

/** GET /api/users/{userId}/licenses -- admin: licenses by user (paginated) */
export async function fetchUserLicenses(
  userId: number,
  page = 1,
  size = 20,
  signal?: AbortSignal,
): Promise<PagedResponse<LicenseListItem>> {
  const { data } = await client.get<PagedResponse<LicenseListItem>>(`/users/${userId}/licenses`, {
    params: { page, size },
    signal,
  });
  return data;
}

/** GET /api/licenses/me -- my licenses (paginated) */
export async function fetchMyLicenses(
  page = 1,
  size = 20,
  signal?: AbortSignal,
): Promise<PagedResponse<LicenseListItem>> {
  const { data } = await client.get<PagedResponse<LicenseListItem>>('/licenses/me', {
    params: { page, size },
    signal,
  });
  return data;
}

/** GET /api/licenses/{licenseId} -- license detail */
export async function fetchLicenseDetail(
  licenseId: number,
  signal?: AbortSignal,
): Promise<LicenseDetail> {
  const { data } = await client.get<ApiResponse<LicenseDetail>>(`/licenses/${licenseId}`, {
    signal,
  });
  return data.data;
}
