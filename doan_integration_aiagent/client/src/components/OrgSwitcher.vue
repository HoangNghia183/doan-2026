<template>
  <div v-if="isAdmin" class="org-switcher">
    <!-- Dropdown trigger -->
    <DropdownMenu>
      <DropdownMenuTrigger asChild>
        <Button variant="outline" class="w-full justify-between gap-2">
          <div class="flex items-center gap-2 truncate">
            <Building2 class="h-4 w-4 shrink-0 text-muted-foreground" />
            <span class="truncate">{{ currentOrgName }}</span>
          </div>
          <ChevronDown class="h-4 w-4 shrink-0 text-muted-foreground" />
        </Button>
      </DropdownMenuTrigger>

      <DropdownMenuContent align="start" class="w-64">
        <DropdownMenuLabel>Chọn khách thuê</DropdownMenuLabel>
        <DropdownMenuSeparator />

        <!-- Organization list -->
        <DropdownMenuItem
          v-for="org in organizations"
          :key="org.id"
          class="flex items-center justify-between cursor-pointer"
          :class="{ 'bg-accent': org.id === currentOrgId }"
          @click="handleSwitch(org.id)"
        >
          <div class="flex items-center gap-2 truncate">
            <Building2 class="h-4 w-4 shrink-0" />
            <div class="truncate">
              <div class="font-medium truncate">{{ org.name }}</div>
              <div class="text-xs text-muted-foreground truncate">{{ org.slug }}</div>
            </div>
          </div>
          <Check v-if="org.id === currentOrgId" class="h-4 w-4 text-primary shrink-0" />
        </DropdownMenuItem>

        <DropdownMenuSeparator />

        <!-- Create new org button -->
        <DropdownMenuItem
          class="flex items-center gap-2 cursor-pointer text-primary"
          @click="showCreateModal = true"
        >
          <Plus class="h-4 w-4" />
          <span>Thêm khách thuê</span>
        </DropdownMenuItem>

        <!-- Clone current org -->
        <DropdownMenuItem
          v-if="currentOrgId"
          class="flex items-center gap-2 cursor-pointer text-indigo-600"
          @click="showCloneModal = true"
        >
          <Copy class="h-4 w-4" />
          <span>Nhân bản tổ chức hiện tại</span>
        </DropdownMenuItem>
      </DropdownMenuContent>
    </DropdownMenu>

    <!-- Create Organization Modal -->
    <Modal
      v-model="showCreateModal"
      title="Thêm khách thuê"
      confirm-text="Tạo"
      :confirm-disabled="!createForm.name"
      @confirm="handleCreate"
    >
      <div class="space-y-4">
        <div>
          <label class="block text-sm font-medium text-secondary-foreground mb-1">Tên khách thuê *</label>
          <input
            v-model="createForm.name"
            type="text"
            class="w-full rounded-lg border border-gray-300 px-3 py-2 text-sm focus:border-primary focus:outline-none focus:ring-2 focus:ring-primary/20"
            placeholder="Shop Thời Trang ABC"
          />
        </div>

        <div>
          <label class="block text-sm font-medium text-secondary-foreground mb-1">Mã đường dẫn</label>
          <input
            v-model="createForm.slug"
            type="text"
            class="w-full rounded-lg border border-gray-300 px-3 py-2 text-sm focus:border-primary focus:outline-none focus:ring-2 focus:ring-primary/20"
            placeholder="shop-thoi-trang-abc"
          />
          <p class="mt-1 text-xs text-muted-foreground">
            Dùng cho widget:
            <code class="bg-muted px-1 rounded"
              >&lt;script data-bot-id="{{ createForm.slug || 'auto-generated' }}"&gt;</code
            >
          </p>
        </div>
      </div>
    </Modal>

    <!-- Clone Organization Modal -->
    <Modal
      v-model="showCloneModal"
      title="Nhân bản tổ chức"
      confirm-text="Nhân bản"
      :confirm-disabled="!cloneForm.name || cloning"
      @confirm="handleClone"
    >
      <div class="space-y-4">
        <p class="text-sm text-muted-foreground">
          Tạo một tổ chức mới với cùng cấu hình sync nhưng settings trống (kế thừa GlobalConfig).
        </p>
        <div>
          <label class="block text-sm font-medium text-secondary-foreground mb-1">Tên tổ chức mới *</label>
          <input
            v-model="cloneForm.name"
            type="text"
            class="w-full rounded-lg border border-gray-300 px-3 py-2 text-sm focus:border-primary focus:outline-none focus:ring-2 focus:ring-primary/20"
            placeholder="Shop ABC - Chi nhánh 2"
          />
        </div>
        <div>
          <label class="block text-sm font-medium text-secondary-foreground mb-1">Mã đường dẫn (tùy chọn)</label>
          <input
            v-model="cloneForm.slug"
            type="text"
            class="w-full rounded-lg border border-gray-300 px-3 py-2 text-sm focus:border-primary focus:outline-none focus:ring-2 focus:ring-primary/20"
            placeholder="shop-abc-cn2"
          />
        </div>
      </div>
    </Modal>
  </div>
</template>

<script setup lang="ts">
import {
  computed,
  onMounted,
  ref,
} from 'vue';

import {
  Building2,
  Check,
  ChevronDown,
  Copy,
  Plus,
} from 'lucide-vue-next';
import { toast } from 'vue-sonner';

import Modal from '@/components/Modal.vue';
import { Button } from '@/components/ui/button';
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuLabel,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from '@/components/ui/dropdown-menu';
import { useAuth } from '@/composables/useAuth';
import apiClient from '@/services/api';

const {
  isAdmin,
  organizations,
  currentOrgId,
  currentOrganization,
  loadOrganizations,
  switchOrganization,
} = useAuth()

// State
const showCreateModal = ref(false)
const createForm = ref({ name: '', slug: '' })
const showCloneModal = ref(false)
const cloneForm = ref({ name: '', slug: '' })
const cloning = ref(false)

// Computed
const currentOrgName = computed(() => {
  return currentOrganization.value?.name || 'Chọn khách thuê'
})

// Methods
const handleSwitch = (orgId: string) => {
  if (orgId === currentOrgId.value) return
  switchOrganization(orgId)
}

const handleCreate = async () => {
  if (!createForm.value.name) return

  try {
    const response = await apiClient.post('/organizations', {
      name: createForm.value.name,
      slug: createForm.value.slug || undefined,
    })

    toast.success(`Đã tạo organization "${response.data.name}"`)
    showCreateModal.value = false
    createForm.value = { name: '', slug: '' }

    // Reload organizations and switch to new one
    await loadOrganizations()
    switchOrganization(response.data.id)
  } catch (error: any) {
    console.error('Failed to create organization:', error)
    toast.error(error.response?.data?.detail || 'Lỗi khi tạo organization')
  }
}

const handleClone = async () => {
  if (!cloneForm.value.name || !currentOrgId.value) return
  cloning.value = true
  try {
    const response = await apiClient.post(`/organizations/${currentOrgId.value}/clone`, {
      name: cloneForm.value.name,
      slug: cloneForm.value.slug || undefined,
    })
    toast.success(`Đã nhân bản thành "${response.data.name}"`)
    showCloneModal.value = false
    cloneForm.value = { name: '', slug: '' }
    await loadOrganizations()
    switchOrganization(response.data.id)
  } catch (error: any) {
    toast.error(error.response?.data?.detail || 'Lỗi khi nhân bản organization')
  } finally {
    cloning.value = false
  }
}

// Load organizations on mount
onMounted(async () => {
  if (isAdmin.value) {
    await loadOrganizations()
  }
})
</script>

<style scoped>
.org-switcher {
  width: 100%;
}
</style>
