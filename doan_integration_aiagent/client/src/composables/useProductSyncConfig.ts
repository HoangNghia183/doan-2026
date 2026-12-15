import {
  ref,
  type Ref,
} from 'vue';

import apiClient from '@/services/api';
import type {
  AuthType,
  FieldMapping,
  LastSyncResult,
  MappingValidationSnapshot,
  ProductSyncConfig,
  SaveConfigResponse,
  ScheduleConfig,
  ScheduleType,
  SyncHistoryItem,
  SyncHistoryResponse,
  SyncStats,
} from '@/types/productSync';

interface UseProductSyncConfigReturn {
  // API config state
  apiUrl: Ref<string>;
  authType: Ref<AuthType>;
  authHeader: Ref<string>;
  authValue: Ref<string>;
  productsPath: Ref<string>;
  productIdPath: Ref<string>;
  productNamePath: Ref<string>;
  productDescPath: Ref<string>;
  productImagesPath: Ref<string>;
  imageUrlExtractMode: Ref<'auto' | 'array' | 'string'>;
  imageUrlDelimiters: Ref<string>;
  imageObjectUrlPath: Ref<string>;
  imageArrayItemUrlPath: Ref<string>;
  // 7-group canonical mappings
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
  supportsDelta: Ref<boolean>;
  // Detail-by-id API (optional enrichment)
  detailEnabled: Ref<boolean>;
  detailApiUrl: Ref<string>;
  detailPath: Ref<string>;
  detailIdPath: Ref<string>;
  detailTimeoutSec: Ref<number>;
  detailRateLimitRps: Ref<number>;
  detailConcurrency: Ref<number>;
  detailRetryMax: Ref<number>;
  // Mapping gate (from saved config + validate-mapping)
  mappingReady: Ref<boolean>;
  mappingValidation: Ref<MappingValidationSnapshot | null>;
  // Failure tracking (read-only from config)
  consecutiveFailures: Ref<number>;
  syncFailed: Ref<boolean>;
  // Last sync metadata (read-only, from loaded config)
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
  loadConfig: () => Promise<FieldMapping[]>;
  saveConfig: (fieldMappings: FieldMapping[]) => Promise<SaveConfigResponse>;
  loadSyncHistory: (status?: string) => Promise<void>;
  loadSyncStats: (days?: number) => Promise<void>;
  resetSyncFailure: () => Promise<boolean>;
  resetConfig: () => void;
  refreshMappingValidation: () => Promise<void>;
}

export function useProductSyncConfig(): UseProductSyncConfigReturn {
  // ============================================
  // API CONFIG STATE
  // ============================================
  const apiUrl = ref('');
  const authType = ref<AuthType>('none');
  const authHeader = ref('Authorization');
  const authValue = ref('');
  const productsPath = ref('');
  const productIdPath = ref('id');
  const productNamePath = ref('name');
  const productDescPath = ref('description');
  const productImagesPath = ref('images');
  const imageUrlExtractMode = ref<'auto' | 'array' | 'string'>('auto');
  const imageUrlDelimiters = ref(',;|');
  const imageObjectUrlPath = ref('');
  const imageArrayItemUrlPath = ref('');

  // ============================================
  // 7-GROUP CANONICAL MAPPINGS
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
  const supportsDelta = ref(false);

  const detailEnabled = ref(false);
  const detailApiUrl = ref('');
  const detailPath = ref('');
  const detailIdPath = ref('');
  const detailTimeoutSec = ref(30);
  const detailRateLimitRps = ref(2);
  const detailConcurrency = ref(3);
  const detailRetryMax = ref(3);

  const mappingReady = ref(false);
  const mappingValidation = ref<MappingValidationSnapshot | null>(null);

  // Failure tracking (populated from loaded config, read-only in UI)
  const consecutiveFailures = ref(0);
  const syncFailed = ref(false);

  // ============================================
  // LAST SYNC METADATA (populated after sync runs)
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

  async function loadConfig(): Promise<FieldMapping[]> {
    isLoading.value = true;
    try {
      const { data } = await apiClient.get<ProductSyncConfig>('/product-sync/config');
      if (data?.api_url) {
        apiUrl.value = data.api_url || '';
        authType.value = data.auth?.type || 'none';
        authHeader.value = data.auth?.header || 'Authorization';
        authValue.value = data.auth?.value || '';
        productsPath.value = data.products_path || '';
        productIdPath.value = data.product_id_path || 'id';
        productNamePath.value = data.product_name_path || 'name';
        productDescPath.value = data.product_description_path || 'description';
        productImagesPath.value = data.product_images_path || 'images';
        imageUrlExtractMode.value = data.image_url_extract_mode || 'auto';
        imageUrlDelimiters.value = data.image_url_delimiters || ',;|';
        imageObjectUrlPath.value = data.image_object_url_path || '';
        imageArrayItemUrlPath.value = data.image_array_item_url_path || '';

        applyScheduleFromConfig(data.schedule);

        lastSyncAt.value = data.last_sync_at || '';
        lastSyncStatus.value = data.last_sync_status || '';
        lastSyncResult.value = data.last_sync_result ?? null;

        webhookSecret.value = data.webhook_secret || '';
        useHmac.value = data.use_hmac ?? false;
        alertWebhookUrl.value = data.alert_webhook_url || '';
        supportsDelta.value = data.supports_delta ?? false;
        consecutiveFailures.value = data.consecutive_failures ?? 0;
        syncFailed.value = data.sync_failed ?? false;

        detailEnabled.value = data.detail_enabled ?? false;
        detailApiUrl.value = data.detail_api_url || '';
        detailPath.value = data.detail_path || '';
        detailIdPath.value = data.detail_id_path || '';
        detailTimeoutSec.value = data.detail_timeout_sec ?? 30;
        detailRateLimitRps.value = data.detail_rate_limit_rps ?? 2;
        detailConcurrency.value = data.detail_concurrency ?? 3;
        detailRetryMax.value = data.detail_retry_max ?? 3;

        mappingReady.value = data.mapping_ready ?? false;
        mappingValidation.value = data.mapping_validation ?? null;

        // Load canonical mappings
        mappings.value = data.mappings || {};

        return data.field_mappings || [];
      }
      return [];
    } catch (error) {
      console.error('Failed to load config:', error);
      return [];
    } finally {
      isLoading.value = false;
    }
  }

  async function saveConfig(fieldMappings: FieldMapping[]): Promise<SaveConfigResponse> {
    isSaving.value = true;
    saveError.value = '';

    try {
      const useCanonical = Object.keys(mappings.value).length > 0;
      const payload: Record<string, any> = {
        api_url: apiUrl.value,
        auth_type: authType.value,
        auth_header: authHeader.value,
        auth_value: authValue.value,
        products_path: productsPath.value,
        product_id_path: productIdPath.value,
        schedule: buildSchedulePayload(),
        webhook_secret: webhookSecret.value || undefined,
        use_hmac: useHmac.value,
        alert_webhook_url: alertWebhookUrl.value || undefined,
        supports_delta: supportsDelta.value,
        detail_enabled: detailEnabled.value,
        detail_api_url: detailApiUrl.value || undefined,
        detail_path: detailPath.value || undefined,
        detail_id_path: detailIdPath.value || undefined,
        detail_timeout_sec: detailTimeoutSec.value,
        detail_rate_limit_rps: detailRateLimitRps.value,
        detail_concurrency: detailConcurrency.value,
        detail_retry_max: detailRetryMax.value,
      };

      if (useCanonical) {
        payload.mappings = mappings.value;
      } else {
        payload.product_name_path = productNamePath.value;
        payload.product_description_path = productDescPath.value;
        payload.product_images_path = productImagesPath.value || 'images';
        payload.image_url_extract_mode = imageUrlExtractMode.value;
        payload.image_url_delimiters = imageUrlDelimiters.value || ',;|';
        payload.image_object_url_path = imageObjectUrlPath.value || undefined;
        payload.image_array_item_url_path = imageArrayItemUrlPath.value || undefined;
        payload.field_mappings = fieldMappings;
      }

      const { data } = await apiClient.put<SaveConfigResponse>('/product-sync/config', payload);

      if (data.config) {
        mappingReady.value = data.config.mapping_ready ?? false;
        mappingValidation.value = data.config.mapping_validation ?? null;
      }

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
      const { data } = await apiClient.get<SyncHistoryResponse>('/product-sync/history', { params });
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
      const { data } = await apiClient.get<SyncStats>('/product-sync/stats', {
        params: { days },
      });
      syncStats.value = data;
    } catch (error) {
      console.error('Failed to load sync stats:', error);
    } finally {
      isLoadingStats.value = false;
    }
  }

  async function refreshMappingValidation(): Promise<void> {
    try {
      const { data } = await apiClient.post<MappingValidationSnapshot>('/product-sync/validate-mapping', {});
      mappingValidation.value = data;
      mappingReady.value = !!data.mapping_ready;
    } catch (error) {
      console.error('validate-mapping failed:', error);
    }
  }

  async function resetSyncFailure(): Promise<boolean> {
    try {
      await apiClient.post('/product-sync/reset-failure');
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
    productsPath.value = '';
    productIdPath.value = 'id';
    productNamePath.value = 'name';
    productDescPath.value = 'description';
    productImagesPath.value = 'images';
    imageUrlExtractMode.value = 'auto';
    imageUrlDelimiters.value = ',;|';
    imageObjectUrlPath.value = '';
    imageArrayItemUrlPath.value = '';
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
    detailEnabled.value = false;
    detailApiUrl.value = '';
    detailPath.value = '';
    detailIdPath.value = '';
    detailTimeoutSec.value = 30;
    detailRateLimitRps.value = 2;
    detailConcurrency.value = 3;
    detailRetryMax.value = 3;
    mappingReady.value = false;
    mappingValidation.value = null;
  }

  return {
    // API config state
    apiUrl,
    authType,
    authHeader,
    authValue,
    productsPath,
    productIdPath,
    productNamePath,
    productDescPath,
    productImagesPath,
    imageUrlExtractMode,
    imageUrlDelimiters,
    imageObjectUrlPath,
    imageArrayItemUrlPath,
    // 7-group canonical mappings
    mappings,
    // Schedule state
    scheduleEnabled,
    scheduleType,
    scheduleIntervalHours,
    scheduleIntervalMinutes,
    scheduleCronHour,
    scheduleCronMinute,
    scheduleCronDow,
    // Webhook / resilience settings
    webhookSecret,
    useHmac,
    alertWebhookUrl,
    supportsDelta,
    detailEnabled,
    detailApiUrl,
    detailPath,
    detailIdPath,
    detailTimeoutSec,
    detailRateLimitRps,
    detailConcurrency,
    detailRetryMax,
    mappingReady,
    mappingValidation,
    consecutiveFailures,
    syncFailed,
    // Last sync metadata
    lastSyncAt,
    lastSyncStatus,
    lastSyncResult,
    // Sync history
    syncHistory,
    isLoadingHistory,
    historyStatusFilter,
    // Stats
    syncStats,
    isLoadingStats,
    // Loading states
    isLoading,
    isSaving,
    // Error
    saveError,
    // Actions
    loadConfig,
    saveConfig,
    loadSyncHistory,
    loadSyncStats,
    resetSyncFailure,
    resetConfig,
    refreshMappingValidation,
  };
}
