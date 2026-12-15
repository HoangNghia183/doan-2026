<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import axios from 'axios'
import { AppButton } from '@/components/base'
import { Link2, ListTree, RefreshCw, Save } from 'lucide-vue-next'
import SyncLivePreview from '@/components/sync/SyncLivePreview.vue'
import apiClient from '@/services/api'
import { formatRecordDateTime } from '@/utils/format'

const emit = defineEmits<{ synced: [] }>()
const fields = [
  { key: 'external_id', label: 'Mã khách hàng' },
  { key: 'name', label: 'Họ tên' },
  { key: 'email', label: 'Email' },
  { key: 'phone', label: 'Số điện thoại' },
  { key: 'updated_at', label: 'Thời điểm cập nhật' },
] as const
type FieldKey = typeof fields[number]['key']
type Mapping = Record<FieldKey, string>
type Preview = { total: number; sample: Array<Record<FieldKey, string | null>> }
type Run = {
  at: string
  success: boolean
  total?: number
  created?: number
  updated?: number
  unchanged?: number
  error?: string
}
type Config = {
  api_url?: string
  customers_path?: string
  mappings?: Mapping
  has_token: boolean
  last_run?: Run | null
}

const apiUrl = ref('')
const customersPath = ref('customers')
const token = ref('')
const mappings = ref<Mapping>({ external_id: 'id', name: 'name', email: 'email', phone: 'phone', updated_at: 'updated_at' })
const savedUrl = ref('')
const hasToken = ref(false)
const lastRun = ref<Run | null>()
const preview = ref<Preview>()
const busy = ref(false)
const currentAction = ref<'test' | 'save' | 'run' | null>(null)
const metrics = [
  { key: 'total', label: 'Tổng bản ghi' },
  { key: 'created', label: 'Khách hàng mới' },
  { key: 'updated', label: 'Đã cập nhật' },
  { key: 'unchanged', label: 'Giữ nguyên' },
] as const
const feedback = ref('')
const lastAction = ref<'test' | 'save' | 'run' | null>(null)
const failure = ref('')
const savedSnapshot = ref('')
const signature = computed(() => JSON.stringify([apiUrl.value.trim(), customersPath.value, mappings.value]))
const canRun = computed(() => !!savedUrl.value && signature.value === savedSnapshot.value && !token.value)

function readConfig(config: Config) {
  apiUrl.value = config.api_url ?? ''
  if (config.customers_path != null) customersPath.value = config.customers_path
  if (config.mappings) mappings.value = config.mappings
  savedUrl.value = apiUrl.value
  savedSnapshot.value = signature.value
  hasToken.value = config.has_token
  lastRun.value = config.last_run
  token.value = ''
}

function errorMessage(error: unknown) {
  const detail = axios.isAxiosError(error) ? error.response?.data?.detail : null
  return typeof detail === 'string' ? detail : 'Không thực hiện được yêu cầu đồng bộ khách hàng.'
}

onMounted(async () => {
  busy.value = true
  try {
    const { data } = await apiClient.get<Config>('/customers/sync/config')
    readConfig(data)
  } catch (error) {
    failure.value = errorMessage(error)
  } finally {
    busy.value = false
  }
})

async function execute(action: 'test' | 'save' | 'run') {
  if (busy.value) return
  currentAction.value = action
  lastAction.value = action
  busy.value = true
  failure.value = ''
  feedback.value = ''
  const payload = { api_url: apiUrl.value.trim(), customers_path: customersPath.value,
    bearer_token: token.value.trim() || null, mappings: mappings.value }
  try {
    if (action === 'test') {
      preview.value = undefined
      const { data } = await apiClient.post<Preview>('/customers/sync/test', payload)
      preview.value = data
      feedback.value = 'Đã kết nối được nguồn khách hàng.'
    } else if (action === 'save') {
      const { data } = await apiClient.put<Config>('/customers/sync/config', payload)
      readConfig(data)
      feedback.value = 'Đã lưu cấu hình.'
    } else {
      const { data } = await apiClient.post<Run>('/customers/sync/run')
      lastRun.value = data
      feedback.value = 'Đã đồng bộ khách hàng.'
      emit('synced')
    }
  } catch (error) {
    failure.value = errorMessage(error)
    if (action === 'run') {
      try {
        const { data } = await apiClient.get<Config>('/customers/sync/config')
        lastRun.value = data.last_run
      } catch {
        // Keep the original sync error visible.
      }
    }
  } finally {
    currentAction.value = null
    busy.value = false
  }
}
</script>

<template>
  <div class="grid min-w-0 gap-4" :aria-busy="busy">
    <div class="flex flex-wrap items-center justify-between gap-3">
      <h2 class="text-xl font-semibold">Đồng bộ khách hàng</h2>
      <AppButton type="button" variant="primary" :loading="busy && currentAction === 'run'" :disabled="busy || !canRun" @click="execute('run')">
        <RefreshCw v-if="!(busy && currentAction === 'run')" class="size-4" aria-hidden="true" />
        Đồng bộ ngay
      </AppButton>
    </div>

    <section class="tenant-records-panel overflow-hidden" aria-labelledby="customer-sync-last-run">
      <div class="flex flex-wrap items-baseline justify-between gap-2 border-b border-border px-4 py-3">
        <h3 id="customer-sync-last-run" class="text-sm font-semibold">Lần đồng bộ gần nhất</h3>
        <time v-if="lastRun" :datetime="lastRun.at" class="text-xs text-muted-foreground tabular-nums">{{ formatRecordDateTime(lastRun.at) }}</time>
      </div>
      <dl v-if="lastRun?.success" class="grid grid-cols-2 sm:grid-cols-4">
        <div v-for="metric in metrics" :key="metric.key" class="border-b border-r border-border px-4 py-3 even:border-r-0 sm:border-b-0 sm:even:border-r sm:last:border-r-0 [&:nth-last-child(-n+2)]:border-b-0">
          <dt class="text-xs text-muted-foreground">{{ metric.label }}</dt>
          <dd class="mt-1 text-lg font-semibold tabular-nums">{{ lastRun[metric.key] ?? '—' }}</dd>
        </div>
      </dl>
      <p v-else class="px-4 py-3 text-sm" :class="lastRun ? 'text-destructive' : 'text-muted-foreground'">
        {{ lastRun ? lastRun.error || 'Đồng bộ thất bại' : 'Chưa có lần đồng bộ' }}
      </p>
    </section>

    <form class="grid min-w-0 gap-4" @submit.prevent="execute('save')">
      <div class="grid min-w-0 items-stretch gap-4 lg:grid-cols-5">
        <section class="tenant-records-panel grid min-w-0 content-start gap-4 p-4 sm:p-5 lg:col-span-3" aria-labelledby="customer-sync-api">
          <h3 id="customer-sync-api" class="flex items-center gap-2 text-base font-semibold">
            <Link2 class="size-4 text-muted-foreground" stroke-width="1.5" aria-hidden="true" />
            Cấu hình API
          </h3>
          <label class="tenant-records-field">
            Địa chỉ API
            <input v-model="apiUrl" type="url" required :disabled="busy" class="tenant-records-control" placeholder="https://shop.example.com/api/customers" />
          </label>
          <label class="tenant-records-field">
            Bearer token
            <input v-model="token" type="password" autocomplete="new-password" :disabled="busy" class="tenant-records-control"
              :required="!hasToken || apiUrl.trim() !== savedUrl"
              :placeholder="hasToken && apiUrl.trim() === savedUrl ? 'Đã lưu token' : 'Nhập token của cửa hàng'" />
          </label>
          <label class="tenant-records-field">
            Đường dẫn mảng khách hàng
            <input v-model="customersPath" :disabled="busy" class="tenant-records-control" placeholder="customers" />
            <span class="text-xs font-normal text-muted-foreground">Để trống nếu API trả về một mảng trực tiếp</span>
          </label>
          <div>
            <AppButton type="button" variant="secondary" :loading="busy && currentAction === 'test'" :disabled="busy || !apiUrl.trim()" @click="execute('test')">
              Kiểm tra kết nối
            </AppButton>
            <template v-if="lastAction === 'test'">
              <p v-if="failure" role="alert" class="mt-2 break-words text-sm text-destructive">{{ failure }}</p>
              <p v-else-if="feedback" role="status" class="mt-2 text-sm text-muted-foreground">{{ feedback }}</p>
            </template>
          </div>
        </section>

        <div class="min-h-48 min-w-0 lg:col-span-2">
          <SyncLivePreview
            :sample-product="preview ? { total: preview.total, customers: preview.sample } : null"
            :refresh-disabled="busy || !apiUrl.trim()"
            static-sample
            @refresh="execute('test')"
          />
        </div>
      </div>

      <section class="tenant-records-panel grid gap-4 p-4 sm:p-5" aria-labelledby="customer-sync-mapping">
        <h3 id="customer-sync-mapping" class="flex items-center gap-2 text-base font-semibold">
          <ListTree class="size-4 text-muted-foreground" stroke-width="1.5" aria-hidden="true" />
          Ánh xạ trường
        </h3>
        <div class="grid min-w-0 gap-3 sm:grid-cols-2 xl:grid-cols-3">
          <label v-for="field in fields" :key="field.key" class="tenant-records-field">
            {{ field.label }}
            <input v-model="mappings[field.key]" :disabled="busy" :required="field.key === 'external_id'" class="tenant-records-control" />
          </label>
        </div>
        <div class="flex flex-wrap items-center justify-between gap-3 border-t border-border pt-4">
          <template v-if="lastAction !== 'test'">
            <p v-if="failure" role="alert" class="break-words text-sm text-destructive">{{ failure }}</p>
            <p v-else-if="feedback" role="status" class="text-sm text-muted-foreground">{{ feedback }}</p>
          </template>
          <AppButton type="submit" variant="secondary" class="ml-auto" :disabled="busy" :loading="busy && currentAction === 'save'">
            <Save v-if="!(busy && currentAction === 'save')" class="size-4" aria-hidden="true" />
            Lưu cấu hình
          </AppButton>
        </div>
      </section>
    </form>
  </div>
</template>
