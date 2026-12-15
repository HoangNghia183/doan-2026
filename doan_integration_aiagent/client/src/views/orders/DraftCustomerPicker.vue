<script setup lang="ts">
import { ref, useId, watch } from 'vue'
import { Check, ChevronDown } from 'lucide-vue-next'
import { ComboboxAnchor, ComboboxContent, ComboboxInput, ComboboxItem, ComboboxRoot, ComboboxTrigger } from 'reka-ui'
import api from '@/services/api'
import { useAuth } from '@/composables/useAuth'

export interface DraftCustomer {
  id: string
  name: string | null
  email: string | null
  phone: string | null
}

const props = defineProps<{ modelValue: DraftCustomer | null }>()
const emit = defineEmits<{ 'update:modelValue': [customer: DraftCustomer | null] }>()
const fieldId = useId()
const open = ref(false)
const input = ref('')
const query = ref('')
const items = ref<DraftCustomer[]>([])
const more = ref(false)
const loading = ref(false)
const failed = ref(false)
const hasEligibleCustomers = ref(true)
const { isStaff } = useAuth()
const label = (row: DraftCustomer) => row.name || row.email || row.phone || 'Khách hàng'

watch(() => props.modelValue, (customer) => {
  if (customer) {
    input.value = label(customer)
    query.value = ''
  }
}, { immediate: true })

watch([open, query], ([isOpen, term], _, onCleanup) => {
  if (!isOpen) return
  const controller = new AbortController()
  items.value = []
  loading.value = true
  failed.value = false
  more.value = false
  const timer = window.setTimeout(async () => {
    try {
      const { data } = await api.get<{ customers: DraftCustomer[]; has_more: boolean; has_eligible_customers: boolean }>('/order-sync/drafts/customers', {
        params: { q: term }, signal: controller.signal,
      })
      if (controller.signal.aborted) return
      items.value = data.customers
      more.value = data.has_more
      hasEligibleCustomers.value = data.has_eligible_customers
    } catch {
      if (!controller.signal.aborted) failed.value = true
    } finally {
      if (!controller.signal.aborted) loading.value = false
    }
  }, term ? 250 : 0)
  onCleanup(() => {
    window.clearTimeout(timer)
    controller.abort()
  })
})

function type(event: Event) {
  query.value = (event.target as HTMLInputElement).value.trim()
  open.value = true
  if (props.modelValue) emit('update:modelValue', null)
}

function select(value: unknown) {
  const customer = items.value.find(row => row.id === value)
  if (!customer) return
  input.value = label(customer)
  query.value = ''
  emit('update:modelValue', customer)
}

function closeSuggestions(event: KeyboardEvent) {
  if (!open.value) return
  event.preventDefault()
  event.stopPropagation()
  open.value = false
}
</script>

<template>
  <ComboboxRoot v-model:open="open" :model-value="modelValue?.id" ignore-filter
    :reset-search-term-on-blur="false" :reset-search-term-on-select="false" open-on-click
    class="relative min-w-0" @update:model-value="select">
    <label :for="fieldId" class="mb-1 block text-sm font-medium">Khách hàng</label>
    <ComboboxAnchor class="task-field relative">
      <ComboboxInput :id="fieldId" v-model="input" placeholder="Tìm tên, email hoặc số điện thoại"
        maxlength="150" class="!pr-12" @input="type" @keydown.esc="closeSuggestions" />
      <ComboboxTrigger class="absolute inset-y-0 right-0 grid w-11 place-items-center rounded-r-lg text-muted-foreground hover:bg-muted"
        aria-label="Mở danh sách khách hàng">
        <ChevronDown aria-hidden="true" class="size-4" />
      </ComboboxTrigger>
    </ComboboxAnchor>
    <ComboboxContent class="absolute inset-x-0 top-full z-20 mt-1 max-h-56 overflow-y-auto rounded-lg border bg-card p-1 shadow-lg">
      <p v-if="loading || failed || !items.length" class="px-3 py-3 text-sm text-muted-foreground" role="status">
        <template v-if="loading">Đang tìm khách hàng…</template>
        <template v-else-if="failed">Chưa tải được danh sách. Đóng và mở lại để thử.</template>
        <template v-else-if="!hasEligibleCustomers && isStaff">
          Chưa có khách từ shop trong các hội thoại được phân công cho bạn. Nhờ quản trị viên phân công hội thoại của khách đã đăng nhập Mạch Mobile.
        </template>
        <template v-else-if="!hasEligibleCustomers">Chưa có khách hàng đã đồng bộ từ shop.</template>
        <template v-else>Không tìm thấy khách hàng phù hợp.</template>
      </p>
      <ComboboxItem v-for="row in items" :key="row.id" :value="row.id"
        class="flex min-h-11 cursor-pointer items-center justify-between gap-2 rounded-md px-3 py-2 text-sm outline-none data-[highlighted]:bg-accent">
        <span class="min-w-0">
          <span class="block break-words font-medium">{{ label(row) }}</span>
          <span v-if="row.email || row.phone" class="block break-words text-xs text-muted-foreground">{{ [row.email, row.phone].filter(Boolean).join(' · ') }}</span>
        </span>
        <Check v-if="row.id === modelValue?.id" aria-hidden="true" class="size-4 shrink-0 text-primary" />
      </ComboboxItem>
      <p v-if="more" class="px-3 py-2 text-xs text-muted-foreground">Gõ thêm để thu hẹp kết quả.</p>
    </ComboboxContent>
    <p v-if="!open && input && !modelValue" class="mt-1 text-xs text-muted-foreground">Chọn một hồ sơ từ danh sách kết quả.</p>
  </ComboboxRoot>
</template>
