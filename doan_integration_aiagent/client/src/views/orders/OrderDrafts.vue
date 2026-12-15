<script setup lang="ts">
import { computed, nextTick, onMounted, ref } from 'vue'
import { useRoute } from 'vue-router'
import { isAxiosError } from 'axios'
import api from '@/services/api'
import { useAuth } from '@/composables/useAuth'
import { AppButton } from '@/components/base'
import { ClipboardCheck, Plus, RefreshCw } from 'lucide-vue-next'
import '@/assets/tenant-tasks.css'
import DraftCustomerPicker, { type DraftCustomer } from './DraftCustomerPicker.vue'

const emit = defineEmits<{ approved: []; availability: [enabled: boolean] }>()
const { isTenantAdmin } = useAuth()
const route = useRoute()
const conversation = computed(() => typeof route.query.conversation === 'string' ? route.query.conversation : undefined)
const endpoint = '/order-sync/drafts'
type Division = { code: string | number; name: string }
type Province = Division & { wards: Division[] }
const empty = () => ({
  items: [{ id: '', quantity: 1 }], phone: '', province_code: '', ward_code: '',
  address_detail: '', coupon_code: '', confirm_address: false,
})
type Checkout = ReturnType<typeof empty>
type Draft = {
  id: string; actor: string; customer_id: number; status: string; version: number; reason: string | null;
  order_id: string | null; payload: Checkout & { expected_quote?: Record<string, number>; conversation_id?: string };
}
const state = ref({ enabled: false, can_approve: false, self_approval: false, actor: '', drafts: [] as Draft[], reason: '' })
const statusLabel: Record<string, string> = { draft: 'Nháp', submitted: 'Chờ duyệt', returned: 'Đã trả lại', approved: 'Đã duyệt' }
const dialog = ref<HTMLDialogElement>()
const draftOpen = ref(false)
const permissionsDialog = ref<HTMLDialogElement>()
const divisions = ref<Province[]>([])
const customer = ref<DraftCustomer | null>(null)
const form = ref(empty())
const editing = ref<Draft | null>(null)
const busy = ref(false)
const notice = ref('')
const reason = ref('')
const returning = ref<Draft | null>(null)
const staff = ref<{ id: string; email: string }[]>([])
const approvers = ref<string[]>([])
const selfApproval = ref(false)
let creation: { body: string; id: string } | undefined
const wards = computed(() => divisions.value.find(item => String(item.code) === form.value.province_code)?.wards || [])
const money = new Intl.NumberFormat('vi-VN', { currency: 'VND', style: 'currency' })
const draftFilter = ref('')
const shownDrafts = computed(() => state.value.drafts.filter(row => !draftFilter.value || row.status === draftFilter.value))
const filters = [
  { value: '', label: 'Tất cả' }, { value: 'submitted', label: 'Chờ duyệt' },
  { value: 'returned', label: 'Đã trả lại' },
]

function readableError(error: unknown) {
  const detail = isAxiosError(error) ? error.response?.data?.detail : null
  return typeof detail === 'string' ? detail : 'Chưa hoàn tất thao tác. Vui lòng thử lại.'
}

async function reload() {
  try {
    state.value = (await api.get(endpoint)).data
    emit('availability', state.value.enabled)
  } catch (error) {
    state.value.enabled = false
    emit('availability', false)
    throw error
  }
}

async function openDraft(draft: Draft | null = null) {
  if (!state.value.enabled) return
  try {
    const fromAssistant = !draft && !conversation.value && isTenantAdmin.value && route.query.newDraft === '1'
    const customerId = fromAssistant && typeof route.query.customer === 'string' ? route.query.customer : undefined
    const { data } = await api.get(endpoint + '/options', { params: { customer_id: customerId, include_customers: false } })
    divisions.value = data.divisions
    form.value = draft ? JSON.parse(JSON.stringify(draft.payload)) : empty()
    editing.value = draft
    customer.value = null
    if (fromAssistant) {
      selectCustomer(data.customers[0] ?? null)
      const values = Array.isArray(route.query.item) ? route.query.item : [route.query.item]
      const items = values.flatMap(value => {
        const match = typeof value === 'string' ? /^([A-Z0-9-]{3,40}):([1-9]|1[0-9]|20)$/.exec(value) : null
        return match ? [{ id: match[1]!, quantity: Number(match[2]) }] : []
      })
      if (items.length) form.value.items = items
    }
    notice.value = ''
    draftOpen.value = true
    await nextTick()
    dialog.value?.showModal()
  } catch (error) { notice.value = readableError(error) }
}

function selectCustomer(selected: DraftCustomer | null) {
  customer.value = selected
  form.value.phone = selected?.phone || ''
}

async function apply(action: string, draft?: Draft) {
  if (action === 'create' && !conversation.value && !customer.value) {
    notice.value = 'Hãy chọn một khách hàng từ danh sách kết quả.'
    return
  }
  const before = notice.value
  busy.value = true
  notice.value = ''
  try {
    const checkout = ['create', 'edit'].includes(action) ? form.value : undefined
    if (action === 'create') {
      const body = JSON.stringify([conversation.value, customer.value?.id, checkout])
      if (!creation || creation.body !== body) creation = { body, id: crypto.randomUUID() }
    }
    const { data } = await api.post(endpoint, {
      action, draft_id: draft?.id, version: draft?.version, checkout,
      request_id: action === 'create' ? creation?.id : undefined,
      conversation_id: conversation.value, customer_id: customer.value?.id,
      reason: action === 'return' ? reason.value : undefined,
    })
    creation = undefined
    dialog.value?.close()
    returning.value = null
    reason.value = ''
    notice.value = data.sync_required ? 'Shop đã duyệt. Danh sách cần đồng bộ lại.' : 'Shop đã xác nhận thao tác.'
    if (data.quote_sent) notice.value = 'Đã gửi báo giá hiện tại vào hội thoại của khách.'
    if (action === 'approve') emit('approved')
    await reload()
  } catch (error) {
    notice.value = readableError(error) || before
  } finally { busy.value = false }
}

async function approvalSettings(save = false) {
  try {
    if (save) {
      await api.put(endpoint + '/approval', { approvers: approvers.value, self_approval: selfApproval.value })
      permissionsDialog.value?.close()
      await reload()
    } else {
      const { data } = await api.get(endpoint + '/approval')
      staff.value = data.staff
      approvers.value = data.approvers || []
      selfApproval.value = data.self_approval === true
      permissionsDialog.value?.showModal()
    }
  } catch (error) { notice.value = readableError(error) }
}

onMounted(async () => {
  try {
    await reload()
    if (state.value.enabled && (conversation.value || (isTenantAdmin.value && route.query.newDraft === '1'))) await openDraft()
  } catch (error) { notice.value = readableError(error) }
})
</script>

<template>
  <section v-if="state.enabled || state.reason || notice" class="tenant-records-panel p-4" aria-labelledby="draft-queue-title">
    <header class="flex flex-wrap items-center justify-between gap-3">
      <h2 id="draft-queue-title" class="text-base font-semibold">Đơn nháp và chờ duyệt</h2>
      <div class="flex flex-wrap items-center gap-2">
        <AppButton size="sm" class="task-touch" :disabled="!state.enabled" @click="openDraft()"><Plus class="size-4" aria-hidden="true" />Tạo đơn nháp</AppButton>
        <AppButton v-if="state.enabled && isTenantAdmin" variant="secondary" size="sm" class="task-touch" @click="approvalSettings()"><ClipboardCheck class="size-4" />Quyền duyệt</AppButton>
        <AppButton v-if="state.enabled" variant="icon" class="task-touch" aria-label="Tải lại đơn nháp" title="Tải lại đơn nháp" @click="reload().catch(error => notice = readableError(error))"><RefreshCw class="size-4" /></AppButton>
      </div>
    </header>
    <p v-if="state.reason && !state.enabled" class="mt-2 text-sm text-muted-foreground">{{ state.reason }}</p>
    <p v-if="state.enabled && !conversation && !isTenantAdmin" class="mt-2 text-sm text-muted-foreground">Bạn có thể lập đơn cho khách trong các hội thoại được phân công.</p>
    <p v-if="notice" class="task-status mt-3 text-sm" role="status">{{ notice }}</p>
    <AppButton v-if="!state.enabled" variant="secondary" size="sm" class="mt-3" @click="reload().then(() => { notice = '' }).catch(error => notice = readableError(error))">Kiểm tra lại</AppButton>
    <div v-if="state.drafts.length" class="mt-2 flex flex-wrap gap-3 border-b" role="group" aria-label="Lọc đơn nhân viên lập">
      <button v-for="filter in filters" :key="filter.value" type="button" :aria-pressed="draftFilter === filter.value"
        class="min-h-11 border-b-2 px-1 text-sm font-medium"
        :class="draftFilter === filter.value ? 'border-primary text-primary' : 'border-transparent text-muted-foreground hover:text-foreground'"
        @click="draftFilter = filter.value">{{ filter.label }}</button>
    </div>
    <p v-if="state.enabled && !shownDrafts.length" class="mt-3 text-sm text-muted-foreground">{{ draftFilter ? 'Không có đơn ở trạng thái này.' : 'Chưa có đơn nháp.' }}</p>
    <ul v-else-if="shownDrafts.length" class="divide-y">
      <li v-for="draft in shownDrafts" :key="draft.id" class="grid min-w-0 gap-3 py-4 text-sm lg:grid-cols-[minmax(0,1fr)_auto]"
        :class="{ 'border-l-2 border-primary bg-accent px-3': route.query.draft === draft.id }">
        <div class="min-w-0 space-y-1.5 break-words">
          <p class="flex flex-wrap items-center gap-2"><span class="font-semibold tabular-nums">{{ draft.order_id || draft.id.slice(0, 8) }}</span>
            <span class="tenant-records-state"
              :data-tone="draft.status === 'approved' ? 'success' : draft.status === 'returned' ? 'danger' : draft.status === 'submitted' ? 'active' : 'neutral'">{{ statusLabel[draft.status] || draft.status }}</span></p>
          <p class="text-muted-foreground">Khách #{{ draft.customer_id }} · {{ draft.payload.items.map(row => row.quantity + ' × ' + row.id).join(', ') }}</p>
          <p v-if="draft.payload.expected_quote">
            Tạm tính {{ money.format(draft.payload.expected_quote.subtotal ?? 0) }} ·
            Giảm {{ money.format(draft.payload.expected_quote.discount_amount ?? 0) }} ·
            Phí giao {{ money.format(draft.payload.expected_quote.shipping_fee ?? 0) }} ·
            <strong>Tổng {{ money.format(draft.payload.expected_quote.total ?? 0) }}</strong>
          </p>
          <p v-if="draft.reason" class="text-destructive">Lý do trả lại: {{ draft.reason }}</p>
        </div>
        <div v-if="draft.actor === state.actor && ['draft', 'returned'].includes(draft.status)" class="flex flex-wrap items-start gap-2">
          <AppButton size="sm" class="task-touch" :disabled="busy" @click="apply('submit', draft)">Gửi duyệt</AppButton>
          <AppButton variant="secondary" size="sm" class="task-touch" :disabled="busy" @click="openDraft(draft)">Sửa</AppButton>
          <AppButton v-if="draft.payload.conversation_id" variant="secondary" size="sm" class="task-touch" :disabled="busy" @click="apply('quote', draft)">Gửi báo giá</AppButton>
          <AppButton variant="ghost" size="sm" class="task-touch !text-destructive" :disabled="busy" @click="apply('remove', draft)">Xóa nháp</AppButton>
        </div>
        <div v-if="draft.status === 'submitted' && state.can_approve" class="flex flex-wrap items-start gap-2">
          <AppButton v-if="state.self_approval || draft.actor !== state.actor" size="sm" class="task-touch" :disabled="busy" @click="apply('approve', draft)">Duyệt đơn</AppButton>
          <AppButton variant="secondary" size="sm" class="task-touch" @click="returning = returning?.id === draft.id ? null : draft">Trả lại</AppButton>
          <form v-if="returning?.id === draft.id" class="grid w-full gap-2" @submit.prevent="apply('return', draft)">
            <label class="task-field">Lý do trả lại<input v-model="reason" required maxlength="500" /></label>
            <AppButton type="submit" size="sm" class="task-touch justify-self-start" :disabled="busy || !reason.trim()">Xác nhận trả lại</AppButton>
          </form>
        </div>
      </li>
    </ul>
    <dialog ref="dialog" aria-labelledby="draft-title" class="task-dialog" @close="draftOpen = false">
      <header class="task-dialog-heading">
        <h3 id="draft-title" class="text-lg font-semibold">{{ editing ? 'Sửa đơn nháp' : 'Lập đơn nháp' }}</h3>
        <p class="mt-1 text-sm text-muted-foreground">Thanh toán khi nhận hàng (COD)</p>
      </header>
      <form @submit.prevent="apply(editing ? 'edit' : 'create', editing || undefined)">
       <div class="task-dialog-body text-sm">
        <DraftCustomerPicker v-if="draftOpen && !editing && !conversation" :model-value="customer" @update:model-value="selectCustomer" />
        <p v-else-if="!editing" class="task-status">Dùng hồ sơ khách đã liên kết với hội thoại.</p>
        <fieldset class="min-w-0 space-y-3 border-t pt-3">
          <legend class="pr-2 font-semibold">Sản phẩm</legend>
          <div v-for="(item, index) in form.items" :key="index" class="grid grid-cols-[minmax(0,1fr)_5.5rem_auto] items-end gap-2">
            <label class="task-field">SKU <input v-model.trim="item.id" required pattern="[A-Z0-9\-]{3,40}" /></label>
            <label class="task-field">Số lượng <input v-model.number="item.quantity" required min="1" max="20" type="number" /></label>
            <AppButton v-if="form.items.length > 1" variant="ghost" size="sm" class="task-touch !px-2" :aria-label="'Bỏ sản phẩm ' + (index + 1)" @click="form.items.splice(index, 1)">Bỏ</AppButton>
          </div>
          <AppButton v-if="form.items.length < 50" variant="secondary" size="sm" class="task-touch" @click="form.items.push({ id: '', quantity: 1 })"><Plus class="size-4" />Thêm SKU</AppButton>
        </fieldset>
        <fieldset class="min-w-0 space-y-3 border-t pt-3">
        <legend class="pr-2 font-semibold">Giao hàng</legend>
        <label class="task-field">Số điện thoại <input v-model.trim="form.phone" required type="tel" /></label>
        <div class="grid gap-3 sm:grid-cols-2">
          <label class="task-field">Tỉnh/thành
            <select v-model="form.province_code" required @change="form.ward_code = ''">
              <option value="">Chọn tỉnh/thành</option><option v-for="row in divisions" :key="row.code" :value="String(row.code)">{{ row.name }}</option>
            </select>
          </label>
          <label class="task-field">Phường/xã
            <select v-model="form.ward_code" required :disabled="!form.province_code">
              <option value="">Chọn phường/xã</option><option v-for="row in wards" :key="row.code" :value="String(row.code)">{{ row.name }}</option>
            </select>
          </label>
        </div>
        <label class="task-field">Số nhà và đường <input v-model.trim="form.address_detail" required minlength="5" /></label>
        <label class="flex min-h-11 items-center gap-2"><input v-model="form.confirm_address" type="checkbox" class="size-4 shrink-0 accent-primary" /> Khách đã xác nhận địa chỉ giao hàng</label>
        </fieldset>
        <label class="task-field">Mã giảm giá <input v-model.trim="form.coupon_code" maxlength="24" /></label>
        <p v-if="notice" class="task-status" role="status">{{ notice }}</p>
       </div>
        <div class="task-dialog-actions">
          <AppButton variant="secondary" @click="dialog?.close()">Đóng</AppButton>
          <AppButton type="submit" :loading="busy">Lưu nháp</AppButton>
        </div>
      </form>
    </dialog>
    <dialog ref="permissionsDialog" aria-labelledby="approval-title" class="task-dialog [--task-width:30rem]">
      <header class="task-dialog-heading"><h3 id="approval-title" class="text-lg font-semibold">Quyền duyệt đơn của nhân viên</h3></header>
      <form @submit.prevent="approvalSettings(true)">
       <div class="task-dialog-body text-sm">
        <fieldset class="min-w-0">
          <legend class="font-semibold">Nhân viên được duyệt đơn</legend>
          <p v-if="!staff.length" class="mt-2 text-muted-foreground">Chưa có tài khoản nhân viên.</p>
          <label v-for="person in staff" :key="person.id" class="flex min-h-11 items-center gap-2 border-b py-2 break-all"><input v-model="approvers" type="checkbox" :value="person.id" class="size-4 shrink-0 accent-primary" /> {{ person.email }}</label>
        </fieldset>
        <label class="flex min-h-11 items-center gap-2"><input v-model="selfApproval" type="checkbox" class="size-4 shrink-0 accent-primary" /> Cho phép người có quyền tự duyệt đơn mình lập</label>
        <p v-if="notice" role="status" class="task-status">{{ notice }}</p>
       </div>
       <div class="task-dialog-actions">
        <AppButton variant="secondary" @click="permissionsDialog?.close()">Đóng</AppButton>
        <AppButton type="submit">Lưu quyền</AppButton>
       </div>
      </form>
    </dialog>
  </section>
</template>
