import {
  ref,
  type Ref,
} from 'vue';

import apiClient from '@/services/api';
import type {
  AuthType,
  LastSyncResult,
  ScheduleConfig,
  ScheduleType,
  SyncHistoryItem,
  SyncHistoryResponse,
  SyncStats,
} from '@/types/productSync';

// We reuse some types from productSync since they are structurally identical

export interface SaveOrderSyncConfigResponse {
  success: boolean;
  config?: any;
  error?: string;
}

interface UseOrderSyncConfigReturn {
  // API config state
  apiUrl: Ref<string>;
  authType: Ref<AuthType>;
  authHeader: Ref<string>;
  authValue: Ref<string>;
  ordersPath: Ref<string>;
  
  // 6-group canonical mappings
  mappings: Ref<Record<string, any>>;
  
  // Schedule state
  scheduleEnabled: Ref<boolean>;
  scheduleType: Ref<ScheduleType>;
  scheduleIntervalHours: Ref<number>;
  scheduleIntervalMinutes: Ref<number>;
  scheduleCronHour: Ref<number>;
  scheduleCronMinute: Ref<number>;
  scheduleCronDow: Ref<string>;
  
  // Webhook / resilience settings
  webhookSecret: Ref<string>;
  useHmac: Ref<boolean>;
  alertWebhookUrl: Ref<string>;
  
  // Failure tracking
  consecutiveFailures: Ref<number>;
  syncFailed: Ref<boolean>;
  
  // Last sync metadata
  lastSyncAt: Ref<string>;
  lastSyncStatus: Ref<string>;
  lastSyncResult: Ref<LastSyncResult | null>;
  
  // Sync history
  syncHistory: Ref<SyncHistoryItem[]>;
  isLoadingHistory: Ref<boolean>;
  historyStatusFilter: Ref<string>;
  
  // Stats
  syncStats: Ref<SyncStats | null>;
  isLoadingStats: Ref<boolean>;
  
  // Loading states
  isLoading: Ref<boolean>;
  isSaving: Ref<boolean>;
  
  // Error
  saveError: Ref<string>;
  
  // Actions
  loadConfig: () => Promise<void>;
  saveConfig: () => Promise<SaveOrderSyncConfigResponse>;
  loadSyncHistory: (status?: string) => Promise<void>;
  loadSyncStats: (days?: number) => Promise<void>;
  resetSyncFailure: () => Promise<boolean>;
  resetConfig: () => void;
}

export function useOrderSyncConfig(): UseOrderSyncConfigReturn {
  // ============================================
  // API CONFIG STATE
  // ============================================
  const apiUrl = ref('');
  const authType = ref<AuthType>('none');
  const authHeader = ref('Authorization');
  const authValue = ref('');
  const ordersPath = ref('');

  // ============================================
  // 6-GROUP CANONICAL MAPPINGS
  // ============================================
  const mappings = ref<Record<string, any>>({});

  // ============================================
  // SCHEDULE STATE
  // ============================================
  const scheduleEnabled = ref(false);
  const scheduleType = ref<ScheduleType>('interval');
  const scheduleIntervalHours = ref(1);
  const scheduleIntervalMinutes = ref(0);
  const scheduleCronHour = ref(2);
  const scheduleCronMinute = ref(0);
  const scheduleCronDow = ref('');

  // ============================================
  // WEBHOOK / RESILIENCE SETTINGS
  // ============================================
  const webhookSecret = ref('');
  const useHmac = ref(false);
  const alertWebhookUrl = ref('');

  // Failure tracking
  const consecutiveFailures = ref(0);
  const syncFailed = ref(false);

  // ============================================
  // LAST SYNC METADATA
  // ============================================
  const lastSyncAt = ref('');
  const lastSyncStatus = ref('');
  const lastSyncResult = ref<LastSyncResult | null>(null);

  // ============================================
  // SYNC HISTORY
  // ============================================
  const syncHistory = ref<SyncHistoryItem[]>([]);
  const isLoadingHistory = ref(false);
  const historyStatusFilter = ref('');

  // ============================================
  // SYNC STATS
  // ============================================
  const syncStats = ref<SyncStats | null>(null);
  const isLoadingStats = ref(false);

  // ============================================
  // LOADING / ERROR
  // ============================================
  const isLoading = ref(false);
  const isSaving = ref(false);
  const saveError = ref('');

  // ============================================
  // HELPERS
  // ============================================

  function applyScheduleFromConfig(schedule: ScheduleConfig | undefined) {
    if (!schedule) return;
    scheduleEnabled.value = schedule.enabled ?? false;
    scheduleType.value = schedule.type ?? 'interval';
    const p = schedule.params as Record<string, unknown>;
    if (schedule.type === 'interval') {
      scheduleIntervalHours.value = (p?.hours as number) ?? 1;
      scheduleIntervalMinutes.value = (p?.minutes as number) ?? 0;
    } else {
      scheduleCronHour.value = (p?.hour as number) ?? 2;
      scheduleCronMinute.value = (p?.minute as number) ?? 0;
      scheduleCronDow.value = (p?.day_of_week as string) ?? '';
    }
  }

  function buildSchedulePayload(): ScheduleConfig {
    const params =
      scheduleType.value === 'interval'
        ? { hours: scheduleIntervalHours.value, minutes: scheduleIntervalMinutes.value }
        : {
            hour: scheduleCronHour.value,
            minute: scheduleCronMinute.value,
            ...(scheduleCronDow.value ? { day_of_week: scheduleCronDow.value } : {}),
          };
    return {
      enabled: scheduleEnabled.value,
      type: scheduleType.value,
      params,
    };
  }

  // ============================================
  // ACTIONS
  // ============================================

  async function loadConfig(): Promise<void> {
    isLoading.value = true;
    try {
      const { data } = await apiClient.get<any>('/order-sync/config');
      if (data) {
        apiUrl.value = data.api_url || '';
        authType.value = data.auth?.type || 'none';
        authHeader.value = data.auth?.header || 'Authorization';
        authValue.value = data.auth?.value || '';
        ordersPath.value = data.orders_path || '';

        applyScheduleFromConfig(data.schedule);

        lastSyncAt.value = data.last_sync_at || '';
        lastSyncStatus.value = data.last_sync_status || '';
        lastSyncResult.value = data.last_sync_result ?? null;

        webhookSecret.value = data.webhook_secret || '';
        useHmac.value = data.use_hmac ?? false;
        alertWebhookUrl.value = data.alert_webhook_url || '';
        consecutiveFailures.value = data.consecutive_failures ?? 0;
        syncFailed.value = data.sync_failed ?? false;

        mappings.value = data.mappings || {};
      }
    } catch (error) {
      console.error('Failed to load order sync config:', error);
    } finally {
      isLoading.value = false;
    }
  }

  async function saveConfig(): Promise<SaveOrderSyncConfigResponse> {
    isSaving.value = true;
    saveError.value = '';

    try {
      const payload: Record<string, any> = {
        api_url: apiUrl.value,
        auth_type: authType.value,
        auth_header: authHeader.value,
        auth_value: authValue.value,
        orders_path: ordersPath.value,
        schedule: buildSchedulePayload(),
        webhook_secret: webhookSecret.value || undefined,
        use_hmac: useHmac.value,
        alert_webhook_url: alertWebhookUrl.value || undefined,
        mappings: mappings.value,
        field_mappings: [], // For legacy compatibility with Pydantic model
      };

      const { data } = await apiClient.put<SaveOrderSyncConfigResponse>('/order-sync/config', payload);

      return data;
    } catch (error: unknown) {
      const err = error as { response?: { data?: { detail?: string } }; message?: string };
      saveError.value = err.response?.data?.detail || err.message || 'Lỗi lưu cấu hình';
      return { success: false, error: saveError.value };
    } finally {
      isSaving.value = false;
    }
  }

  async function loadSyncHistory(status?: string): Promise<void> {
    isLoadingHistory.value = true;
    try {
      const params: Record<string, string> = {};
      const filterStatus = status ?? historyStatusFilter.value;
      if (filterStatus) params['status'] = filterStatus;
      const { data } = await apiClient.get<SyncHistoryResponse>('/order-sync/history', { params });
      syncHistory.value = data.items || [];
    } catch (error) {
      console.error('Failed to load sync history:', error);
    } finally {
      isLoadingHistory.value = false;
    }
  }

  async function loadSyncStats(days = 7): Promise<void> {
    isLoadingStats.value = true;
    try {
      const { data } = await apiClient.get<SyncStats>('/order-sync/stats', {
        params: { days },
      });
      syncStats.value = data;
    } catch (error) {
      console.error('Failed to load sync stats:', error);
    } finally {
      isLoadingStats.value = false;
    }
  }

  async function resetSyncFailure(): Promise<boolean> {
    try {
      // Order sync may not have this endpoint implemented yet, returning true for now
      syncFailed.value = false;
      consecutiveFailures.value = 0;
      return true;
    } catch (error) {
      console.error('Failed to reset sync failure:', error);
      return false;
    }
  }

  function resetConfig(): void {
    apiUrl.value = '';
    authType.value = 'none';
    authHeader.value = 'Authorization';
    authValue.value = '';
    ordersPath.value = '';
    mappings.value = {};
    scheduleEnabled.value = false;
    scheduleType.value = 'interval';
    scheduleIntervalHours.value = 1;
    scheduleIntervalMinutes.value = 0;
    scheduleCronHour.value = 2;
    scheduleCronMinute.value = 0;
    scheduleCronDow.value = '';
    lastSyncAt.value = '';
    lastSyncStatus.value = '';
    lastSyncResult.value = null;
    saveError.value = '';
  }

  return {
    apiUrl,
    authType,
    authHeader,
    authValue,
    ordersPath,
    mappings,
    scheduleEnabled,
    scheduleType,
    scheduleIntervalHours,
    scheduleIntervalMinutes,
    scheduleCronHour,
    scheduleCronMinute,
    scheduleCronDow,
    webhookSecret,
    useHmac,
    alertWebhookUrl,
    consecutiveFailures,
    syncFailed,
    lastSyncAt,
    lastSyncStatus,
    lastSyncResult,
    syncHistory,
    isLoadingHistory,
    historyStatusFilter,
    syncStats,
    isLoadingStats,
    isLoading,
    isSaving,
    saveError,
    loadConfig,
    saveConfig,
    loadSyncHistory,
    loadSyncStats,
    resetSyncFailure,
    resetConfig,
  };
}
