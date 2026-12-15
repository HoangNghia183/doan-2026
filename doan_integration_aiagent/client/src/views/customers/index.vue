<script setup lang="ts">
import {
  computed,
  onMounted,
  ref,
  watch,
} from 'vue';

import {
  Loader2,
  PencilIcon,
  PlusIcon,
  RefreshCw,
  Search,
  UsersRound,
  X,
} from 'lucide-vue-next';
import { useRoute, useRouter } from 'vue-router'

import {
  AppButton,
  AppTable,
  AppTableBody,
  AppTableCell,
  AppTableHeadCell,
  AppTableHeader,
  AppTableRow,
} from '@/components/base';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs'
import { useAuth } from '@/composables/useAuth';
import { useDebounce } from '@/composables/useDebounce';
import apiClient from '@/services/api';
import type { Customer } from '@/types/customer';
import {
  formatRecordDateTime,
  getInitials,
} from '@/utils/format';

import CustomerDetailDialog from './CustomerDetailDialog.vue';
import CustomerSyncPanel from './CustomerSyncPanel.vue';
import CustomerDialog from './CustomerDialog.vue';
import '@/assets/tenant-records.css'

const { currentOrgId, isTenantAdmin } = useAuth()
const route = useRoute()
const router = useRouter()
const activeTab = computed(() => isTenantAdmin.value && route.query.tab === 'sync' ? 'sync' : 'customers')

function selectTab(tab: string | number) {
  void router.replace({ query: { ...route.query, tab: tab === 'sync' && isTenantAdmin.value ? 'sync' : undefined } })
}

let listRequest = 0
const customers = ref<Customer[]>([])
const loading = ref(false)
const listError = ref(false)
const searchQuery = ref('')
const offset = ref(0)
const pageSize = 50
const hasNext = ref(false)

const showCustomerModal = ref(false)
const showDetailModal = ref(false)
const editingCustomer = ref<string | null>(null)
const managedCustomer = ref(false)
const selectedCustomer = ref<Customer | null>(null)

const customerForm = ref({ email: '', name: '', phone: '', external_id: '' })

const loadCustomers = async () => {
  const request = ++listRequest
  loading.value = true
  listError.value = false
  try {
    const { data } = await apiClient.get<Customer[]>('/customers', {
      params: { search: searchQuery.value.trim() || undefined, limit: pageSize + 1, offset: offset.value },
    })
    if (request !== listRequest) return
    customers.value = data.slice(0, pageSize)
    hasNext.value = data.length > pageSize
  } catch {
    if (request === listRequest) listError.value = true
  } finally {
    if (request === listRequest) loading.value = false
  }
}

const debouncedSearch = useDebounce(() => {
  offset.value = 0
  loadCustomers()
}, 300)

function clearSearch() {
  searchQuery.value = ''
  offset.value = 0
  void loadCustomers()
}

function customerLabel(customer: Customer) {
  return customer.name || customer.email || customer.phone || 'Khách chưa có tên'
}

const openCreateModal = () => {
  editingCustomer.value = null
  managedCustomer.value = false
  customerForm.value = { email: '', name: '', phone: '', external_id: '' }
  showCustomerModal.value = true
}

const editCustomer = (customer: Customer) => {
  editingCustomer.value = customer.id
  managedCustomer.value = Boolean(customer.metadata?.customer_sync || customer.metadata?.storefront_account)
  customerForm.value = {
    email: customer.email || '',
    name: customer.name || '',
    phone: customer.phone || '',
    external_id: customer.external_id || '',
  }
  showCustomerModal.value = true
}

const saveCustomer = async () => {
  try {
    const data = {
      email: customerForm.value.email.trim() || null,
      name: customerForm.value.name || null,
      phone: customerForm.value.phone.trim() || null,
      external_id: customerForm.value.external_id || null,
    }
    if (editingCustomer.value) {
      await apiClient.put(`/customers/${editingCustomer.value}`, data)
    } else {
      await apiClient.post('/customers', data)
    }
    showCustomerModal.value = false
    await loadCustomers()
  } catch (error) {
    console.error('Failed to save customer:', error)
  }
}

const viewCustomer = async (customerId: string) => {
  const orgId = currentOrgId.value
  try {
    const response = await apiClient.get(`/customers/${customerId}`, {
      params: { include_orders: true },
    })
    if (orgId !== currentOrgId.value) return
    selectedCustomer.value = response.data
    showDetailModal.value = true
  } catch (error) {
    console.error('Failed to load customer details:', error)
  }
}

const nextPage = () => { offset.value += pageSize; loadCustomers() }
const previousPage = () => { offset.value = Math.max(0, offset.value - pageSize); loadCustomers() }

watch(currentOrgId, (_, previousOrgId) => {
  if (previousOrgId && route.query.tab === 'sync') selectTab('customers')
  offset.value = 0
  customers.value = []
  selectedCustomer.value = null
  showCustomerModal.value = false
  showDetailModal.value = false
  void loadCustomers()
})
onMounted(() => loadCustomers())
</script>

<template>
  <Tabs :model-value="activeTab" class="tenant-records flex h-full flex-col overflow-hidden bg-background font-manrope" @update:model-value="selectTab">
    <header class="tenant-records-header shrink-0">
      <h1>Khách hàng</h1>
      <TabsList class="tenant-records-tabs" aria-label="Trang khách hàng">
        <TabsTrigger value="customers"><UsersRound class="size-4" aria-hidden="true" />Danh sách khách hàng</TabsTrigger>
        <TabsTrigger v-if="isTenantAdmin" value="sync"><RefreshCw class="size-4" aria-hidden="true" />Đồng bộ API</TabsTrigger>
      </TabsList>
    </header>

    <TabsContent value="customers" class="m-0 min-h-0 flex-1 overflow-auto">
      <div class="tenant-records-body">
        <section aria-label="Danh sách khách hàng" class="tenant-records-panel overflow-hidden" :aria-busy="loading">
          <div class="tenant-records-tools">
            <label class="tenant-records-field flex-[1_1_18rem] sm:max-w-md">
              Tìm khách hàng
              <span class="relative">
                <Search class="pointer-events-none absolute left-3 top-3.5 size-4 text-muted-foreground" aria-hidden="true" />
                <input v-model="searchQuery" type="search" autocomplete="off" placeholder="Tên, email hoặc số điện thoại"
                  class="tenant-records-control tenant-records-search" @input="debouncedSearch" />
                <button v-if="searchQuery" type="button" class="absolute inset-y-0 right-0 grid w-11 place-items-center rounded-r-lg text-muted-foreground hover:bg-muted"
                  aria-label="Xóa tìm kiếm" @click="clearSearch"><X class="size-4" aria-hidden="true" /></button>
              </span>
            </label>
            <AppButton v-if="isTenantAdmin" class="min-h-11 sm:ml-auto" @click="openCreateModal">
              <PlusIcon class="size-4" aria-hidden="true" />Thêm khách hàng
            </AppButton>
          </div>

          <p v-if="loading" role="status" class="flex items-center justify-center gap-2 px-4 py-10 text-sm text-muted-foreground">
            <Loader2 class="size-4 animate-spin" aria-hidden="true" />Đang tải khách hàng…
          </p>
          <div v-else-if="listError" role="alert" class="space-y-2 px-4 py-6 text-sm">
            <p class="text-destructive">Không tải được danh sách khách hàng.</p>
            <AppButton variant="secondary" @click="loadCustomers">Thử lại</AppButton>
          </div>
          <div v-else-if="!customers.length" class="px-4 py-10 text-center">
            <h2 class="text-base font-semibold">{{ searchQuery.trim() ? 'Không tìm thấy khách hàng' : 'Chưa có khách hàng' }}</h2>
            <p v-if="searchQuery.trim()" class="mt-1 text-sm text-muted-foreground">Thử tên, email hoặc số điện thoại khác.</p>
          </div>

          <template v-else>
            <ul class="divide-y lg:hidden">
              <li v-for="customer in customers" :key="customer.id" class="min-w-0 space-y-2 px-4 py-3">
                <div class="flex items-start justify-between gap-3">
                  <div class="min-w-0">
                    <p class="break-words font-semibold">{{ customerLabel(customer) }}</p>
                    <p v-if="customer.name && customer.email" class="break-all text-xs text-muted-foreground">{{ customer.email }}</p>
                  </div>
                  <span class="tenant-records-metadata shrink-0 text-xs">{{ customer.order_count ?? 0 }} đơn</span>
                </div>
                <p v-if="customer.phone && customerLabel(customer) !== customer.phone" class="tenant-records-metadata text-sm">{{ customer.phone }}</p>
                <p class="tenant-records-metadata text-xs">Tạo hồ sơ {{ formatRecordDateTime(customer.created_at) }}</p>
                <div class="flex flex-wrap justify-end gap-2 border-t pt-2">
                  <AppButton variant="ghost" size="sm" class="min-h-11" :aria-label="'Chi tiết ' + customerLabel(customer)" @click="viewCustomer(customer.id)">Chi tiết</AppButton>
                  <AppButton v-if="isTenantAdmin" variant="secondary" size="sm" class="min-h-11" :aria-label="'Sửa ' + customerLabel(customer)" @click="editCustomer(customer)">
                    <PencilIcon class="size-3.5" aria-hidden="true" />Sửa
                  </AppButton>
                </div>
              </li>
            </ul>

            <div class="hidden overflow-x-auto lg:block" role="region" aria-label="Bảng khách hàng" tabindex="0">
              <AppTable class="tenant-records-table min-w-[42rem]">
                <AppTableHeader>
                  <tr>
                    <AppTableHeadCell scope="col">Khách hàng</AppTableHeadCell>
                    <AppTableHeadCell scope="col">Số điện thoại</AppTableHeadCell>
                    <AppTableHeadCell scope="col" class="text-right">Đơn hàng</AppTableHeadCell>
                    <AppTableHeadCell scope="col">Ngày tạo hồ sơ</AppTableHeadCell>
                    <AppTableHeadCell scope="col" class="text-right">Thao tác</AppTableHeadCell>
                  </tr>
                </AppTableHeader>
                <AppTableBody>
                  <AppTableRow v-for="customer in customers" :key="customer.id">
                    <AppTableCell class="min-w-0">
                      <div class="flex items-center gap-3">
                        <span class="grid size-9 shrink-0 place-items-center rounded-full bg-muted text-xs font-semibold text-muted-foreground" aria-hidden="true">
                          {{ getInitials(customer.name || customer.email) }}
                        </span>
                        <div class="min-w-0">
                          <button type="button" class="block break-words text-left font-semibold underline-offset-4 hover:underline"
                            @click="viewCustomer(customer.id)">{{ customerLabel(customer) }}</button>
                          <p v-if="customer.name && customer.email" class="break-all text-xs text-muted-foreground">{{ customer.email }}</p>
                        </div>
                      </div>
                    </AppTableCell>
                    <AppTableCell class="tenant-records-metadata whitespace-nowrap">{{ customer.phone || '—' }}</AppTableCell>
                    <AppTableCell class="text-right tabular-nums">{{ customer.order_count ?? 0 }}</AppTableCell>
                    <AppTableCell class="tenant-records-metadata whitespace-nowrap text-xs">
                      <time :datetime="customer.created_at">{{ formatRecordDateTime(customer.created_at) }}</time>
                    </AppTableCell>
                    <AppTableCell>
                      <div class="flex justify-end gap-1">
                        <AppButton variant="ghost" size="sm" :aria-label="'Chi tiết ' + customerLabel(customer)" @click="viewCustomer(customer.id)">Chi tiết</AppButton>
                        <AppButton v-if="isTenantAdmin" variant="secondary" size="sm" :aria-label="'Sửa ' + customerLabel(customer)" @click="editCustomer(customer)">
                          <PencilIcon class="size-3.5" aria-hidden="true" />Sửa
                        </AppButton>
                      </div>
                    </AppTableCell>
                  </AppTableRow>
                </AppTableBody>
              </AppTable>
            </div>
          </template>

          <nav v-if="!loading && !listError && (offset > 0 || hasNext)" aria-label="Phân trang khách hàng"
            class="flex flex-wrap items-center justify-between gap-2 border-t px-4 py-3">
            <span class="tenant-records-metadata text-sm">Trang {{ Math.floor(offset / pageSize) + 1 }}</span>
            <div class="flex gap-2">
              <AppButton variant="secondary" :disabled="offset === 0" @click="previousPage">Trước</AppButton>
              <AppButton variant="secondary" :disabled="!hasNext" @click="nextPage">Tiếp</AppButton>
            </div>
          </nav>
        </section>
      </div>
    </TabsContent>

    <TabsContent v-if="activeTab === 'sync' && isTenantAdmin" value="sync" class="m-0 min-h-0 flex-1 overflow-auto">
      <div class="tenant-records-body"><CustomerSyncPanel :key="currentOrgId || ''" @synced="loadCustomers" /></div>
    </TabsContent>

    <CustomerDialog
      :open="showCustomerModal"
      :editing="!!editingCustomer"
      :form="customerForm"
      :external-id-readonly="managedCustomer"
      @update:open="showCustomerModal = $event"
      @update:form="customerForm = $event"
      @save="saveCustomer"
    />

    <CustomerDetailDialog
      :open="showDetailModal"
      :customer="selectedCustomer"
      @update:open="showDetailModal = $event"
    />
  </Tabs>
</template>
