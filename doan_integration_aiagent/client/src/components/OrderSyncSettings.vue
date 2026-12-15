<script setup lang="ts">
import {
  computed,
  onMounted,
  ref,
  watch,
} from 'vue';

import {
  CheckCircle2,
  RefreshCw,
  X,
  XCircle,
} from 'lucide-vue-next';

import { toast } from 'vue-sonner';
import { AppButton } from '@/components/base';

import { useOrderSyncConfig } from '@/composables/useOrderSyncConfig';
import { useOrderSync } from '@/composables/useOrderSync';
import apiClient from '@/services/api';
import {
  type SyncCompletedMessage,
  useSyncStatusWS,
} from '@/composables/useSyncStatusWS';

// Sub-components
import SyncPageHeader from '@/components/sync/SyncPageHeader.vue';
import SyncStatsRow from '@/components/sync/SyncStatsRow.vue';
import SyncApiConfig from '@/components/sync/SyncApiConfig.vue';
import SyncLivePreview from '@/components/sync/SyncLivePreview.vue';
import SyncFieldMapping from '@/components/sync/SyncFieldMapping.vue';
import SyncScheduleConfig from '@/components/sync/SyncScheduleConfig.vue';
import SyncWebhookConfig from '@/components/sync/SyncWebhookConfig.vue';
import SyncHistoryTable from '@/components/sync/SyncHistoryTable.vue';

// ============================================
// CONFIGURATION
// ============================================
const {
  apiUrl,
  authType,
  authHeader,
  authValue,
  ordersPath,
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
  consecutiveFailures,
  syncFailed,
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
} = useOrderSyncConfig();

const CANONICAL_TEMPLATE: Record<string, any> = {
  identify: { external_order_id: '', created_at: '' },
  customer: { phone: '', name: '', email: '', address: '' },
  financials: { total_amount: '', subtotal: '', discount_amount: '', shipping_fee: '', currency: '', payment_status: '' },
  status: { status: '', tracking_code: '', tracking_url: '', carrier: '' },
  items: { array_path: '', product_id: '', name: '', quantity: '', price: '' },
  extra: {},
};

const hasCanonicalMappings = computed(() => Object.keys(mappings.value || {}).length > 0);

watch(
  () => mappings.value,
  (v) => {
    if (!v || Object.keys(v).length === 0) {
      mappings.value = JSON.parse(JSON.stringify(CANONICAL_TEMPLATE));
    }
  },
  { immediate: true, deep: true },
);

function setCanonicalValue(group: string, field: string, value: string) {
  if (!mappings.value[group]) mappings.value[group] = {};
  mappings.value[group][field] = value;
  mappings.value = { ...mappings.value };
}

function updateCustomFields(customFields: any[]) {
  // Not heavily used for orders yet, but mapped to "extra" if needed
  mappings.value.extra = { ...mappings.value.extra, _custom: customFields };
  mappings.value = { ...mappings.value };
}

// ============================================
// REAL-TIME SYNC STATUS (WebSocket)
// ============================================
const { connected: wsConnected } = useSyncStatusWS();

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

window.addEventListener('sync:completed', (e) => {
  const msg = (e as CustomEvent<SyncCompletedMessage>).detail;
  if (msg.event_type === 'order_sync') {
    const source = msg.triggered_by === 'manual' ? 'Thủ công' : msg.triggered_by === 'webhook' ? 'Webhook' : 'Tự động';
    if (msg.errors > 0) {
      addToast('error', `Đồng bộ đơn hàng hoàn tất (${source}) — ${msg.created} mới, ${msg.updated} cập nhật, ${msg.errors} lỗi`);
    } else {
      addToast('success', `Đồng bộ đơn hàng hoàn tất (${source}) — ${msg.created} mới, ${msg.updated} cập nhật, ${msg.deactivated} ngừng HĐ`);
    }
    loadSyncHistory();
    loadSyncStats();
    loadConfig();
  }
});

// ============================================
// SYNC OPERATION
// ============================================
const { triggerSync, isSyncing, syncError, syncMessage } = useOrderSync();

// ============================================
// LIFECYCLE
// ============================================
onMounted(async () => {
  await loadConfig();
  await Promise.all([loadSyncHistory(), loadSyncStats()]);
});

// ============================================
// ACTIONS
// ============================================
const isTesting = ref(false);
const testError = ref<string | null>(null);
const testSuccess = ref(false);
const totalOrders = ref(0);
const sampleOrder = ref<Record<string, unknown> | null>(null);

async function handleTestConnection() {
  if (isTesting.value) return;
  const url = apiUrl.value.trim();
  testError.value = null;
  testSuccess.value = false;
  totalOrders.value = 0;
  sampleOrder.value = null;
  if (!url) {
    testError.value = 'Vui lòng nhập địa chỉ API.';
    return;
  }

  isTesting.value = true;
  try {
    const { data } = await apiClient.post('/order-sync/test', {
      api_url: url,
      auth_type: authType.value,
      auth_header: authHeader.value,
      auth_value: authValue.value,
      orders_path: ordersPath.value.trim(),
    });
    if (!data.success) {
      testError.value = data.error || 'Không thể kết nối API đơn hàng.';
      return;
    }
    testSuccess.value = true;
    totalOrders.value = data.total_orders ?? 0;
    sampleOrder.value = data.sample_order ?? null;
  } catch {
    testError.value = 'Không thể kiểm tra kết nối API đơn hàng. Vui lòng thử lại.';
  } finally {
    isTesting.value = false;
  }
}

async function handleSaveConfig() {
  const result = await saveConfig();
  if (result.success !== false) {
    toast.success('Đã lưu cấu hình đồng bộ đơn hàng thành công!');
  } else {
    toast.error('Có lỗi xảy ra: ' + result.error);
  }
}

async function handleTriggerSync() {
  const success = await triggerSync();
  if (success) {
    toast.success(syncMessage.value);
    await loadConfig();
    await Promise.all([loadSyncHistory(), loadSyncStats()]);
  } else if (syncError.value) {
    toast.error(syncError.value);
  }
}

async function handleResetFailure() {
  const ok = await resetSyncFailure();
  if (ok) {
    toast.success('Đã reset trạng thái lỗi.');
  }
}

async function handleFilterHistory(status: string) {
  historyStatusFilter.value = status;
  await loadSyncHistory(status);
}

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
    <div class="flex flex-wrap items-start justify-between gap-3">
      <SyncPageHeader title="Đồng bộ đơn hàng" description="Kết nối API, ánh xạ dữ liệu và theo dõi các lượt đồng bộ đơn hàng." />
      <AppButton :loading="isSyncing" :disabled="!apiUrl.trim()" @click="handleTriggerSync">
        <RefreshCw v-if="!isSyncing" class="size-4" />
        Đồng bộ ngay
      </AppButton>
    </div>

    <!-- 2. Stats Cards Row -->
    <SyncStatsRow
      item-kind="orders"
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
          v-model:products-path="ordersPath"
          path-label="Đường dẫn mảng đơn hàng (JSON Path)"
          item-label="đơn hàng"
          data-path-example="orders"
          :show-detail="false"
          :is-testing="isTesting"
          :test-error="testError"
          :test-success="testSuccess"
          :total-products="totalOrders"
          @test-connection="handleTestConnection"
        />
      </div>
      <div class="lg:col-span-2">
        <SyncLivePreview
          :sample-product="sampleOrder"
          title="Xem trước kết quả"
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
      :supports-delta="false"
      webhook-endpoint="/api/v1/integrations/order-events"
    />

    <!-- 6. Field Mapping (with Save/Sync) -->
    <SyncFieldMapping
      :mappings="mappings"
      :is-saving="isSaving"
      :disable-actions="false"
      hide-sync-action
      mapping-type="order"
      @update:value="setCanonicalValue"
      @update:custom-fields="updateCustomFields"
      @save="handleSaveConfig"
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
