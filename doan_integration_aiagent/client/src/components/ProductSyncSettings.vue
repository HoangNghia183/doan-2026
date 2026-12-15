<script setup lang="ts">
import {
  computed,
  onMounted,
  ref,
  watch,
} from 'vue';

import {
  AlertCircle,
  CheckCircle2,
  Loader2,
  RefreshCw,
  Save,
  X,
  XCircle,
} from 'lucide-vue-next';
import { toast } from 'vue-sonner';

import { AppButton } from '@/components/base';
import SyncApiConfig from '@/components/sync/SyncApiConfig.vue';
import SyncFieldMapping from '@/components/sync/SyncFieldMapping.vue';
import SyncHistoryTable from '@/components/sync/SyncHistoryTable.vue';
import SyncLivePreview from '@/components/sync/SyncLivePreview.vue';
// Sub-components
import SyncPageHeader from '@/components/sync/SyncPageHeader.vue';
import SyncScheduleConfig from '@/components/sync/SyncScheduleConfig.vue';
import SyncStatsRow from '@/components/sync/SyncStatsRow.vue';
import SyncWebhookConfig from '@/components/sync/SyncWebhookConfig.vue';
import { useConnectionTest } from '@/composables/useConnectionTest';
import { useFieldMapping } from '@/composables/useFieldMapping';
import { useProductSync } from '@/composables/useProductSync';
import { useProductSyncConfig } from '@/composables/useProductSyncConfig';
import { useSuggestMapping } from '@/composables/useSuggestMapping';
import type { SyncCompletedMessage, SyncFailedMessage, SyncProgressMessage, SyncStatusMessage } from '@/composables/useSyncStatusWS';

const props = defineProps<{ wsConnected: boolean, lastSyncMessage: SyncStatusMessage | null }>();

// ============================================
// CONFIGURATION
// ============================================
const {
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
  mappings,
  // Schedule
  scheduleEnabled,
  scheduleType,
  scheduleIntervalHours,
  scheduleIntervalMinutes,
  scheduleCronHour,
  scheduleCronMinute,
  scheduleCronDow,
  // Webhook / resilience
  webhookSecret,
  useHmac,
  alertWebhookUrl,
  supportsDelta,
  consecutiveFailures,
  syncFailed,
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
  // Last sync metadata
  lastSyncAt,
  lastSyncStatus,
  lastSyncResult,
  // History
  syncHistory,
  isLoadingHistory,
  historyStatusFilter,
  // Stats
  syncStats,
  // Actions
  loadConfig,
  saveConfig,
  loadSyncHistory,
  loadSyncStats,
  resetSyncFailure,
  isSaving,
  refreshMappingValidation,
} = useProductSyncConfig();

const {
  isLoading: isSuggestingMappings,
  defaultMappings,
  aiSuggested,
  error: suggestMappingError,
  suggestMapping,
  applyMapping,
} = useSuggestMapping();

type MappingMode = 'canonical' | 'legacy';
const mappingMode = ref<MappingMode>('legacy');

const CANONICAL_TEMPLATE: Record<string, any> = {
  search: { name: '', description: '', brand: '', tags: '' },
  category: { strategy: 'flat_string', category_name: '', object_path: '', name_field: 'name', id_field: 'id', parent_field: 'parentId', array_path: '' },
  variants: { strategy: 'from_product', array_path: '', sku: '', price: '', stock: '', attributes: '' },
  pricing: { base_price: '', sale_price: '', discount: '', stock: '', availability: '', min_order_qty: '' },
  detail: { warranty: '', shipping: '', return_policy: '', specs: '', weight: '', dimensions: '' },
  reviews: { reviews: '', average_rating: '' },
  media: { thumbnail: '', images: '' },
  custom_fields: [],
};

const hasCanonicalMappings = computed(() => Object.keys(mappings.value || {}).length > 0);

watch(
  () => mappings.value,
  (v) => {
    mappingMode.value = v && Object.keys(v).length > 0 ? 'canonical' : 'legacy';
  },
  { immediate: true, deep: true },
);

function switchMappingMode(mode: MappingMode) {
  mappingMode.value = mode;
  if (mode === 'canonical' && !hasCanonicalMappings.value) {
    mappings.value = JSON.parse(JSON.stringify(CANONICAL_TEMPLATE));
  }
  if (mode === 'legacy') {
    mappings.value = {};
  }
}

function getCanonicalValue(group: string, field: string): string {
  const g = mappings.value?.[group];
  if (!g) return '';
  const val = g[field];
  return val == null ? '' : String(val);
}

function setCanonicalValue(group: string, field: string, value: string) {
  if (!mappings.value[group]) mappings.value[group] = {};
  mappings.value[group][field] = value;
  mappings.value = { ...mappings.value };
}

function updateCustomFields(customFields: any[]) {
  mappings.value.custom_fields = customFields;
  mappings.value = { ...mappings.value };
}

async function handleSuggestCanonicalMappings() {
  const result = await suggestMapping({
    apiUrl: apiUrl.value,
    authType: authType.value,
    authHeader: authHeader.value,
    authValue: authValue.value,
    productsPath: productsPath.value,
    detailEnabled: detailEnabled.value,
    detailApiUrl: detailApiUrl.value,
    detailPath: detailPath.value,
    detailIdPath: detailIdPath.value || productIdPath.value,
  });
  if (!result.success) return;
  const preferred = aiSuggested.value || defaultMappings.value;
  if (preferred && Object.keys(preferred).length > 0) {
    mappings.value = applyMapping(preferred);
    mappingMode.value = 'canonical';
    toast.success('Đã áp dụng gợi ý mapping 7 nhóm. Lưu cấu hình để kiểm tra và bật đồng bộ.');
  }
}

// ============================================
// REAL-TIME SYNC STATUS (WebSocket)
// ============================================
interface SyncToast {
  id: number;
  type: 'success' | 'error';
  message: string;
}
let _toastSeq = 0;
const syncToasts = ref<SyncToast[]>([]);

function addToast(type: 'success' | 'error', message: string) {
  const id = ++_toastSeq;
  syncToasts.value.push({ id, type, message });
  setTimeout(() => {
    syncToasts.value = syncToasts.value.filter((t) => t.id !== id);
  }, 6000);
}

function dismissToast(id: number) {
  syncToasts.value = syncToasts.value.filter((t) => t.id !== id);
}

let _progressToastId: number | null = null;

function showSyncProgress(msg: SyncProgressMessage) {
  const text = `Đang đồng bộ: ${msg.processed}/${msg.total} sản phẩm...`;
  
  // Update existing progress toast or create new one
  if (_progressToastId !== null) {
    const t = syncToasts.value.find(x => x.id === _progressToastId);
    if (t) {
      t.message = text;
      return;
    }
  }
  
  _progressToastId = ++_toastSeq;
  syncToasts.value.push({ id: _progressToastId, type: 'success', message: text });
}

function showSyncComplete(msg: SyncCompletedMessage) {
  if (_progressToastId !== null) dismissToast(_progressToastId);
  _progressToastId = null;

  const source = msg.triggered_by === 'manual' ? 'Thủ công' : msg.triggered_by === 'webhook' ? 'Webhook' : 'Tự động';
  if (msg.errors > 0) {
    addToast('error', `Đồng bộ hoàn tất (${source}) — ${msg.created} mới, ${msg.updated} cập nhật, ${msg.errors} lỗi`);
  } else {
    addToast('success', `Đồng bộ hoàn tất (${source}) — ${msg.created} mới, ${msg.updated} cập nhật, ${msg.deactivated} ngừng HĐ`);
  }
  loadSyncHistory();
  loadSyncStats();
  loadConfig();
}

function showSyncFailure(msg: SyncFailedMessage) {
  if (_progressToastId !== null) dismissToast(_progressToastId);
  _progressToastId = null;

  addToast('error', `Đồng bộ thất bại lần ${msg.consecutive_failures}: ${msg.error || 'Lỗi không xác định'}`);
  syncFailed.value = true;
  consecutiveFailures.value = msg.consecutive_failures;
}

watch(() => props.lastSyncMessage, (message) => {
  if (message?.type === 'sync_progress') showSyncProgress(message);
  if (message?.type === 'sync_completed' && message.event_type !== 'order_sync') showSyncComplete(message);
  if (message?.type === 'sync_failed') showSyncFailure(message);
});

// ============================================
// CONNECTION TESTING
// ============================================
const {
  sampleProduct,
  detailSample,
  mergedSample,
  extractedPaths,
  totalProducts,
  testConnection,
  isTesting,
  testError,
  testSuccess,
} = useConnectionTest({
  apiUrl,
  authType,
  authHeader,
  authValue,
  productsPath,
  detailEnabled,
  detailApiUrl,
  detailPath,
  detailIdPath,
});

// ============================================
// FIELD MAPPING
// ============================================
const {
  fieldMappings,
  existingFields,
  expandedPaths,
  fieldTypeOptions,
  loadFieldDefinitions,
  autoAddAllFields,
  setFieldMappings,
  toggleField,
  removeMapping,
  toggleMappingConfig,
  toggleExpand,
  isConfigExpanded,
  isPathMapped,
  areAllChildrenMapped,
  getTopLevelPaths,
  getChildPaths,
  hasChildren,
} = useFieldMapping();

// ============================================
// SYNC OPERATION
// ============================================
const { triggerSync, isSyncing, syncError, syncMessage } = useProductSync();

// ============================================
// COMPUTED
// ============================================
const lastSyncFormatted = computed(() => {
  if (!lastSyncAt.value) return null;
  try {
    return new Date(lastSyncAt.value).toLocaleString('vi-VN', {
      dateStyle: 'short',
      timeStyle: 'medium',
    });
  } catch {
    return lastSyncAt.value;
  }
});

// Ensure canonical mapping mode is initialized
watch(
  () => sampleProduct.value,
  (val) => {
    if (val && mappingMode.value === 'legacy' && !hasCanonicalMappings.value) {
      mappings.value = JSON.parse(JSON.stringify(CANONICAL_TEMPLATE));
      mappingMode.value = 'canonical';
    }
  },
);

// ============================================
// LIFECYCLE
// ============================================
const syncBlockedReasons = computed(() => mappingValidation.value?.missing_requirements ?? []);

onMounted(async () => {
  const [existingMappings] = await Promise.all([loadConfig(), loadFieldDefinitions()]);
  if (existingMappings.length > 0) {
    setFieldMappings(existingMappings);
  }
  await Promise.all([loadSyncHistory(), loadSyncStats(), refreshMappingValidation()]);
});

// ============================================
// ACTIONS
// ============================================
async function handleTestConnection() {
  const success = await testConnection();
  if (success) {
    autoAddAllFields(extractedPaths.value);
  }
}

async function handleSaveConfig() {
  const result = await saveConfig(fieldMappings.value);
  await loadFieldDefinitions();
  await refreshMappingValidation();

  const createdCount = result.created_fields?.length || 0;
  if (createdCount > 0) {
    toast.success(`Đã lưu cấu hình và tạo ${createdCount} field mới!`)
  } else {
    toast.success('Đã lưu cấu hình thành công!')
  }
}

async function handleTriggerSync() {
  const success = await triggerSync();
  if (success) {
    toast.success(syncMessage.value);
    await loadConfig();
    await Promise.all([loadSyncHistory(), loadSyncStats()]);
  }
}

async function handleResetFailure() {
  const ok = await resetSyncFailure();
  if (ok) {
    toast.success('Đã reset trạng thái lỗi. Lịch đồng bộ tự động đã được kích hoạt lại.')
  }
}

async function handleFilterHistory(status: string) {
  historyStatusFilter.value = status;
  await loadSyncHistory(status);
}

function handleDiscard() {
  loadConfig();
  toast.info('Đã khôi phục cấu hình ban đầu.');
}

// Watch sync errors
watch(syncError, (error) => {
  if (error) {
    testError.value = error;
  }
});
</script>

<template>
  <div class="space-y-6 relative">
    <!-- Real-time sync toast notifications -->
    <Transition name="toast-fade">
      <div
        v-if="syncToasts.length"
        class="fixed bottom-4 right-4 z-50 flex flex-col gap-2 max-w-sm"
      >
        <div
          v-for="t in syncToasts"
          :key="t.id"
          class="flex items-start gap-3 rounded-xl border px-4 py-3 shadow-lg text-sm backdrop-blur-md"
          :class="t.type === 'success'
            ? 'bg-emerald-50/95 border-emerald-200 text-emerald-800'
            : 'bg-red-50/95 border-red-200 text-red-800'"
        >
          <CheckCircle2 v-if="t.type === 'success'" class="h-4 w-4 mt-0.5 shrink-0 text-emerald-600" />
          <XCircle v-else class="h-4 w-4 mt-0.5 shrink-0 text-red-600" />
          <span class="flex-1">{{ t.message }}</span>
          <button @click="dismissToast(t.id)" class="shrink-0 opacity-60 hover:opacity-100 transition-opacity">
            <X class="h-3.5 w-3.5" />
          </button>
        </div>
      </div>
    </Transition>

    <!-- 1. Page Header -->
    <SyncPageHeader />

    <!-- 2. Stats Cards Row -->
    <SyncStatsRow
      :sync-stats="syncStats"
      :last-sync-status="lastSyncStatus || (!historyStatusFilter ? syncHistory[0]?.level ?? null : null)"
      :ws-connected="wsConnected"
    />

    <!-- 3. API Config + Live Preview (side by side) -->
    <div class="grid grid-cols-1 lg:grid-cols-5 gap-4">
      <div class="lg:col-span-3">
        <SyncApiConfig
          v-model:api-url="apiUrl"
          v-model:auth-type="authType"
          v-model:auth-header="authHeader"
          v-model:auth-value="authValue"
          v-model:products-path="productsPath"
          v-model:detail-enabled="detailEnabled"
          v-model:detail-api-url="detailApiUrl"
          v-model:detail-path="detailPath"
          v-model:detail-id-path="detailIdPath"
          v-model:detail-timeout-sec="detailTimeoutSec"
          v-model:detail-rate-limit-rps="detailRateLimitRps"
          v-model:detail-concurrency="detailConcurrency"
          v-model:detail-retry-max="detailRetryMax"
          :is-testing="isTesting"
          :test-error="testError"
          :test-success="testSuccess"
          :total-products="totalProducts"
          @test-connection="handleTestConnection"
        />
      </div>
      <div class="lg:col-span-2">
        <SyncLivePreview
          :sample-product="sampleProduct"
          :detail-sample="detailSample"
          :merged-sample="mergedSample"
          @refresh="handleTestConnection"
        />
      </div>
    </div>

    <!-- 4. Lịch đồng bộ tự động -->
    <SyncScheduleConfig
      v-model:schedule-enabled="scheduleEnabled"
      v-model:schedule-type="scheduleType"
      v-model:schedule-interval-hours="scheduleIntervalHours"
      v-model:schedule-interval-minutes="scheduleIntervalMinutes"
      v-model:schedule-cron-hour="scheduleCronHour"
      v-model:schedule-cron-minute="scheduleCronMinute"
      v-model:schedule-cron-dow="scheduleCronDow"
    />

    <!-- 5. Webhook & Độ bền -->
    <SyncWebhookConfig
      v-model:webhook-secret="webhookSecret"
      v-model:use-hmac="useHmac"
      v-model:alert-webhook-url="alertWebhookUrl"
      v-model:supports-delta="supportsDelta"
    />

    <!-- Mapping readiness -->
    <div
      v-if="!mappingReady && syncBlockedReasons.length"
      class="rounded-xl border border-amber-200 bg-amber-50/90 px-4 py-3 text-sm text-amber-900"
    >
      <div class="flex items-start gap-2">
        <AlertCircle class="h-4 w-4 mt-0.5 shrink-0 text-amber-600" />
        <div>
          <p class="font-semibold">Chưa thể đồng bộ — hoàn tất mapping tối thiểu</p>
          <ul class="mt-2 list-disc list-inside text-xs space-y-0.5 opacity-90">
            <li v-for="(r, i) in syncBlockedReasons" :key="i">{{ r }}</li>
          </ul>
          <p class="mt-2 text-[11px] text-amber-800/80">
            Lưu cấu hình sau khi sửa mapping; nút đồng bộ dựa trên cấu hình đã lưu trên máy chủ.
          </p>
        </div>
      </div>
    </div>

    <!-- 6. Field Mapping (with AI button + Save/Sync) -->
    <SyncFieldMapping
      :mappings="mappings"
      :is-suggesting="isSuggestingMappings"
      :disable-suggest="!apiUrl"
      :is-saving="isSaving"
      :is-syncing="isSyncing"
      :disable-actions="!apiUrl"
      :disable-sync="!mappingReady"
      @update:value="setCanonicalValue"
      @update:custom-fields="updateCustomFields"
      @suggest="handleSuggestCanonicalMappings"
      @save="handleSaveConfig"
      @sync="handleTriggerSync"
    />

    <!-- 7. Lịch sử đồng bộ gần đây -->
    <SyncHistoryTable
      :history="syncHistory"
      :is-loading="isLoadingHistory"
      :status-filter="historyStatusFilter"
      @filter="handleFilterHistory"
      @refresh="() => loadSyncHistory(historyStatusFilter)"
    />

  </div>
</template>

<style scoped>
.toast-fade-enter-active,
.toast-fade-leave-active {
  transition: opacity 0.3s ease, transform 0.3s ease;
}
.toast-fade-enter-from,
.toast-fade-leave-to {
  opacity: 0;
  transform: translateY(8px);
}
</style>
