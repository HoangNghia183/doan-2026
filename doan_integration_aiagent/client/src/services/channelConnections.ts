import apiClient from '@/services/api';

export interface ChannelConnectionPublic {
  id: string;
  organization_id: string;
  channel: string;
  channel_external_id: string | null;
  channel_app_id: string | null;
  verify_token_set: boolean;
  access_token_set: boolean;
  app_secret_set: boolean;
  status: string;
  last_error: string | null;
}

export interface ChannelConnectionUpsert {
  channel_external_id: string;
  verify_token?: string | null;
  access_token?: string | null;
  channel_app_id?: string | null;
  app_secret?: string | null;
  status?: string | null;
}

export async function listChannelConnections(): Promise<ChannelConnectionPublic[]> {
  const { data } = await apiClient.get<ChannelConnectionPublic[]>('/channel-connections');
  return data;
}

export async function putChannelConnection(
  channel: 'facebook',
  body: ChannelConnectionUpsert,
): Promise<ChannelConnectionPublic> {
  const { data } = await apiClient.put<ChannelConnectionPublic>(
    `/channel-connections/${channel}`,
    body,
  );
  return data;
}

/** Public webhook URL for Meta (same host as API). */
export function getWebhookBaseUrl(): string {
  const base =
    import.meta.env.VITE_API_BASE_URL?.replace(/\/$/, '') || 'http://localhost:8000/api/v1';
  return base;
}

export function facebookWebhookUrl(): string {
  return `${getWebhookBaseUrl()}/webhooks/facebook`;
}
