<script setup lang="ts">
import {
  AlertCircle,
  CheckCircle2,
  Link2,
  Loader2,
  Shield,
  TestTube,
} from 'lucide-vue-next';

import {
  AppButton,
  AppCard,
  AppIconWrapper,
  AppInput,
  AppSelect,
} from '@/components/base';

const apiUrl = defineModel<string>('apiUrl', { required: true });
const authType = defineModel<string>('authType', { required: true });
const authHeader = defineModel<string>('authHeader', { required: true });
const authValue = defineModel<string>('authValue', { required: true });
const productsPath = defineModel<string>('productsPath', { required: true });
const detailEnabled = defineModel<boolean>('detailEnabled', { default: false });
const detailApiUrl = defineModel<string>('detailApiUrl', { default: '' });
const detailPath = defineModel<string>('detailPath', { default: '' });
const detailIdPath = defineModel<string>('detailIdPath', { default: '' });
const detailTimeoutSec = defineModel<number>('detailTimeoutSec', { default: 30 });
const detailRateLimitRps = defineModel<number>('detailRateLimitRps', { default: 2 });
const detailConcurrency = defineModel<number>('detailConcurrency', { default: 3 });
const detailRetryMax = defineModel<number>('detailRetryMax', { default: 3 });

withDefaults(defineProps<{
  isTesting: boolean
  testError: string | null
  testSuccess: boolean
  totalProducts: number
  pathLabel?: string
  itemLabel?: string
  dataPathExample?: string
  showDetail?: boolean
}>(), { itemLabel: 'sản phẩm', dataPathExample: 'products', showDetail: true });

const emit = defineEmits<{
  testConnection: []
}>();
</script>

<template>
  <AppCard>
    <div class="flex items-center gap-3 mb-5">
      <AppIconWrapper color="blue" size="md" rounded="lg">
        <Link2 class="w-4 h-4" />
      </AppIconWrapper>
      <div>
        <h3 class="text-base font-semibold text-foreground font-manrope">Cấu hình API</h3>
        <p class="text-xs text-muted-foreground">Cấu hình địa chỉ API và xác thực để lấy dữ liệu {{ itemLabel }}</p>
      </div>
    </div>

    <div class="space-y-4">
      <!-- Endpoint URL -->
      <div class="space-y-1.5">
        <label class="text-xs font-semibold text-muted-foreground uppercase tracking-wider font-manrope">
          Địa chỉ API
        </label>
        <AppInput
          :model-value="apiUrl"
          @update:model-value="apiUrl = $event"
          placeholder="https://your-shop.com/api/products"
        />
      </div>

      <!-- Auth row -->
      <div class="grid grid-cols-1 md:grid-cols-3 gap-3">
        <div class="space-y-1.5">
          <label class="text-xs font-semibold text-muted-foreground uppercase tracking-wider font-manrope">
            Loại xác thực
          </label>
          <AppSelect
            :model-value="authType"
            @update:model-value="authType = $event"
          >
            <option value="none">Không cần</option>
            <option value="api_key">API Key</option>
            <option value="bearer">Bearer Token</option>
          </AppSelect>
        </div>

        <div v-if="authType !== 'none'" class="space-y-1.5">
          <label class="text-xs font-semibold text-muted-foreground uppercase tracking-wider font-manrope">
            Tên Header
          </label>
          <AppInput
            :model-value="authHeader"
            @update:model-value="authHeader = $event"
            placeholder="Authorization"
          />
        </div>

        <div v-if="authType !== 'none'" class="space-y-1.5">
          <label class="text-xs font-semibold text-muted-foreground uppercase tracking-wider font-manrope">
            {{ authType === 'bearer' ? 'Token' : 'API Key' }}
          </label>
          <AppInput
            :model-value="authValue"
            @update:model-value="authValue = $event"
            type="password"
            :placeholder="authType === 'bearer' ? 'your-token' : 'your-api-key'"
          />
        </div>
      </div>

      <!-- Data Path Mapping -->
      <div class="space-y-1.5">
        <label class="text-xs font-semibold text-muted-foreground uppercase tracking-wider font-manrope">
          {{ pathLabel ?? 'Đường dẫn dữ liệu' }}
        </label>
        <AppInput
          :model-value="productsPath"
          @update:model-value="productsPath = $event"
          :placeholder="`data.${dataPathExample} hoặc items`"
        />
        <p class="text-[11px] text-muted-foreground mt-1">
          Ví dụ: <code class="bg-muted px-1 py-0.5 rounded text-[10px]">data.{{ dataPathExample }}</code> nếu API trả về <code class="bg-muted px-1 py-0.5 rounded text-[10px]">{ data: { {{ dataPathExample }}: [...] } }</code>
        </p>
      </div>

      <!-- Detail API (optional) -->
      <div v-if="showDetail" class="rounded-xl border border-slate-200/80 bg-slate-50/50 p-4 space-y-3">
        <div class="flex items-center gap-2">
          <label class="flex items-center gap-2 text-xs font-semibold text-secondary-foreground cursor-pointer font-manrope">
            <input
              v-model="detailEnabled"
              type="checkbox"
              class="rounded border-slate-300 text-blue-600 focus:ring-blue-500"
            />
            Enrich từ API chi tiết (theo ID)
          </label>
        </div>
        <p class="text-[11px] text-muted-foreground">
          Nếu bật, hệ thống gọi thêm endpoint chi tiết (có placeholder <code class="bg-card px-1 rounded">{id}</code>) cho mỗi sản phẩm, merge với bản ghi list.
          Giới hạn tốc độ giúp tránh bị API đối tác chặn.
        </p>
        <template v-if="detailEnabled">
          <div class="space-y-1.5">
            <label class="text-xs font-semibold text-muted-foreground uppercase tracking-wider font-manrope">URL chi tiết</label>
            <AppInput
              :model-value="detailApiUrl"
              @update:model-value="detailApiUrl = $event"
              placeholder="https://api.shop/products/{id}"
            />
          </div>
          <div class="grid grid-cols-1 md:grid-cols-2 gap-3">
            <div class="space-y-1.5">
              <label class="text-xs font-semibold text-muted-foreground uppercase tracking-wider font-manrope">Detail JSON path</label>
              <AppInput
                :model-value="detailPath"
                @update:model-value="detailPath = $event"
                placeholder="data (để trống nếu response là object sản phẩm)"
              />
            </div>
            <div class="space-y-1.5">
              <label class="text-xs font-semibold text-muted-foreground uppercase tracking-wider font-manrope">ID trên bản ghi list</label>
              <AppInput
                :model-value="detailIdPath"
                @update:model-value="detailIdPath = $event"
                placeholder="id (mặc định theo product id path)"
              />
            </div>
          </div>
          <div class="grid grid-cols-2 md:grid-cols-4 gap-3">
            <div class="space-y-1.5">
              <label class="text-[10px] font-semibold text-muted-foreground uppercase tracking-wider font-manrope">Timeout (s)</label>
              <AppInput
                :model-value="String(detailTimeoutSec)"
                @update:model-value="detailTimeoutSec = Number($event) || 30"
                type="number"
                min="5"
              />
            </div>
            <div class="space-y-1.5">
              <label class="text-[10px] font-semibold text-muted-foreground uppercase tracking-wider font-manrope">RPS limit</label>
              <AppInput
                :model-value="String(detailRateLimitRps)"
                @update:model-value="detailRateLimitRps = Number($event) || 2"
                type="number"
                min="0"
                step="0.5"
              />
            </div>
            <div class="space-y-1.5">
              <label class="text-[10px] font-semibold text-muted-foreground uppercase tracking-wider font-manrope">Concurrent</label>
              <AppInput
                :model-value="String(detailConcurrency)"
                @update:model-value="detailConcurrency = Math.max(1, Number($event) || 3)"
                type="number"
                min="1"
              />
            </div>
            <div class="space-y-1.5">
              <label class="text-[10px] font-semibold text-muted-foreground uppercase tracking-wider font-manrope">Retry max</label>
              <AppInput
                :model-value="String(detailRetryMax)"
                @update:model-value="detailRetryMax = Math.max(0, Number($event) || 3)"
                type="number"
                min="0"
              />
            </div>
          </div>
        </template>
      </div>

      <!-- Test connection button + result -->
      <div class="flex items-center gap-3 pt-1">
        <AppButton
          variant="secondary"
          size="sm"
          :loading="isTesting"
          :disabled="!apiUrl"
          @click="emit('testConnection')"
        >
          <TestTube v-if="!isTesting" class="w-3.5 h-3.5" />
          Test kết nối
        </AppButton>

        <!-- Success message -->
        <div v-if="testSuccess" class="flex items-center gap-1.5 text-sm text-emerald-600">
          <CheckCircle2 class="w-4 h-4" />
          <span>Kết nối thành công! Tìm thấy <strong>{{ totalProducts }}</strong> {{ itemLabel }}.</span>
        </div>

        <!-- Error message -->
        <div v-if="testError" class="flex items-center gap-1.5 text-sm text-red-600">
          <AlertCircle class="w-4 h-4" />
          <span>{{ testError }}</span>
        </div>
      </div>
    </div>
  </AppCard>
</template>
