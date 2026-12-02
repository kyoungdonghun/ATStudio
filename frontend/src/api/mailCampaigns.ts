import client from '@/api/client';

export type Kind = 'TERMS' | 'ADVERSE_TERMS' | 'PRIVACY' | 'MARKETING';
export type Audience = 'MEMBERS' | 'SUBSCRIBERS' | 'PLAN';
export interface Draft {
  kind: Kind;
  audience: Audience;
  planId: number | null;
  title: string;
  revision: string;
  sendOn: string;
  effectiveOn: string;
  reason: string;
  beforeText: string;
  afterText: string;
  options: string;
}
export interface Campaign extends Omit<Draft, 'reason' | 'beforeText' | 'afterText' | 'options'> {
  id: number;
  state: 'DRAFT' | 'PUBLISHED';
  details: string;
  noticeId: number | null;
  audienceFixedAt: string | null;
  eligibleNow: number | null;
  counts: Record<string, number>;
}
export interface Preference {
  allowed: boolean;
  policy: { version: string; text: string } | null;
}
export interface RecipientAudit {
  attemptId: number;
  memberId: number;
  status: string;
  updatedAt: string;
}
export const readCampaignAudit = async (
  id: number,
  status: string,
  page: number,
  signal: AbortSignal,
) =>
  (
    await client.get<RecipientAudit[]>('/admin/mail-campaigns/' + id + '/recipients', {
      params: { status, page },
      signal,
    })
  ).data;
const path = '/admin/mail-campaigns';
export const listCampaigns = async (page: number, signal?: AbortSignal) =>
  (await client.get<Campaign[]>(path, { params: { page }, signal })).data;
export const previewCampaign = async (id: number) =>
  (await client.get<Campaign>(path + '/' + id)).data;
export const createCampaign = async (body: Draft) => (await client.post<Campaign>(path, body)).data;
export const publishCampaign = async (id: number) =>
  (await client.post<Campaign>(path + '/' + id + '/publish')).data;
export const getMarketing = async (signal?: AbortSignal) =>
  (await client.get<Preference>('/users/me/marketing', { signal })).data;
export const setMarketing = async (allowed: boolean, version?: string) =>
  (await client.put<Preference>('/users/me/marketing', { allowed, version })).data;
export const unsubscribe = (token: string) => client.post('/marketing/unsubscribe', { token });
