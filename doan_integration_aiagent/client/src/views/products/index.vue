<script setup lang="ts">
import {
  computed,
  onMounted,
  ref,
  watch,
} from 'vue';

import {
  ArrowUpDown,
  ChevronLeft,
  ChevronRight,
  Loader2,
  Package,
  PencilLine,
  RefreshCw,
} from 'lucide-vue-next';
import {
  useRoute,
  useRouter,
} from 'vue-router';
import { isAxiosError } from 'axios';
import { toast } from 'vue-sonner';
import { useMediaQuery } from '@vueuse/core';

import {
  AppButton,
  AppTable,
  AppTableBody,
  AppTableCell,
  AppTableHeadCell,
  AppTableHeader,
  AppTableRow,
} from '@/components/base';
import ProductSyncSettings from '@/components/ProductSyncSettings.vue';
import {
  Tabs,
  TabsContent,
  TabsList,
  TabsTrigger,
} from '@/components/ui/tabs';
import { useSyncStatusWS } from '@/composables/useSyncStatusWS';
import apiClient from '@/services/api';
import type { Product } from '@/types/product';
import { formatRecordDateTime } from '@/utils/format'
import '@/assets/tenant-records.css'

import ProductToolbar from './ProductToolbar.vue';
import SourceProductEditor from './SourceProductEditor.vue'
import { useAuth } from '@/composables/useAuth'

defineOptions({ name: 'ProductsView' })

const route = useRoute()
const router = useRouter()
const { connected: syncConnected, lastMessage: lastSyncMessage } = useSyncStatusWS()

const activeTab = ref('products')
const { isTenantAdmin, currentOrgId } = useAuth()
const productEditor = ref<InstanceType<typeof SourceProductEditor>>()
const sourceWritable = ref(false)
const sourceNotice = ref('')

function sourceAvailability(enabled: boolean, reason: string) {
  sourceWritable.value = enabled
  sourceNotice.value = reason
}

watch(currentOrgId, () => sourceAvailability(false, ''))

watch(
  () => route.query.tab,
  (t) => {
    if (t === 'sync' || t === 'products') activeTab.value = t
  },
  { immediate: true },
)
const products = ref<Product[]>([])
const loading = ref(false)
const syncing = ref(false)
const searching = ref(false)
const searchQuery = ref('')
const isRAGSearch = ref(false)
const skip = ref(0)
const limit = ref(20)
const totalProducts = ref(0)
const ragPageSize = ref(8)
const ragPage = ref(1)
const compact = useMediaQuery('(max-width: 639px)')
const preferredViewMode = ref<'table' | 'grid' | null>(null)
const viewMode = computed({
  get: () => preferredViewMode.value ?? (compact.value ? 'grid' : 'table'),
  set: (mode: 'table' | 'grid') => { preferredViewMode.value = mode },
})
const statusFilter = ref<string>('all')
const sortBy = ref<'name' | 'is_active' | 'synced_at'>('name')
const sortOrder = ref<'asc' | 'desc'>('asc')
function productError(error: unknown, fallback: string) {
  const detail = isAxiosError(error) ? error.response?.data?.detail : null
  return typeof detail === 'string' ? detail : fallback
}

const currentPage = computed(() => Math.floor(skip.value / limit.value) + 1)
const totalPages = computed(() => Math.ceil(totalProducts.value / limit.value))

const filteredProducts = computed(() => {
  let result = products.value
  if (statusFilter.value !== 'all') {
    result = result.filter((p) => (statusFilter.value === 'active' ? p.is_active : !p.is_active))
  }
  return result
})

const sortedProducts = computed(() => {
  const sorted = [...filteredProducts.value]
  if (isRAGSearch.value) {
    sorted.sort((a, b) => (b.similarity ?? 0) - (a.similarity ?? 0))
    return sorted
  }
  sorted.sort((a, b) => {
    let comparison = 0
    if (sortBy.value === 'name') comparison = a.name.localeCompare(b.name)
    else if (sortBy.value === 'is_active') comparison = (a.is_active ? 1 : 0) - (b.is_active ? 1 : 0)
    return sortOrder.value === 'asc' ? comparison : -comparison
  })
  return sorted
})

const currentDisplayPage = computed(() => (isRAGSearch.value ? ragPage.value : currentPage.value))
const totalDisplayPages = computed(() => {
  if (isRAGSearch.value) return Math.max(1, Math.ceil(sortedProducts.value.length / ragPageSize.value))
  return Math.max(1, totalPages.value || 1)
})

const paginatedProducts = computed(() => {
  if (!isRAGSearch.value) return sortedProducts.value
  const start = (ragPage.value - 1) * ragPageSize.value
  const end = start + ragPageSize.value
  return sortedProducts.value.slice(start, end)
})

const visiblePages = computed(() => {
  const total = totalDisplayPages.value
  const current = currentDisplayPage.value
  const start = Math.max(1, current - 2)
  const end = Math.min(total, start + 4)
  const pages: number[] = []
  for (let i = start; i <= end; i += 1) pages.push(i)
  return pages
})

const loadProducts = async () => {
  loading.value = true
  try {
    let response = await apiClient.get<Product[]>('/products/', { params: { skip: skip.value, limit: limit.value } })
    if (!response.data.length && skip.value > 0) {
      skip.value = 0
      response = await apiClient.get<Product[]>('/products/', { params: { skip: 0, limit: limit.value } })
    }
    products.value = response.data
    totalProducts.value = response.data.length === limit.value ? skip.value + limit.value + 1 : skip.value + response.data.length
    isRAGSearch.value = false
  } catch (error) { toast.error(productError(error, 'Không thể tải danh mục sản phẩm')) } finally { loading.value = false }
}

const searchWithRAG = async () => {
  const query = searchQuery.value.trim()
  if (!query) return
  searching.value = true
  try {
    const response = await apiClient.post('/products/search', { query, top_k: 20, similarity_threshold: 0.5 })
    products.value = response.data; isRAGSearch.value = true; ragPage.value = 1
  } catch (error) {
    toast.error(productError(error, 'Không thể tìm sản phẩm. Vui lòng thử lại.'))
  } finally { searching.value = false }
}

const clearRAGSearch = () => { searchQuery.value = ''; isRAGSearch.value = false; ragPage.value = 1; loadProducts() }
function updateSearchQuery(query: string) {
  if (!query && isRAGSearch.value) clearRAGSearch()
  else searchQuery.value = query
}
const clearCatalogFilters = () => {
  statusFilter.value = 'all'
  clearRAGSearch()
}
const syncProducts = async () => {
  if (syncing.value) return
  syncing.value = true
  try {
    const { data } = await apiClient.post('/products/sync')
    await loadProducts()
    if (data.errors) toast.error(`Đồng bộ gặp ${data.errors} lỗi. Vui lòng kiểm tra cấu hình nguồn.`)
    else toast.success(`Đã đồng bộ danh mục. ${data.deactivated} sản phẩm đã rời nguồn.`)
  } catch (error) {
    toast.error(productError(error, 'Không thể đồng bộ sản phẩm'))
  } finally { syncing.value = false }
}
const viewProduct = (productId: string) => router.push({ name: 'product-detail', params: { id: productId } })
const toggleSort = (field: 'name' | 'is_active' | 'synced_at') => {
  if (sortBy.value === field) sortOrder.value = sortOrder.value === 'asc' ? 'desc' : 'asc'
  else { sortBy.value = field; sortOrder.value = 'asc' }
}

const goToPage = (page: number) => {
  if (page < 1 || page > totalDisplayPages.value) return
  if (isRAGSearch.value) {
    ragPage.value = page
    return
  }
  skip.value = (page - 1) * limit.value
  loadProducts()
}
const goPrevPage = () => goToPage(currentDisplayPage.value - 1)
const goNextPage = () => goToPage(currentDisplayPage.value + 1)

watch(sortedProducts, () => {
  if (!isRAGSearch.value) return
  if (ragPage.value > totalDisplayPages.value) ragPage.value = totalDisplayPages.value
})

watch(activeTab, (tab) => {
  if (tab === 'products') void loadProducts()
})
watch(lastSyncMessage, (message) => {
  if (message?.type === 'sync_completed' && message.event_type !== 'order_sync' && activeTab.value === 'products') {
    void loadProducts()
  }
})
onMounted(() => loadProducts())
</script>

<template>
  <Tabs v-model="activeTab" class="tenant-records flex h-full min-h-0 min-w-0 flex-col overflow-hidden bg-background font-manrope">
    <header class="tenant-records-header shrink-0">
      <h1>Sản phẩm</h1>
      <TabsList class="tenant-records-tabs">
        <TabsTrigger value="products"><Package aria-hidden="true" />Danh sách sản phẩm</TabsTrigger>
        <TabsTrigger value="sync"><RefreshCw aria-hidden="true" />Đồng bộ API</TabsTrigger>
      </TabsList>
    </header>

    <TabsContent value="products" class="m-0 min-h-0 flex-1 overflow-auto">
      <div class="tenant-records-body">
        <div v-if="sourceNotice || !isTenantAdmin" class="flex flex-wrap items-center justify-between gap-2 rounded-lg border bg-card px-4 py-2 text-sm text-muted-foreground" role="status">
          <p>{{ isTenantAdmin ? sourceNotice : 'Tài khoản nhân viên có quyền xem danh mục.' }}</p>
          <AppButton v-if="isTenantAdmin" variant="ghost" size="sm" @click="productEditor?.checkConnection()">Kiểm tra lại</AppButton>
        </div>
        <section aria-label="Danh sách sản phẩm" class="tenant-records-panel overflow-hidden" :aria-busy="loading || searching">
          <ProductToolbar
            :search-query="searchQuery"
            :status-filter="statusFilter"
            :view-mode="viewMode"
            :searching="searching"
            :syncing="syncing"
            @update:search-query="updateSearchQuery"
            @update:status-filter="statusFilter = $event"
            @update:view-mode="viewMode = $event"
            @search="searchWithRAG"
            @sync="syncProducts"
          >
            <template #actions>
              <SourceProductEditor v-if="isTenantAdmin" ref="productEditor"
                :key="currentOrgId || ''" @availability="sourceAvailability" />
            </template>
          </ProductToolbar>
          <div v-if="isRAGSearch || statusFilter !== 'all'" class="flex flex-wrap items-center justify-between gap-2 border-b px-4 py-2 text-sm">
            <span class="text-muted-foreground" role="status">{{ isRAGSearch ? filteredProducts.length + ' kết quả tìm kiếm AI' : filteredProducts.length + ' sản phẩm trên trang này' }}</span>
            <AppButton variant="ghost" size="sm" @click="clearCatalogFilters">Xóa bộ lọc</AppButton>
          </div>

          <p v-if="loading" role="status" class="flex items-center justify-center gap-2 px-4 py-12 text-sm text-muted-foreground">
            <Loader2 class="size-4 animate-spin" aria-hidden="true" />Đang tải sản phẩm…
          </p>
          <div v-else-if="!filteredProducts.length" class="px-4 py-12 text-center">
            <h2 class="text-base font-semibold">{{ isRAGSearch || statusFilter !== 'all' ? 'Không tìm thấy sản phẩm phù hợp' : 'Chưa có sản phẩm' }}</h2>
            <p v-if="!isRAGSearch && statusFilter === 'all'" class="mt-1 text-sm text-muted-foreground">Đồng bộ để lấy danh mục từ shop.</p>
          </div>
          <div v-else-if="viewMode === 'table'" class="overflow-x-auto" role="region" aria-label="Bảng sản phẩm" tabindex="0">
            <AppTable class="tenant-records-table min-w-[41rem]">
              <AppTableHeader>
                <tr>
                  <AppTableHeadCell scope="col" :aria-sort="sortBy === 'name' && !isRAGSearch ? (sortOrder === 'asc' ? 'ascending' : 'descending') : undefined">
                    <button type="button" :disabled="isRAGSearch" class="flex items-center gap-1.5" @click="toggleSort('name')">Sản phẩm <ArrowUpDown v-if="!isRAGSearch" class="size-3.5" aria-hidden="true" /></button>
                  </AppTableHeadCell>
                  <AppTableHeadCell v-if="isRAGSearch" scope="col">Độ phù hợp</AppTableHeadCell>
                  <AppTableHeadCell scope="col">SKU</AppTableHeadCell>
                  <AppTableHeadCell scope="col" :aria-sort="sortBy === 'is_active' && !isRAGSearch ? (sortOrder === 'asc' ? 'ascending' : 'descending') : undefined">
                    <button type="button" :disabled="isRAGSearch" class="flex items-center gap-1.5" @click="toggleSort('is_active')">Trạng thái <ArrowUpDown v-if="!isRAGSearch" class="size-3.5" aria-hidden="true" /></button>
                  </AppTableHeadCell>
                  <AppTableHeadCell scope="col">Đồng bộ lần cuối</AppTableHeadCell>
                  <AppTableHeadCell scope="col" class="text-right">Thao tác</AppTableHeadCell>
                </tr>
              </AppTableHeader>
              <AppTableBody>
                <AppTableRow v-for="product in paginatedProducts" :key="product.id">
                  <AppTableCell class="min-w-48 max-w-sm">
                    <div class="flex items-center gap-3">
                      <div class="grid size-10 shrink-0 place-items-center overflow-hidden rounded-lg border bg-muted">
                        <img v-if="product.images?.length" :src="product.images[0]" alt="" class="size-full object-cover" />
                        <Package v-else class="size-4 text-muted-foreground" aria-hidden="true" />
                      </div>
                      <div class="min-w-0">
                        <RouterLink :to="{ name: 'product-detail', params: { id: product.id } }"
                          class="block break-words font-semibold text-foreground underline-offset-4 hover:underline">{{ product.name }}</RouterLink>
                        <p v-if="product.description" :title="product.description" class="line-clamp-1 text-xs text-muted-foreground">{{ product.description }}</p>
                      </div>
                    </div>
                  </AppTableCell>
                  <AppTableCell v-if="isRAGSearch" class="whitespace-nowrap tabular-nums">{{ ((product.similarity ?? 0) * 100).toFixed(1) }}%</AppTableCell>
                  <AppTableCell class="tenant-records-metadata whitespace-nowrap text-xs"><code>{{ product.external_id }}</code></AppTableCell>
                  <AppTableCell class="whitespace-nowrap">
                    <span class="tenant-records-state" :data-tone="product.is_active ? 'success' : 'neutral'">{{ product.is_active ? 'Đang bán' : 'Ngừng bán' }}</span>
                  </AppTableCell>
                  <AppTableCell class="tenant-records-metadata whitespace-nowrap text-xs">
                    <time v-if="product.synced_at" :datetime="product.synced_at">{{ formatRecordDateTime(product.synced_at) }}</time>
                    <span v-else>Chưa đồng bộ</span>
                  </AppTableCell>
                  <AppTableCell>
                    <div class="flex justify-end gap-1">
                      <AppButton variant="ghost" size="sm" :aria-label="'Xem chi tiết ' + product.external_id" @click="viewProduct(product.id)">Chi tiết</AppButton>
                      <AppButton v-if="isTenantAdmin" variant="secondary" size="sm" :aria-label="'Sửa sản phẩm ' + product.external_id" @click="productEditor?.edit(product.external_id)">
                        <PencilLine class="size-3.5" aria-hidden="true" />{{ sourceWritable ? 'Sửa' : 'Thuộc tính' }}
                      </AppButton>
                    </div>
                  </AppTableCell>
                </AppTableRow>
              </AppTableBody>
            </AppTable>
          </div>
          <ul v-else class="grid gap-3 p-3 sm:grid-cols-2 sm:p-4 lg:grid-cols-3 2xl:grid-cols-4">
            <li v-for="product in paginatedProducts" :key="product.id" class="grid min-w-0 grid-cols-[4rem_minmax(0,1fr)] items-start gap-3 rounded-lg border p-3 sm:grid-cols-1">
              <div class="grid aspect-square place-items-center overflow-hidden rounded-md bg-muted sm:aspect-[4/3]">
                <img v-if="product.images?.length" :src="product.images[0]" alt="" class="size-full object-contain" />
                <Package v-else class="size-5 text-muted-foreground" aria-hidden="true" />
              </div>
              <div class="min-w-0 space-y-2">
                <RouterLink :to="{ name: 'product-detail', params: { id: product.id } }" class="block break-words text-sm font-semibold text-foreground underline-offset-4 hover:underline">{{ product.name }}</RouterLink>
                <div class="flex flex-wrap items-center gap-x-3 gap-y-1">
                  <code class="tenant-records-metadata break-all text-xs">{{ product.external_id }}</code>
                  <span class="tenant-records-state" :data-tone="product.is_active ? 'success' : 'neutral'">{{ product.is_active ? 'Đang bán' : 'Ngừng bán' }}</span>
                </div>
                <p v-if="product.description" :title="product.description" class="line-clamp-2 text-xs text-muted-foreground">{{ product.description }}</p>
                <p v-if="isRAGSearch" class="tenant-records-metadata text-xs">Độ phù hợp {{ ((product.similarity ?? 0) * 100).toFixed(1) }}%</p>
                <p class="tenant-records-metadata text-xs">
                  <time v-if="product.synced_at" :datetime="product.synced_at">Đồng bộ {{ formatRecordDateTime(product.synced_at) }}</time>
                  <span v-else>Chưa đồng bộ</span>
                </p>
                <div class="flex flex-wrap justify-end gap-1 border-t pt-2">
                  <AppButton variant="ghost" size="sm" class="min-h-11" :aria-label="'Xem chi tiết ' + product.external_id" @click="viewProduct(product.id)">Chi tiết</AppButton>
                  <AppButton v-if="isTenantAdmin" variant="secondary" size="sm" class="min-h-11" :aria-label="'Sửa sản phẩm ' + product.external_id" @click="productEditor?.edit(product.external_id)">
                    <PencilLine class="size-3.5" aria-hidden="true" />{{ sourceWritable ? 'Sửa' : 'Thuộc tính' }}
                  </AppButton>
                </div>
              </div>
            </li>
          </ul>
          <nav v-if="totalDisplayPages > 1 && !loading" aria-label="Phân trang sản phẩm" class="flex flex-wrap items-center justify-between gap-2 border-t px-4 py-3">
            <span class="tenant-records-metadata text-sm">Trang {{ currentDisplayPage }}</span>
            <div class="flex flex-wrap gap-1">
              <AppButton variant="secondary" size="sm" :disabled="currentDisplayPage <= 1" aria-label="Trang trước" @click="goPrevPage"><ChevronLeft class="size-4" aria-hidden="true" /></AppButton>
              <AppButton v-for="p in visiblePages" :key="p" :variant="p === currentDisplayPage ? 'primary' : 'secondary'"
                size="sm" class="min-w-8" :aria-current="p === currentDisplayPage ? 'page' : undefined" @click="goToPage(p)">{{ p }}</AppButton>
              <AppButton variant="secondary" size="sm" :disabled="currentDisplayPage >= totalDisplayPages" aria-label="Trang sau" @click="goNextPage"><ChevronRight class="size-4" aria-hidden="true" /></AppButton>
            </div>
          </nav>
        </section>
      </div>
    </TabsContent>

    <TabsContent value="sync" class="m-0 min-h-0 flex-1 overflow-auto">
      <div class="tenant-records-body"><ProductSyncSettings :ws-connected="syncConnected" :last-sync-message="lastSyncMessage" /></div>
    </TabsContent>
  </Tabs>
</template>
