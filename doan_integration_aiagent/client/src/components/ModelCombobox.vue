<template>
  <div ref="rootRef" class="relative">
    <!-- Input with dropdown toggle -->
    <div class="relative">
      <input
        v-model="searchQuery"
        type="text"
        :placeholder="placeholder"
        :disabled="disabled"
        class="w-full rounded-lg border border-gray-300 px-3 py-2 pr-10 text-sm focus:border-blue-500 focus:outline-none focus:ring-2 focus:ring-blue-500/20 disabled:bg-gray-100"
        @focus="showDropdown = true"
        @input="handleInput"
        @keydown.escape="showDropdown = false"
        @keydown.enter.prevent="selectFirstMatch"
        @keydown.down.prevent="focusNext"
        @keydown.up.prevent="focusPrev"
      />
      <button
        type="button"
        aria-label="Danh sách model"
        :aria-expanded="showDropdown"
        class="absolute right-2 top-1/2 -translate-y-1/2 text-gray-400 hover:text-muted-foreground"
        @click="toggleDropdown"
      >
        <Loader2 v-if="loading" class="h-4 w-4 animate-spin" />
        <ChevronDown
          v-else
          class="h-4 w-4 transition-transform"
          :class="{ 'rotate-180': showDropdown }"
        />
      </button>
    </div>

    <!-- Dropdown -->
    <Transition
      enter-active-class="transition ease-out duration-100"
      enter-from-class="transform opacity-0 scale-95"
      enter-to-class="transform opacity-100 scale-100"
      leave-active-class="transition ease-in duration-75"
      leave-from-class="transform opacity-100 scale-100"
      leave-to-class="transform opacity-0 scale-95"
    >
      <div
        v-show="showDropdown"
        class="mt-1 max-h-60 w-full overflow-auto rounded-lg border border-border bg-card py-1"
        :class="inlineDropdown ? 'relative' : 'absolute z-50 shadow-lg'"
      >
        <!-- Loading -->
        <div v-if="loading" class="px-3 py-6 text-center text-sm text-muted-foreground">
          <Loader2 class="mx-auto h-5 w-5 animate-spin" />
          <p class="mt-2">Đang tải danh sách models...</p>
        </div>

        <!-- Error -->
        <div v-else-if="error" class="px-3 py-4 text-center text-sm">
          <AlertCircle class="mx-auto h-5 w-5 text-red-500" />
          <p class="mt-2 text-red-600">{{ error }}</p>
          <button
            v-if="canRetry"
            @click="fetchModels"
            class="mt-2 text-xs text-blue-600 hover:underline"
          >
            Thử lại
          </button>
        </div>

        <!-- No API Key -->
        <div v-else-if="!apiKey" class="px-3 py-4 text-center text-sm text-muted-foreground">
          <Key class="mx-auto h-5 w-5 text-gray-400" />
          <p class="mt-2">Vui lòng nhập API key trước</p>
        </div>

        <p v-else-if="!accountReady" class="px-3 py-4 text-center text-sm text-muted-foreground">
          Nhập Cloudflare Account ID để xem danh sách model.
        </p>

        <!-- Models list -->
        <template v-else-if="filteredModels.length > 0">
          <!-- Chat models -->
          <div v-if="chatModels.length > 0">
            <div class="px-3 py-1 text-xs font-semibold uppercase text-gray-400">Models Chat</div>
            <button
              v-for="(model, idx) in chatModels"
              :key="model.id"
              :ref="
                (el) => {
                  if (el) itemRefs[idx] = el as HTMLElement;
                }
              "
              type="button"
              class="w-full px-3 py-2 text-left text-sm hover:bg-gray-100"
              :class="{ 'bg-blue-50': model.id === modelValue }"
              @click="selectModel(model)"
            >
              <span class="font-medium">{{ model.name }}</span>
              <span v-if="model.id !== model.name" class="ml-2 text-xs text-gray-400">{{
                model.id
              }}</span>
            </button>
          </div>

          <!-- Embedding models -->
          <div v-if="embeddingModels.length > 0">
            <div
              class="mt-1 border-t border-gray-100 px-3 py-1 text-xs font-semibold uppercase text-gray-400"
            >
              Models Embedding
            </div>
            <button
              v-for="model in embeddingModels"
              :key="model.id"
              type="button"
              class="w-full px-3 py-2 text-left text-sm hover:bg-gray-100"
              :class="{ 'bg-purple-50': model.id === modelValue }"
              @click="selectModel(model)"
            >
              <span class="font-medium">{{ model.name }}</span>
              <span v-if="model.id !== model.name" class="ml-2 text-xs text-gray-400">{{
                model.id
              }}</span>
            </button>
          </div>
        </template>

        <!-- Empty -->
        <div
          v-else-if="models.length === 0 && !loading"
          class="px-3 py-4 text-center text-sm text-muted-foreground"
        >
          <p>Không tìm thấy model nào</p>
          <p class="mt-1 text-xs">Bạn có thể nhập tên model thủ công</p>
        </div>

        <!-- No match in search -->
        <div v-else class="px-3 py-4 text-center text-sm text-muted-foreground">
          <p>Không có model phù hợp</p>
          <button @click="useCustomModel" class="mt-2 text-xs text-blue-600 hover:underline">
            Sử dụng "{{ searchQuery }}" làm model
          </button>
        </div>
      </div>
    </Transition>
  </div>
</template>

<script setup lang="ts">
import {
  computed,
  onMounted,
  onUnmounted,
  ref,
  watch,
} from 'vue';

import {
  AlertCircle,
  ChevronDown,
  Key,
  Loader2,
} from 'lucide-vue-next';

import apiClient from '@/services/api';

interface AvailableModel {
  id: string;
  name: string;
  model_type: 'chat' | 'embedding' | 'other';
}

interface Props {
  inlineDropdown?: boolean;
  modelValue: string;
  provider: string;
  apiKey: string;
  baseUrl?: string;
  placeholder?: string;
  disabled?: boolean;
}

const props = withDefaults(defineProps<Props>(), {
  placeholder: 'Chọn hoặc nhập tên model...',
  disabled: false,
});

const emit = defineEmits<{
  'update:modelValue': [value: string];
}>();

// State
const rootRef = ref<HTMLElement | null>(null);
const itemRefs = ref<HTMLElement[]>([]);
const showDropdown = ref(false);
const loading = ref(false);
const error = ref<string | null>(null);
const canRetry = ref(false);
const models = ref<AvailableModel[]>([]);
const searchQuery = ref(props.modelValue || '');
const focusedIndex = ref(-1);
let activeRequest: AbortController | undefined
const accountReady = computed(() => props.provider !== 'cloudflare' || (
  /(?:^|\/accounts\/)[a-f0-9]{32}(?:\/ai(?:\/v1)?)?\/?$/i.test(props.baseUrl?.trim() || '')
))

// Computed
const filteredModels = computed(() => {
  if (!searchQuery.value) return models.value;
  const query = searchQuery.value.toLowerCase();
  return models.value.filter(
    (m) => m.id.toLowerCase().includes(query) || m.name.toLowerCase().includes(query)
  );
});

const chatModels = computed(() => filteredModels.value.filter((m) => m.model_type === 'chat'));

const embeddingModels = computed(() =>
  filteredModels.value.filter((m) => m.model_type === 'embedding')
);

// Parse error message to show user-friendly Vietnamese text
function parseErrorMessage(rawError: string): string {
  const errorLower = rawError.toLowerCase();

  if (/api_key_expired|api key (has )?expired/.test(errorLower)) {
    return 'Nhà cung cấp báo API key đã hết hạn';
  }

  if (
    errorLower.includes('api_key_invalid') ||
    errorLower.includes('api key not valid') ||
    errorLower.includes('invalid api key')
  ) {
    return 'API key không hợp lệ';
  }
  if (errorLower.includes('quota')) {
    return 'Kiểm tra quota và thanh toán của dự án chứa API key';
  }
  if (errorLower.includes('rate limit')) {
    return 'Nhà cung cấp đang giới hạn số yêu cầu. Vui lòng thử lại sau';
  }
  if (errorLower.includes('permission') || errorLower.includes('forbidden')) {
    return 'Không có quyền truy cập';
  }
  if (errorLower.includes('timeout') || errorLower.includes('timed out')) {
    return 'Kết nối quá thời gian chờ';
  }
  if (errorLower.includes('network') || errorLower.includes('connection')) {
    return 'Lỗi kết nối mạng';
  }
  if (errorLower.includes('not found')) {
    return 'Không tìm thấy dịch vụ';
  }

  // Default: just show a generic message
  return 'Không thể tải danh sách models';
}

// Methods
async function fetchModels() {
  const apiKey = props.apiKey.trim();
  activeRequest?.abort()
  if (!apiKey || !props.provider || !accountReady.value) {
    models.value = [];
    return;
  }

  const request = new AbortController()
  activeRequest = request
  loading.value = true;
  error.value = null;
  canRetry.value = false;

  try {
    const payload: { provider: string; api_key: string; base_url?: string } = {
      provider: props.provider,
      api_key: apiKey,
    };
    const bu = props.baseUrl?.trim();
    if (bu) {
      payload.base_url = bu;
    }

    const response = await apiClient.post('/models/available', payload, { signal: request.signal });
    if (request.signal.aborted) return

    if (response.data.error) {
      error.value = parseErrorMessage(response.data.error);
      canRetry.value = true;
      models.value = [];
    } else {
      models.value = response.data.models || [];
      error.value = null;
    }
  } catch (err: unknown) {
    if (request.signal.aborted) return
    const apiError = err as { response?: { data?: { detail?: string } }; message?: string };
    const rawError = apiError.response?.data?.detail || apiError.message || 'Unknown error';
    error.value = parseErrorMessage(rawError);
    canRetry.value = true;
    models.value = [];
  } finally {
    if (activeRequest === request) loading.value = false;
  }
}

function handleInput() {
  emit('update:modelValue', searchQuery.value);
  if (!showDropdown.value) {
    showDropdown.value = true;
  }
}

function selectModel(model: AvailableModel) {
  searchQuery.value = model.id;
  emit('update:modelValue', model.id);
  showDropdown.value = false;
}

function selectFirstMatch() {
  const firstModel = filteredModels.value[0];
  if (firstModel) {
    selectModel(firstModel);
  } else if (searchQuery.value) {
    emit('update:modelValue', searchQuery.value);
    showDropdown.value = false;
  }
}

function useCustomModel() {
  emit('update:modelValue', searchQuery.value);
  showDropdown.value = false;
}

function toggleDropdown() {
  showDropdown.value = !showDropdown.value;
}

function focusNext() {
  if (focusedIndex.value < filteredModels.value.length - 1) {
    focusedIndex.value++;
    itemRefs.value[focusedIndex.value]?.scrollIntoView({ block: 'nearest' });
  }
}

function focusPrev() {
  if (focusedIndex.value > 0) {
    focusedIndex.value--;
    itemRefs.value[focusedIndex.value]?.scrollIntoView({ block: 'nearest' });
  }
}

// Click outside handler
function handleClickOutside(e: MouseEvent) {
  const target = e.target as Node;
  if (!rootRef.value?.contains(target)) {
    showDropdown.value = false;
  }
}

// Watch for provider/apiKey changes to refetch models
watch(
  () => [props.provider, props.apiKey, props.baseUrl],
  (_, __, onCleanup) => {
    activeRequest?.abort()
    loading.value = false
    error.value = null
    models.value = []
    if (!props.apiKey || !props.provider || !accountReady.value) return
    loading.value = true
    const timer = window.setTimeout(fetchModels, 300)
    onCleanup(() => window.clearTimeout(timer))
  },
  { immediate: true }
);

// Sync external modelValue changes
watch(
  () => props.modelValue,
  (newVal) => {
    if (newVal !== searchQuery.value) {
      searchQuery.value = newVal;
    }
  }
);

onMounted(() => {
  document.addEventListener('click', handleClickOutside);
});

onUnmounted(() => {
  activeRequest?.abort()
  document.removeEventListener('click', handleClickOutside);
});
</script>
