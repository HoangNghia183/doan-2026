<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { AppButton, AppTable, AppTableBody, AppTableCell, AppTableHeadCell, AppTableHeader, AppTableRow } from '@/components/base'
import { Loader2, Search } from 'lucide-vue-next'
import { Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle } from '@/components/ui/dialog'
import apiClient from '@/services/api'
import { formatRecordDateTime } from '@/utils/format'
import { useAuth } from '@/composables/useAuth'
import { isAxiosError } from 'axios'
import '@/assets/tenant-tasks.css'

const props = defineProps<{ shopWritable: boolean }>()

interface Order {
  id: string
  external_order_id: string
  customer_id: string | null
  customer_name: string | null
  customer_email: string | null
  customer_phone?: string | null
  shipping_address?: string | null
  status: string | null
  payment_status: string | null
  cancellation_reason?: string | null
  total_amount: string | null
  subtotal: string | null
  discount_amount: string | null
  shipping_fee: string | null
  currency: string | null
  order_date: string | null
  created_at: string
  items: Array<{ product_id?: string; name?: string; title?: string; quantity?: number; price?: string | number }>
  extra_data?: {
    coupon_code?: string
    _raw?: { customer?: { phone?: string; address?: string }; shipping_address?: string; customer_phone?: string }
  }
}

const statuses: Record<string, string> = {
  pending: 'Chờ xác nhận', awaiting_payment: 'Chờ thanh toán', confirmed: 'Đã xác nhận',
  processing: 'Đang xử lý', shipping: 'Đang giao', shipped: 'Đã gửi đi',
  delivered: 'Đã giao', completed: 'Hoàn tất', cancelled: 'Đã hủy',
}
const payments: Record<string, string> = {
  unpaid: 'Chưa thanh toán', awaiting_payment: 'Chờ thanh toán', pending: 'Chờ thanh toán',
  paid: 'Đã thanh toán', refunded: 'Đã hoàn tiền', expired: 'Hết hạn thanh toán',
}
const label = (value: string | null, labels: Record<string, string>) =>
  value ? labels[value.toLowerCase()] ?? value : 'Chưa cập nhật'

function orderTone(status: string | null) {
  if (status === 'pending' || status === 'awaiting_payment') return 'warning'
  if (status === 'delivered' || status === 'completed') return 'success'
  if (status === 'cancelled') return 'neutral'
  return status ? 'active' : 'neutral'
}

function money(raw: Order['total_amount'] | number | undefined, currency: Order['currency']) {
  if (raw == null || raw === '') return '—'
  const value = Number(raw)
  if (!Number.isFinite(value)) return String(raw)
  const code = currency && /^[a-z]{3}$/i.test(currency) ? currency.toUpperCase() : 'VND'
  return new Intl.NumberFormat('vi-VN', { style: 'currency', currency: code }).format(value)
}

const pageSize = 25
const rows = ref<Order[]>([])
const page = ref(0)
const hasNext = ref(false)
const loading = ref(false)
const error = ref('')
const searchInput = ref('')
const search = ref('')
const status = ref('')
const selected = ref<Order | null>(null)
const { isTenantAdmin } = useAuth()
const statusBusy = ref(false)
const statusError = ref('')
const statusNotice = ref('')
const nextStatus = ref('')
let orderTrigger: HTMLElement | null = null
const cancelReason = ref('')
const allowedTransitions: Record<string, string[]> = {
  pending: ['confirmed', 'cancelled'], confirmed: ['shipping', 'cancelled'],
  shipping: ['delivered'],
}
function orderTransitions(order: Order) {
  if (!isTenantAdmin.value || !props.shopWritable) return []
  const options = allowedTransitions[order.status || ''] || []
  return order.payment_status === 'awaiting_payment' ? options.filter(item => item === 'cancelled') : options
}

const availableTransitions = computed(() => selected.value ? orderTransitions(selected.value) : [])
const statusPanel = ref<HTMLSelectElement>()
const showActionsFirst = ref(false)

function openOrder(order: Order, manage = false) {
  orderTrigger = document.activeElement instanceof HTMLElement ? document.activeElement : null
  showActionsFirst.value = manage
  selected.value = order
}

function focusOrderActions(event: Event) {
  if (!showActionsFirst.value || !statusPanel.value) return
  event.preventDefault()
  statusPanel.value.focus({ preventScroll: true })
}
function restoreOrderFocus(event: Event) {
  if (!orderTrigger?.isConnected) return
  event.preventDefault()
  orderTrigger.focus({ preventScroll: true })
}

watch(() => selected.value?.id, () => {
  nextStatus.value = ''
  statusNotice.value = ''
  statusError.value = ''
  cancelReason.value = ''
})

async function updateStatus() {
  const order = selected.value
  const next = nextStatus.value
  if (!order || statusBusy.value || !availableTransitions.value.includes(next)) return
  if (next === 'cancelled' && !cancelReason.value.trim()) return
  statusBusy.value = true
  statusError.value = ''
  statusNotice.value = ''
  try {
    const { data } = await apiClient.patch<Order>(
      '/order-sync/orders/' + encodeURIComponent(order.external_order_id) + '/status',
      { new_status: next, reason: next === 'cancelled' ? cancelReason.value.trim() : undefined },
    )
    if (selected.value?.id === order.id) {
      selected.value = data
      statusNotice.value = 'Đã cập nhật trạng thái'
      nextStatus.value = ''
      cancelReason.value = ''
    }
    await load()
  } catch (error) {
    if (selected.value?.id !== order.id) return
    const detail = isAxiosError(error) ? error.response?.data?.detail : null
    statusError.value = typeof detail === 'string' ? detail : 'Chưa xác nhận được thao tác.'
  } finally { statusBusy.value = false }
}
const items = computed(() => (selected.value?.items ?? []).filter(item => item && typeof item === 'object'))
const recipientPhone = computed(() => selected.value?.customer_phone || selected.value?.extra_data?._raw?.customer?.phone || selected.value?.extra_data?._raw?.customer_phone)
const recipientAddress = computed(() => selected.value?.shipping_address || selected.value?.extra_data?._raw?.customer?.address || selected.value?.extra_data?._raw?.shipping_address)
const detailsOpen = computed({
  get: () => Boolean(selected.value),
  set: (open) => { if (!open) selected.value = null },
})
let controller: AbortController | undefined

async function load(nextPage = page.value) {
  controller?.abort()
  const request = new AbortController()
  controller = request
  loading.value = true
  error.value = ''
  try {
    const { data } = await apiClient.get<Order[]>('/order-sync/orders', {
      params: { limit: pageSize + 1, offset: nextPage * pageSize, search: search.value || undefined, status: status.value || undefined },
      signal: request.signal,
    })
    if (request.signal.aborted) return
    rows.value = data.slice(0, pageSize)
    page.value = nextPage
    hasNext.value = data.length > pageSize
  } catch {
    if (!request.signal.aborted) error.value = 'Không tải được danh sách đơn hàng. Vui lòng thử lại.'
  } finally {
    if (controller === request && !request.signal.aborted) loading.value = false
  }
}

function applyFilters() {
  search.value = searchInput.value.trim()
  void load(0)
}

function clearFilters() {
  searchInput.value = ''
  status.value = ''
  applyFilters()
}

onMounted(() => load())
onBeforeUnmount(() => controller?.abort())
</script>

<template>
  <section class="tenant-records-panel overflow-hidden" aria-labelledby="published-orders-title" :aria-busy="loading">
    <h2 id="published-orders-title" class="px-4 pt-4 text-base font-semibold">Đơn đã phát hành</h2>
    <form class="tenant-records-tools" @submit.prevent="applyFilters">
      <label class="tenant-records-field flex-[1_1_18rem] sm:max-w-sm">
        Tìm đơn hàng
        <span class="relative">
          <Search class="pointer-events-none absolute left-3 top-3.5 size-4 text-muted-foreground" aria-hidden="true" />
          <input v-model="searchInput" type="search" maxlength="150" placeholder="Mã đơn, tên khách hoặc email" class="tenant-records-control tenant-records-search" />
        </span>
      </label>
      <label class="tenant-records-field min-w-36">
        Trạng thái
        <select v-model="status" class="tenant-records-control" @change="applyFilters">
          <option value="">Tất cả</option>
          <option v-for="(name, key) in statuses" :key="key" :value="key">{{ name }}</option>
        </select>
      </label>
      <AppButton type="submit" variant="secondary" class="min-h-11" :loading="loading">Tìm</AppButton>
      <AppButton v-if="search || status" variant="ghost" class="min-h-11" @click="clearFilters">Xóa bộ lọc</AppButton>
    </form>

    <p v-if="loading" role="status" class="flex justify-center gap-2 px-4 py-10 text-sm text-muted-foreground"><Loader2 class="size-4 animate-spin" aria-hidden="true" />Đang tải đơn hàng…</p>
    <div v-else-if="error" role="alert" class="space-y-2 p-4">
      <p class="text-sm text-destructive">{{ error }}</p>
      <AppButton variant="secondary" @click="applyFilters">Thử lại</AppButton>
    </div>
    <div v-else-if="!rows.length" class="px-4 py-10 text-center">
      <h3 class="text-base font-semibold">{{ search || status ? 'Không tìm thấy đơn hàng' : 'Chưa có đơn đã phát hành' }}</h3>
      <p class="mt-1 text-sm text-muted-foreground">{{ search || status ? 'Thử từ khóa hoặc trạng thái khác.' : 'Đơn hàng từ shop sẽ xuất hiện sau khi đồng bộ.' }}</p>
    </div>
    <template v-else>
      <ul class="divide-y lg:hidden">
        <li v-for="order in rows" :key="order.id" class="space-y-2 px-4 py-3">
          <div class="flex items-start justify-between gap-2">
            <button type="button" class="min-w-0 break-all font-medium text-primary hover:underline" @click="openOrder(order)">
              {{ order.external_order_id }}
            </button>
            <span class="tenant-records-state shrink-0" :data-tone="orderTone(order.status)">{{ label(order.status, statuses) }}</span>
          </div>
          <div class="break-words text-sm">{{ order.customer_name || order.customer_email || '—' }}</div>
          <div class="flex flex-wrap items-baseline justify-between gap-2 text-sm tabular-nums">
            <time :datetime="order.order_date || order.created_at" class="tenant-records-metadata">{{ formatRecordDateTime(order.order_date || order.created_at) }}</time>
            <strong>{{ money(order.total_amount, order.currency) }}</strong>
          </div>
          <p class="text-xs text-muted-foreground">{{ label(order.payment_status, payments) }}</p>
          <div class="flex flex-wrap justify-end gap-2 border-t pt-2">
            <AppButton variant="ghost" size="sm" class="min-h-11" :aria-label="'Xem đơn ' + order.external_order_id" @click="openOrder(order)">Chi tiết</AppButton>
            <AppButton v-if="orderTransitions(order).length" variant="secondary" size="sm" class="min-h-11"
              :aria-label="'Cập nhật đơn ' + order.external_order_id" @click="openOrder(order, true)">Cập nhật</AppButton>
          </div>
        </li>
      </ul>
      <div class="hidden overflow-x-auto lg:block" role="region" aria-label="Bảng đơn đã phát hành" tabindex="0">
        <AppTable class="tenant-records-table min-w-[47rem]">
          <AppTableHeader>
            <AppTableRow>
              <AppTableHeadCell scope="col">Mã đơn</AppTableHeadCell>
              <AppTableHeadCell scope="col">Khách hàng</AppTableHeadCell>
              <AppTableHeadCell scope="col">Ngày đặt</AppTableHeadCell>
              <AppTableHeadCell scope="col">Trạng thái</AppTableHeadCell>
              <AppTableHeadCell scope="col">Thanh toán</AppTableHeadCell>
              <AppTableHeadCell scope="col" class="text-right">Tổng tiền</AppTableHeadCell>
              <AppTableHeadCell scope="col" class="text-right">Thao tác</AppTableHeadCell>
            </AppTableRow>
          </AppTableHeader>
          <AppTableBody>
            <AppTableRow v-for="order in rows" :key="order.id">
              <AppTableCell>
                <button type="button" class="font-medium text-primary underline-offset-4 hover:underline" @click="openOrder(order)">
                  {{ order.external_order_id }}
                </button>
              </AppTableCell>
              <AppTableCell class="break-words">{{ order.customer_name || order.customer_email || '—' }}</AppTableCell>
              <AppTableCell class="tenant-records-metadata whitespace-nowrap text-xs">
                <time :datetime="order.order_date || order.created_at">{{ formatRecordDateTime(order.order_date || order.created_at) }}</time>
              </AppTableCell>
              <AppTableCell class="whitespace-nowrap"><span class="tenant-records-state" :data-tone="orderTone(order.status)">{{ label(order.status, statuses) }}</span></AppTableCell>
              <AppTableCell class="text-sm text-muted-foreground">{{ label(order.payment_status, payments) }}</AppTableCell>
              <AppTableCell class="whitespace-nowrap text-right font-semibold tabular-nums">{{ money(order.total_amount, order.currency) }}</AppTableCell>
              <AppTableCell>
                <div class="flex justify-end gap-1">
                  <AppButton variant="ghost" size="sm" :aria-label="'Xem đơn ' + order.external_order_id" @click="openOrder(order)">Chi tiết</AppButton>
                  <AppButton v-if="orderTransitions(order).length" variant="secondary" size="sm"
                    :aria-label="'Cập nhật đơn ' + order.external_order_id" @click="openOrder(order, true)">Cập nhật</AppButton>
                </div>
              </AppTableCell>
            </AppTableRow>
          </AppTableBody>
        </AppTable>
      </div>
    </template>
    <nav v-if="!loading && !error && (page || hasNext)" class="flex items-center justify-end gap-2 border-t px-4 py-3" aria-label="Phân trang đơn hàng">
      <AppButton variant="secondary" :disabled="page === 0" @click="load(page - 1)">Trước</AppButton>
      <span class="text-sm text-muted-foreground">Trang {{ page + 1 }}</span>
      <AppButton variant="secondary" :disabled="!hasNext" @click="load(page + 1)">Tiếp</AppButton>
    </nav>
  </section>

  <Dialog v-model:open="detailsOpen">
    <DialogContent v-if="selected"
      class="flex max-h-[calc(100dvh-2rem)] flex-col gap-0 overflow-hidden rounded-xl p-0 sm:max-w-2xl"
      @open-auto-focus="focusOrderActions" @close-auto-focus="restoreOrderFocus">
      <DialogHeader class="shrink-0 border-b border-border bg-card px-4 py-4 pr-12 text-left sm:px-6 sm:pr-14">
        <DialogTitle class="break-words text-xl">Đơn {{ selected.external_order_id }}</DialogTitle>
        <DialogDescription class="flex flex-wrap items-center gap-x-3 gap-y-1">
          <time :datetime="selected.order_date || selected.created_at" class="tabular-nums">{{ formatRecordDateTime(selected.order_date || selected.created_at) }}</time>
          <span class="tenant-records-state" :data-tone="orderTone(selected.status)">{{ label(selected.status, statuses) }}</span>
        </DialogDescription>
      </DialogHeader>

      <div class="grid min-h-0 gap-4 overflow-y-auto overscroll-contain px-4 py-4 sm:px-6">
        <div class="grid min-w-0 gap-3 sm:grid-cols-2">
          <section class="tenant-records-panel min-w-0 p-3" aria-labelledby="order-recipient-heading">
            <h2 id="order-recipient-heading" class="text-sm font-semibold">Người nhận</h2>
            <p class="mt-2 break-words text-sm">{{ selected.customer_name || selected.customer_email || 'Chưa có thông tin' }}</p>
            <p v-if="recipientPhone" class="mt-1 break-words text-sm tabular-nums text-muted-foreground">{{ recipientPhone }}</p>
            <p v-if="selected.customer_name && selected.customer_email" class="mt-1 break-all text-sm text-muted-foreground">{{ selected.customer_email }}</p>
            <p v-if="recipientAddress" class="mt-1 break-words text-sm text-muted-foreground">{{ recipientAddress }}</p>
          </section>

          <section class="tenant-records-panel min-w-0 p-3" aria-labelledby="order-payment-heading">
            <h2 id="order-payment-heading" class="text-sm font-semibold">Thanh toán</h2>
            <p class="mt-2 text-sm text-muted-foreground">{{ label(selected.payment_status, payments) }}</p>
            <p v-if="selected.cancellation_reason" class="mt-2 whitespace-pre-wrap break-words border-t border-border pt-2 text-sm">
              <span class="block text-xs text-muted-foreground">Lý do hủy</span>
              {{ selected.cancellation_reason }}
            </p>
          </section>
        </div>

        <section v-if="items.length" class="tenant-records-panel overflow-hidden" aria-labelledby="order-items-heading">
          <div class="flex flex-wrap justify-between gap-2 border-b border-border bg-muted/40 px-3 py-2">
            <h2 id="order-items-heading" class="text-sm font-semibold">Sản phẩm</h2>
            <span class="text-xs text-muted-foreground">Đơn giá</span>
          </div>
          <ul class="divide-y divide-border">
            <li v-for="(item, index) in items" :key="index" class="flex flex-wrap justify-between gap-x-3 gap-y-1 px-3 py-3 text-sm">
              <div class="min-w-0 flex-1 basis-28">
                <p class="break-words font-medium">{{ item.name || item.title || item.product_id || 'Sản phẩm' }}</p>
                <p class="mt-1 break-words text-xs text-muted-foreground">Số lượng {{ item.quantity ?? '—' }}</p>
              </div>
              <span class="shrink-0 text-right tabular-nums">{{ money(item.price, selected.currency) }}</span>
            </li>
          </ul>
        </section>

        <dl class="tenant-records-panel grid grid-cols-[minmax(0,1fr)_minmax(0,auto)] gap-x-3 gap-y-2 p-3 text-sm tabular-nums [&_dd]:break-words [&_dd]:text-right">
          <template v-if="selected.subtotal != null">
            <dt class="text-muted-foreground">Tiền hàng</dt><dd>{{ money(selected.subtotal, selected.currency) }}</dd>
          </template>
          <template v-if="selected.discount_amount != null">
            <dt class="break-words text-muted-foreground">Giảm giá <span v-if="selected.extra_data?.coupon_code">({{ selected.extra_data.coupon_code }})</span></dt>
            <dd>{{ money(selected.discount_amount, selected.currency) }}</dd>
          </template>
          <template v-if="selected.shipping_fee != null">
            <dt class="text-muted-foreground">Phí vận chuyển</dt><dd>{{ money(selected.shipping_fee, selected.currency) }}</dd>
          </template>
          <dt class="border-t border-border pt-2 font-semibold">Tổng thanh toán</dt>
          <dd class="border-t border-border pt-2 text-base font-semibold">{{ money(selected.total_amount, selected.currency) }}</dd>
        </dl>
      </div>

      <footer class="max-h-[44dvh] shrink-0 overflow-auto border-t border-border bg-card px-4 py-3 sm:px-6">
        <form v-if="availableTransitions.length" class="grid min-w-0 gap-2" @submit.prevent="updateStatus">
          <div class="flex flex-wrap items-end gap-2">
            <label class="tenant-records-field min-w-36 flex-1">
              Trạng thái mới
              <select ref="statusPanel" v-model="nextStatus" :disabled="statusBusy" class="tenant-records-control" @change="statusError = ''">
                <option value="" disabled>Chọn trạng thái</option>
                <option v-for="next in availableTransitions" :key="next" :value="next">{{ next === 'cancelled' ? 'Hủy đơn' : label(next, statuses) }}</option>
              </select>
            </label>
            <AppButton type="submit" class="task-touch" :variant="nextStatus === 'cancelled' ? 'destructive' : 'primary'"
              :loading="statusBusy" :disabled="!nextStatus || (nextStatus === 'cancelled' && !cancelReason.trim())">
              {{ nextStatus === 'cancelled' ? 'Hủy đơn' : 'Cập nhật' }}
            </AppButton>
          </div>
          <label v-if="nextStatus === 'cancelled'" class="tenant-records-field">
            Lý do hủy
            <textarea v-model="cancelReason" rows="2" required maxlength="500" :disabled="statusBusy" class="tenant-records-control resize-y" />
            <span class="text-xs font-normal text-muted-foreground">Khách hàng sẽ nhìn thấy lý do này</span>
          </label>
        </form>
        <p v-if="statusError" role="alert" class="mt-2 break-words text-sm text-destructive">{{ statusError }}</p>
        <p v-else-if="statusNotice" role="status" class="mt-2 text-sm text-muted-foreground">{{ statusNotice }}</p>
        <div v-if="!availableTransitions.length" class="flex justify-end">
          <AppButton variant="secondary" @click="detailsOpen = false">Đóng</AppButton>
        </div>
      </footer>
    </DialogContent>
  </Dialog>
</template>
