<script setup lang="ts">
import { RefreshCw } from 'lucide-vue-next';
import { computed, ref } from 'vue';

const KEY_FIELDS = new Set([
  'name', 'title', 'description', 'price', 'id', 'sku',
  'brand', 'category', 'images', 'thumbnail', 'stock',
  'sale_price', 'discount', 'tags', 'variants', 'reviews',
]);

type PreviewTab = 'list' | 'detail' | 'merged';

const props = defineProps<{
  sampleProduct: Record<string, any> | null
  detailSample?: Record<string, any> | null
  mergedSample?: Record<string, any> | null
  refreshDisabled?: boolean
  staticSample?: boolean
}>();

const emit = defineEmits<{
  refresh: []
}>();

const activeTab = ref<PreviewTab>('list');

// Auto-switch to merged when available
const hasDetail = computed(() => !!props.detailSample);
const hasMerged = computed(() => !!props.mergedSample);

const currentData = computed(() => {
  if (activeTab.value === 'merged' && props.mergedSample) return props.mergedSample;
  if (activeTab.value === 'detail' && props.detailSample) return props.detailSample;
  return props.sampleProduct;
});

const fieldCount = computed(() => {
  if (!currentData.value) return 0;
  return Object.keys(currentData.value).length;
});

function highlightJson(data: Record<string, any> | null): string {
  if (!data) return '';
  try {
    const json = JSON.stringify(data, null, 2)
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;');
    return json.replace(
      /"([^"]+)":/g,
      (match, key) => {
        if (KEY_FIELDS.has(key.toLowerCase())) {
          return `<span class="text-amber-400 font-semibold">"${key}"</span>:`;
        }
        return `<span class="text-sky-400">"${key}"</span>:`;
      }
    );
  } catch {
    return '';
  }
}

const highlightedJson = computed(() => highlightJson(currentData.value));

const placeholderText = '// Chưa có dữ liệu.\n// Nhấn "Test kết nối" để tải dữ liệu mẫu.';

const tabs = computed<{ key: PreviewTab; label: string; available: boolean }[]>(() => [
  { key: 'list', label: 'List API', available: !!props.sampleProduct },
  { key: 'detail', label: 'Detail API', available: hasDetail.value },
  { key: 'merged', label: 'Merged', available: hasMerged.value },
]);
</script>

<template>
  <div class="rounded-xl bg-[#1e1e2e] border border-slate-700/50 overflow-hidden flex flex-col h-full max-h-[480px]">
    <!-- Title bar -->
    <div class="flex items-center justify-between px-4 py-2.5 bg-[#181825] border-b border-slate-700/50 shrink-0">
      <div v-if="!staticSample" class="flex items-center gap-2">
        <span class="w-3 h-3 rounded-full bg-red-500" />
        <span class="w-3 h-3 rounded-full bg-amber-400" />
        <span class="w-3 h-3 rounded-full bg-emerald-500" />
      </div>
      <span :class="staticSample ? 'text-xs font-medium text-slate-200' : 'text-[11px] font-mono text-muted-foreground'">Xem trước dữ liệu</span>
      <button
        type="button"
        aria-label="Tải lại dữ liệu xem trước"
        :disabled="refreshDisabled"
        class="grid size-8 place-items-center rounded-md text-slate-400 transition-colors hover:bg-slate-700/50 hover:text-slate-200 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-slate-400 disabled:opacity-50"
        @click="emit('refresh')"
      >
        <RefreshCw class="w-3.5 h-3.5" />
      </button>
    </div>

    <!-- Tabs (only when detail data exists) -->
    <div
      v-if="sampleProduct && (hasDetail || hasMerged)"
      class="flex items-center gap-0 bg-[#181825] border-b border-slate-700/50 px-2 shrink-0"
    >
      <button
        v-for="tab in tabs"
        :key="tab.key"
        :disabled="!tab.available"
        class="px-3 py-1.5 text-[11px] font-mono transition-colors relative"
        :class="[
          activeTab === tab.key
            ? 'text-slate-200'
            : tab.available
              ? 'text-muted-foreground hover:text-slate-300'
              : 'text-secondary-foreground cursor-not-allowed',
        ]"
        @click="tab.available && (activeTab = tab.key)"
      >
        {{ tab.label }}
        <!-- Active indicator -->
        <span
          v-if="activeTab === tab.key"
          class="absolute bottom-0 left-1 right-1 h-0.5 rounded-full"
          :class="tab.key === 'merged' ? 'bg-emerald-500' : tab.key === 'detail' ? 'bg-sky-500' : 'bg-amber-400'"
        />
        <!-- Badge for merged -->
        <span
          v-if="tab.key === 'merged' && tab.available"
          class="ml-1 px-1 py-0 text-[9px] rounded bg-emerald-500/20 text-emerald-400"
        >
          ✓
        </span>
      </button>
    </div>

    <!-- Code content -->
    <div class="flex-1 overflow-auto p-4 min-h-0">
      <pre v-if="currentData" class="text-xs leading-relaxed font-mono text-slate-300 whitespace-pre-wrap break-words" v-html="highlightedJson" />
      <pre v-else class="whitespace-pre-wrap text-xs font-mono leading-relaxed" :class="staticSample ? 'text-slate-300' : 'text-muted-foreground'">{{ staticSample ? 'Kiểm tra kết nối để tải dữ liệu mẫu' : placeholderText }}</pre>
    </div>

    <!-- Footer -->
    <div v-if="currentData && !staticSample" class="px-4 py-2 bg-[#181825] border-t border-slate-700/50 flex items-center justify-between shrink-0">
      <span class="text-[10px] text-muted-foreground font-mono">
        {{ fieldCount }} trường
      </span>
      <div class="flex items-center gap-3">
        <span class="text-[10px] text-amber-400 font-mono flex items-center gap-1">
          <span class="w-1.5 h-1.5 rounded-full bg-amber-400" />
          Key fields
        </span>
        <span
          v-if="activeTab === 'merged'"
          class="text-[10px] text-emerald-400 font-mono flex items-center gap-1"
        >
          <span class="w-1.5 h-1.5 rounded-full bg-emerald-400 animate-pulse" />
          MERGED
        </span>
        <span v-else class="text-[10px] text-emerald-500 font-mono flex items-center gap-1">
          <span class="w-1.5 h-1.5 rounded-full bg-emerald-500 animate-pulse" />
          LIVE
        </span>
      </div>
    </div>
  </div>
</template>
