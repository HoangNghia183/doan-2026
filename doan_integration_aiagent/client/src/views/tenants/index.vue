<script setup lang="ts">
import {
  computed,
  onMounted,
  ref,
} from 'vue'

import {
  LogOut,
  ArrowRight,
  Building2,
  Copy,
  CopyPlus,
  Pencil,
  Plus,
  Search,
  Trash2,
} from 'lucide-vue-next'
import { useRouter } from 'vue-router'
import { isAxiosError } from 'axios'
import { toast } from 'vue-sonner'

import LogoutDialog from '@/components/LogoutDialog.vue'
import {
  Avatar,
  AvatarFallback,
} from '@/components/ui/avatar'
import { Button } from '@/components/ui/button'
import {
  Card,
  CardContent,
  CardHeader,
  CardTitle,
} from '@/components/ui/card'
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog'
import { Input } from '@/components/ui/input'
import {
  Tooltip,
  TooltipContent,
  TooltipTrigger,
} from '@/components/ui/tooltip'
import { useAuth, type Organization } from '@/composables/useAuth'
import apiClient from '@/services/api'
import '@/assets/tenant-records.css'

defineOptions({
  name: 'TenantManagementView',
})

interface AnalyticsRow {
  org_id?: string
  org_name: string
  total_orders: number
  total_revenue: number
  total_products: number
  total_staff: number
  total_conversations: number
  order_sync_configured: boolean
  last_order_sync_at: string | null
}

interface TenantRow extends Organization {
  total_orders: number
  total_revenue: number | null
  total_products: number
  total_staff: number
  total_conversations: number
  order_sync_configured: boolean
  last_order_sync_at: string | null
}

const router = useRouter()
const {
  clearUser,
  currentOrgId,
  currentUser,
  displayName,
  loadUser,
  loadOrganizations,
  organizations,
  switchOrganization,
} = useAuth()

const loading = ref(false)
const search = ref('')
const analyticsRows = ref<AnalyticsRow[]>([])
const showTenantDialog = ref(false)
const showCloneDialog = ref(false)
const showDeleteDialog = ref(false)
const showLogoutDialog = ref(false)
const savingTenant = ref(false)
const cloningTenant = ref(false)
const deletingTenant = ref(false)
const editingTenantId = ref<string | null>(null)
const tenantToDelete = ref<TenantRow | null>(null)
const deleteError = ref('')
const deleteBlockedByStaff = ref(false)
const cloningSource = ref<TenantRow | null>(null)
interface TenantCredentials {
  tenant_admin_email: string
  generated_password: string
}
const tenantCredentials = ref<TenantCredentials | null>(null)
const tenantForm = ref({ name: '', slug: '', tenant_admin_email: '' })
const cloneForm = ref({ name: '', slug: '', tenant_admin_email: '' })
const userName = computed(() => displayName.value || 'Người dùng')
const userInitials = computed(() => {
  return userName.value
    .split(' ')
    .map((part) => part[0] || '')
    .join('')
    .toUpperCase()
    .slice(0, 2)
})

const tenantMap = computed(() => {
  const metricsById = new Map(analyticsRows.value.map((row) => [row.org_id, row]))

  return organizations.value.map((org) => {
    const metrics = metricsById.get(org.id)
    return {
      ...org,
      total_orders: metrics?.total_orders ?? 0,
      total_revenue: metrics?.total_revenue ?? null,
      total_products: metrics?.total_products ?? 0,
      total_staff: metrics?.total_staff ?? org.user_count ?? 0,
      total_conversations: metrics?.total_conversations ?? 0,
      order_sync_configured: metrics?.order_sync_configured ?? false,
      last_order_sync_at: metrics?.last_order_sync_at ?? null,
    } satisfies TenantRow
  })
})

const filteredTenants = computed(() => {
  const keyword = search.value.trim().toLowerCase()
  if (!keyword) return tenantMap.value

  return tenantMap.value.filter((tenant) => {
    return tenant.name.toLowerCase().includes(keyword) || tenant.slug.toLowerCase().includes(keyword)
  })
})

const totalUsers = computed(() => tenantMap.value.reduce((sum, tenant) => sum + (tenant.user_count ?? 0), 0))
const totalConversations = computed(() => tenantMap.value.reduce((sum, tenant) => sum + tenant.total_conversations, 0))

const kpis = computed(() => [
  {
    label: 'Số khách thuê',
    value: tenantMap.value.length.toLocaleString(),
  },
  {
    label: 'Tổng người dùng',
    value: totalUsers.value.toLocaleString(),
  },
  {
    label: 'Tổng hội thoại',
    value: totalConversations.value.toLocaleString(),
  },
])

function formatCurrency(value: number): string {
  return new Intl.NumberFormat('vi-VN', {
    style: 'currency',
    currency: 'VND',
    maximumFractionDigits: 0,
  }).format(value || 0)
}

function formatDate(value: string): string {
  return new Intl.DateTimeFormat('vi-VN', {
    day: '2-digit',
    month: '2-digit',
    year: 'numeric',
  }).format(new Date(value))
}

function getErrorDetail(error: unknown, fallback: string): string {
  if (
    typeof error === 'object'
    && error !== null
    && 'response' in error
    && typeof (error as { response?: unknown }).response === 'object'
    && (error as { response?: { data?: { detail?: string } } }).response?.data?.detail
  ) {
    return (error as { response?: { data?: { detail?: string } } }).response?.data?.detail || fallback
  }
  return fallback
}

function isTenantActive(tenant: TenantRow): boolean {
  return (tenant.user_count ?? 0) > 0
}

async function loadAnalytics() {
  try {
    const response = await apiClient.get('/superadmin/analytics/orgs?period=30d')
    analyticsRows.value = response.data.organizations ?? []
  } catch {
    analyticsRows.value = []
    toast.error('Không thể tải thống kê khách thuê')
  }
}

async function loadPageData() {
  loading.value = true
  try {
    await loadUser()
    await Promise.all([
      loadOrganizations(),
      loadAnalytics(),
    ])
  } finally {
    loading.value = false
  }
}

function openCreateDialog() {
  editingTenantId.value = null
  tenantForm.value = { name: '', slug: '', tenant_admin_email: '' }
  showTenantDialog.value = true
}

function openEditDialog(tenant: TenantRow) {
  editingTenantId.value = tenant.id
  tenantForm.value = {
    name: tenant.name,
    slug: tenant.slug,
    tenant_admin_email: '',
  }
  showTenantDialog.value = true
}

function openCloneDialog(tenant: TenantRow) {
  cloningSource.value = tenant
  cloneForm.value = {
    name: `${tenant.name} - Bản sao`,
    slug: '',
    tenant_admin_email: '',
  }
  showCloneDialog.value = true
}

function openDeleteDialog(tenant: TenantRow) {
  tenantToDelete.value = tenant
  deleteError.value = ''
  deleteBlockedByStaff.value = false
  showDeleteDialog.value = true
}

async function submitTenantForm() {
  if (!tenantForm.value.name.trim() || (!editingTenantId.value && !tenantForm.value.tenant_admin_email.trim())) return
  if (!editingTenantId.value && !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(tenantForm.value.tenant_admin_email.trim())) {
    toast.error('Vui lòng nhập email khách thuê hợp lệ')
    return
  }

  savingTenant.value = true
  try {
    if (editingTenantId.value) {
      await apiClient.put(`/organizations/${editingTenantId.value}`, {
        name: tenantForm.value.name,
        slug: tenantForm.value.slug || undefined,
      })
      toast.success('Đã cập nhật khách thuê')
    } else {
      const { data } = await apiClient.post<TenantCredentials>('/organizations', {
        name: tenantForm.value.name,
        slug: tenantForm.value.slug || undefined,
        tenant_admin_email: tenantForm.value.tenant_admin_email.trim(),
      })
      tenantCredentials.value = data
      toast.success('Đã thêm khách thuê')
    }

    showTenantDialog.value = false
    tenantForm.value = { name: '', slug: '', tenant_admin_email: '' }
    editingTenantId.value = null
    await loadPageData()
  } catch (error: unknown) {
    toast.error(getErrorDetail(error, 'Không thể lưu thông tin khách thuê'))
  } finally {
    savingTenant.value = false
  }
}

async function submitCloneTenant() {
  if (!cloningSource.value || !cloneForm.value.name.trim() || !cloneForm.value.tenant_admin_email.trim()) return
  if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(cloneForm.value.tenant_admin_email.trim())) {
    toast.error('Vui lòng nhập email khách thuê hợp lệ')
    return
  }

  cloningTenant.value = true
  try {
    const { data } = await apiClient.post<TenantCredentials>(`/organizations/${cloningSource.value.id}/clone`, {
      name: cloneForm.value.name,
      slug: cloneForm.value.slug || undefined,
      tenant_admin_email: cloneForm.value.tenant_admin_email.trim(),
    })
    tenantCredentials.value = data
    toast.success('Đã nhân bản khách thuê')
    showCloneDialog.value = false
    cloneForm.value = { name: '', slug: '', tenant_admin_email: '' }
    cloningSource.value = null
    await loadPageData()
  } catch (error: unknown) {
    toast.error(getErrorDetail(error, 'Không thể nhân bản khách thuê'))
  } finally {
    cloningTenant.value = false
  }
}

async function copyTenantPassword() {
  if (!tenantCredentials.value) return
  try {
    await navigator.clipboard.writeText(tenantCredentials.value.generated_password)
    toast.success('Đã sao chép mật khẩu')
  } catch {
    toast.error('Hãy chọn và sao chép mật khẩu trong ô bên dưới')
  }
}

async function confirmDeleteTenant() {
  const tenantId = tenantToDelete.value?.id
  if (!tenantId || deletingTenant.value) return

  deletingTenant.value = true
  deleteError.value = ''
  deleteBlockedByStaff.value = false
  try {
    await apiClient.delete(`/organizations/${tenantId}`)
    if (localStorage.getItem('current_org_id') === tenantId) {
      localStorage.removeItem('current_org_id')
      await loadUser()
    }
    toast.success('Đã xóa khách thuê')
    showDeleteDialog.value = false
    tenantToDelete.value = null
    await loadPageData()
  } catch (error: unknown) {
    const detail = isAxiosError(error) ? error.response?.data?.detail : undefined
    if (detail?.code === 'active_staff') {
      deleteBlockedByStaff.value = true
      deleteError.value = detail.message
    } else {
      deleteError.value = getErrorDetail(error, 'Không thể xóa khách thuê')
    }
  } finally {
    deletingTenant.value = false
  }
}

function openTenantStaff() {
  if (tenantToDelete.value) {
    switchOrganization(tenantToDelete.value.id, '/dashboard/settings/staff')
  }
}

function accessDashboard(tenantId: string) {
  localStorage.setItem('current_org_id', tenantId)
  window.location.assign('/dashboard/conversations')
}

function logout() {
  clearUser()
  router.push('/login')
}

function confirmLogout() {
  showLogoutDialog.value = false
  logout()
}

onMounted(() => {
  loadPageData()
})
</script>

<template>
  <div class="min-h-screen bg-background font-manrope">
    <div class="mx-auto max-w-7xl space-y-8 p-6">
    <section class="flex items-center justify-end">
      <div class="flex items-center gap-3 rounded-2xl border border-border bg-card px-3 py-2 shadow-sm">
        <Avatar class="h-9 w-9 shrink-0">
          <AvatarFallback class="bg-blue-100 text-blue-700">
            {{ userInitials }}
          </AvatarFallback>
        </Avatar>

        <div class="hidden min-w-0 sm:block">
          <p class="truncate text-sm font-bold text-foreground">
            {{ userName }}
          </p>
          <p class="truncate text-xs text-muted-foreground">
            {{ currentUser?.role === 'admin' ? 'Quản trị viên' : 'Nhân viên' }}
          </p>
        </div>

        <Tooltip>
          <TooltipTrigger as-child>
            <Button
              variant="outline"
              size="icon"
              class="size-11 text-muted-foreground"
              aria-label="Đăng xuất"
              @click="showLogoutDialog = true"
            >
              <LogOut class="size-4" :stroke-width="1.5" aria-hidden="true" />
            </Button>
          </TooltipTrigger>
          <TooltipContent>Đăng xuất</TooltipContent>
        </Tooltip>
      </div>
    </section>

    <section class="flex flex-col gap-4 lg:flex-row lg:items-center lg:justify-between">
      <div>
        <h2 class="text-3xl font-bold text-foreground">Quản lý khách thuê</h2>
      </div>

      <div class="flex w-full flex-col gap-3 sm:flex-row lg:w-auto">
        <div class="relative min-w-0 flex-1 sm:min-w-80">
          <Search class="pointer-events-none absolute left-3 top-1/2 size-4 -translate-y-1/2 text-muted-foreground" :stroke-width="1.5" aria-hidden="true" />
          <Input
            v-model="search"
            class="h-10 border-border bg-card pl-9 text-sm"
            placeholder="Tìm theo tên hoặc mã đường dẫn"
          />
        </div>

        <Button
          class="h-10 bg-primary text-primary-foreground shadow-sm hover:bg-primary/90"
          @click="openCreateDialog"
        >
          <Plus class="size-4" :stroke-width="1.5" aria-hidden="true" />
          Thêm khách thuê
        </Button>
      </div>
    </section>

    <dl class="grid gap-px overflow-hidden rounded-xl border border-border bg-border sm:grid-cols-3">
      <div v-for="kpi in kpis" :key="kpi.label" class="min-w-0 bg-card px-4 py-3">
        <dt class="text-sm text-muted-foreground">{{ kpi.label }}</dt>
        <dd class="mt-1 break-words text-xl font-semibold text-foreground">{{ loading ? '—' : kpi.value }}</dd>
      </div>
    </dl>

    <section class="space-y-4">
      <div class="flex items-center justify-between gap-3">
        <div>
          <h3 class="text-xl font-bold text-foreground">Danh sách khách thuê</h3>
          <p class="text-sm text-muted-foreground">
            {{ loading ? 'Đang tải danh sách' : filteredTenants.length + ' khách thuê hiển thị' }}
          </p>
        </div>
      </div>

      <div v-if="loading" class="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
        <Card
          v-for="index in 6"
          :key="index"
          class="border-border bg-card shadow-sm"
        >
          <CardContent class="space-y-4 p-5">
            <div class="h-6 w-2/3 animate-pulse rounded bg-muted" />
            <div class="grid grid-cols-2 gap-3">
              <div class="h-20 animate-pulse rounded-xl bg-muted" />
              <div class="h-20 animate-pulse rounded-xl bg-muted" />
            </div>
            <div class="h-10 animate-pulse rounded-xl bg-muted" />
          </CardContent>
        </Card>
      </div>

      <div
        v-else-if="!filteredTenants.length"
        class="rounded-2xl border border-dashed border-slate-300 bg-card px-6 py-16 text-center shadow-sm"
      >
        <div class="mx-auto mb-4 flex size-10 items-center justify-center rounded-lg bg-muted text-muted-foreground">
          <Building2 class="size-4" :stroke-width="1.5" aria-hidden="true" />
        </div>
        <h4 class="text-lg font-bold text-foreground">Không tìm thấy khách thuê</h4>
        <p class="mt-1 text-sm text-muted-foreground">
          Hãy thử đổi từ khóa tìm kiếm hoặc thêm khách thuê.
        </p>
      </div>

      <div v-else class="space-y-2">
        <Card
          v-for="tenant in filteredTenants"
          :key="tenant.id"
          :class="[
            'grid gap-0 border-border bg-card shadow-none xl:grid-cols-[minmax(290px,1fr)_minmax(0,2fr)] xl:items-start',
            tenant.id === currentOrgId ? 'border-l-4 border-l-primary' : '',
          ]"
        >
          <CardHeader class="space-y-3 px-4 py-3">
            <div class="flex flex-col gap-2 sm:flex-row sm:items-start sm:justify-between">
              <div class="flex min-w-0 items-start gap-3">
                <div
                  class="flex size-9 shrink-0 items-center justify-center rounded-lg"
                  :class="tenant.id === currentOrgId ? 'bg-accent text-accent-foreground' : 'bg-muted text-muted-foreground'"
                >
                  <Building2 class="size-4" :stroke-width="1.5" aria-hidden="true" />
                </div>

                <div class="min-w-0">
                  <CardTitle class="truncate text-lg text-foreground">
                    {{ tenant.name }}
                  </CardTitle>
                  <p class="truncate text-sm text-muted-foreground">@{{ tenant.slug }}</p>
                  <span class="tenant-records-state mt-2" :data-tone="isTenantActive(tenant) ? 'success' : undefined">
                    {{ isTenantActive(tenant) ? 'Đang hoạt động' : 'Ngừng hoạt động' }}
                  </span>
                </div>
              </div>

              <div class="flex shrink-0 items-center gap-1 self-end sm:self-auto">
                <Tooltip>
                  <TooltipTrigger as-child>
                    <Button
                      variant="ghost"
                      size="icon"
                      class="size-11 text-muted-foreground hover:text-primary sm:size-9"
                      aria-label="Sửa thông tin khách thuê" @click="openEditDialog(tenant)"
                    >
                      <Pencil class="size-4" :stroke-width="1.5" aria-hidden="true" />
                    </Button>
                  </TooltipTrigger>
                  <TooltipContent>Sửa thông tin khách thuê</TooltipContent>
                </Tooltip>

                <Tooltip>
                  <TooltipTrigger as-child>
                    <Button
                      variant="ghost"
                      size="icon"
                      class="size-11 text-muted-foreground hover:text-primary sm:size-9"
                      aria-label="Nhân bản khách thuê" @click="openCloneDialog(tenant)"
                    >
                      <CopyPlus class="size-4" :stroke-width="1.5" aria-hidden="true" />
                    </Button>
                  </TooltipTrigger>
                  <TooltipContent>Nhân bản khách thuê</TooltipContent>
                </Tooltip>

                <Tooltip>
                  <TooltipTrigger as-child>
                    <Button
                      variant="ghost"
                      size="icon"
                      class="size-11 text-muted-foreground hover:bg-destructive/10 hover:text-destructive focus-visible:text-destructive sm:size-9"
                      :disabled="tenant.id === currentUser?.organization_id"
                      aria-label="Xóa khách thuê" @click="openDeleteDialog(tenant)"
                    >
                      <Trash2 class="size-4" :stroke-width="1.5" aria-hidden="true" />
                    </Button>
                  </TooltipTrigger>
                  <TooltipContent>
                    {{ tenant.id === currentUser?.organization_id ? 'Khách thuê có tài khoản quản trị hệ thống' : 'Xóa khách thuê' }}
                  </TooltipContent>
                </Tooltip>
              </div>
            </div>
          </CardHeader>

          <CardContent class="space-y-3 px-4 py-3">
            <div class="grid grid-cols-2 gap-2 sm:grid-cols-4">
              <div class="min-w-0 rounded-lg bg-muted px-3 py-2">
                <p class="text-xs font-medium text-muted-foreground">Người dùng</p>
                <p class="mt-1 text-base font-semibold text-foreground">{{ tenant.user_count ?? 0 }}</p>
              </div>

              <div class="min-w-0 rounded-lg bg-muted px-3 py-2">
                <p class="text-xs font-medium text-muted-foreground">Hội thoại</p>
                <p class="mt-1 text-base font-semibold text-foreground">{{ tenant.total_conversations }}</p>
              </div>

              <div class="min-w-0 rounded-lg bg-muted px-3 py-2">
                <p class="text-xs font-medium text-muted-foreground">Sản phẩm</p>
                <p class="mt-1 text-base font-semibold text-foreground">{{ tenant.total_products }}</p>
              </div>

              <div class="min-w-0 rounded-lg bg-muted px-3 py-2">
                <p class="text-xs font-medium text-muted-foreground">Doanh thu 30 ngày</p>
                <p class="mt-1 break-words text-base font-semibold text-primary">
                  {{ tenant.total_revenue === null ? '—' : formatCurrency(tenant.total_revenue) }}
                </p>
              </div>
            </div>

            <p v-if="tenant.order_sync_configured" class="text-xs text-muted-foreground">
              {{ tenant.last_order_sync_at ? 'Đơn hàng cập nhật ' + new Date(tenant.last_order_sync_at).toLocaleString('vi-VN') : 'Chưa có đơn hàng đồng bộ' }}
            </p>

            <div class="flex items-center justify-between text-xs text-muted-foreground">
              <span>Tạo ngày {{ formatDate(tenant.created_at) }}</span>
              <span>Cập nhật {{ formatDate(tenant.updated_at) }}</span>
            </div>

            <Button
              class="h-10 w-full sm:w-fit"
              variant="secondary"
              @click="accessDashboard(tenant.id)"
            >
              Mở bảng điều khiển
              <ArrowRight class="size-4" :stroke-width="1.5" aria-hidden="true" />
            </Button>
          </CardContent>
        </Card>
      </div>
    </section>

    <Dialog :open="showTenantDialog" @update:open="showTenantDialog = $event">
      <DialogContent class="max-w-md font-manrope">
        <DialogHeader>
          <DialogTitle class="text-foreground">
            {{ editingTenantId ? 'Sửa thông tin khách thuê' : 'Thêm khách thuê' }}
          </DialogTitle>
          <DialogDescription>
            Nhập tên hiển thị và mã đường dẫn.
          </DialogDescription>
        </DialogHeader>

        <div class="space-y-4 py-2">
          <div class="space-y-1.5">
            <label class="text-sm font-medium text-secondary-foreground">
              Tên khách thuê <span class="text-red-500">*</span>
            </label>
            <Input
              v-model="tenantForm.name"
              class="border-border"
              placeholder="Công ty ABC"
            />
          </div>

          <div class="space-y-1.5">
            <label class="text-sm font-medium text-secondary-foreground">Mã đường dẫn</label>
            <Input
              v-model="tenantForm.slug"
              class="border-border"
              placeholder="cong-ty-abc"
            />
          </div>
          <div v-if="!editingTenantId" class="space-y-1.5">
            <label for="tenant-admin-email" class="text-sm font-medium text-secondary-foreground">Email khách thuê <span class="text-red-500">*</span></label>
            <Input id="tenant-admin-email" v-model="tenantForm.tenant_admin_email" type="email" required placeholder="quanly@congty.vn" />
            <p class="text-sm text-muted-foreground">Hệ thống tạo mật khẩu và hiển thị một lần sau khi lưu.</p>
          </div>
        </div>

        <DialogFooter class="gap-2">
          <Button variant="outline" @click="showTenantDialog = false">Hủy</Button>
          <Button
            class="bg-primary text-primary-foreground hover:bg-primary/90"
            :disabled="savingTenant || !tenantForm.name.trim() || (!editingTenantId && !tenantForm.tenant_admin_email.trim())"
            @click="submitTenantForm"
          >
            {{ editingTenantId ? 'Lưu thay đổi' : 'Tạo khách thuê' }}
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>

    <Dialog :open="showCloneDialog" @update:open="showCloneDialog = $event">
      <DialogContent class="max-w-md font-manrope">
        <DialogHeader>
          <DialogTitle class="text-foreground">Nhân bản khách thuê</DialogTitle>
          <DialogDescription>
            Tạo khách thuê mới với ánh xạ dữ liệu của
            <span class="font-semibold text-secondary-foreground">{{ cloningSource?.name }}</span>.
            Bạn sẽ cấu hình kết nối đồng bộ riêng cho khách thuê mới.
          </DialogDescription>
        </DialogHeader>

        <div class="space-y-4 py-2">
          <div class="space-y-1.5">
            <label class="text-sm font-medium text-secondary-foreground">
              Tên khách thuê mới <span class="text-red-500">*</span>
            </label>
            <Input
              v-model="cloneForm.name"
              class="border-border"
              placeholder="Công ty ABC - Bản sao"
            />
          </div>

          <div class="space-y-1.5">
            <label class="text-sm font-medium text-secondary-foreground">Mã đường dẫn</label>
            <Input
              v-model="cloneForm.slug"
              class="border-border"
              placeholder="cong-ty-abc-ban-sao"
            />
          </div>
          <div class="space-y-1.5">
            <label for="clone-tenant-admin-email" class="text-sm font-medium text-secondary-foreground">Email khách thuê <span class="text-red-500">*</span></label>
            <Input id="clone-tenant-admin-email" v-model="cloneForm.tenant_admin_email" type="email" required placeholder="quanly@congty.vn" />
          </div>
        </div>

        <DialogFooter class="gap-2">
          <Button variant="outline" @click="showCloneDialog = false">Hủy</Button>
          <Button
            class="bg-blue-600 text-white hover:bg-blue-700"
            :disabled="cloningTenant || !cloneForm.name.trim() || !cloneForm.tenant_admin_email.trim()"
            @click="submitCloneTenant"
          >
            Nhân bản khách thuê
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>

    <Dialog :open="tenantCredentials !== null" @update:open="open => { if (!open) tenantCredentials = null }">
      <DialogContent v-if="tenantCredentials" class="max-w-md font-manrope">
        <DialogHeader>
          <DialogTitle>Tài khoản Khách thuê đã được tạo</DialogTitle>
          <DialogDescription>Mật khẩu chỉ hiển thị lần này. Hãy sao chép để bàn giao cho Khách thuê.</DialogDescription>
        </DialogHeader>
        <div class="space-y-2">
          <p class="break-all text-sm">Email đăng nhập {{ tenantCredentials.tenant_admin_email }}</p>
          <label for="created-tenant-password" class="text-sm font-medium">Mật khẩu ban đầu</label>
          <div class="flex gap-2">
            <Input id="created-tenant-password" :model-value="tenantCredentials.generated_password" readonly class="font-mono" />
            <Button variant="outline" @click="copyTenantPassword">Sao chép</Button>
          </div>
        </div>
        <DialogFooter>
          <Button @click="tenantCredentials = null">Đóng</Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>

    <Dialog :open="showDeleteDialog" @update:open="showDeleteDialog = deletingTenant || $event">
      <DialogContent class="max-w-md font-manrope">
        <DialogHeader>
          <DialogTitle class="text-foreground">Xác nhận xóa khách thuê</DialogTitle>
          <DialogDescription>
            Khách thuê
            <span class="font-semibold text-secondary-foreground">{{ tenantToDelete?.name }}</span>
            có thể được xóa sau khi vô hiệu hóa toàn bộ tài khoản nhân viên.
          </DialogDescription>
        </DialogHeader>

        <div class="rounded-xl border border-red-200 bg-red-50 p-3 text-sm text-red-700">
          Thao tác này sẽ xóa vĩnh viễn tài khoản Khách thuê, tài khoản nhân viên đã vô hiệu hóa và dữ liệu của khách thuê, gồm hội thoại, sản phẩm và đơn hàng.
        </div>

        <p v-if="deleteError" role="alert" class="text-sm text-red-700">{{ deleteError }}</p>

        <DialogFooter class="gap-2">
          <Button variant="outline" :disabled="deletingTenant" @click="showDeleteDialog = false">Hủy</Button>
          <Button v-if="deleteBlockedByStaff" @click="openTenantStaff">Mở mục Nhân viên</Button>
          <Button
            v-else
            variant="destructive"
            :disabled="deletingTenant"
            @click="confirmDeleteTenant"
          >
            Xóa khách thuê
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>

    <LogoutDialog v-model:open="showLogoutDialog" @confirm="confirmLogout" />
    </div>
  </div>
</template>
