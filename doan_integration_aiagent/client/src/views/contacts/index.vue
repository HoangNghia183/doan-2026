<template>
  <div class="tenant-records min-h-full bg-background font-manrope">
    <header class="flex flex-wrap items-center justify-between gap-3 border-b border-border bg-card px-4 py-2.5 sm:px-6">
      <h1 class="text-2xl font-semibold text-foreground">Liên hệ</h1>
      <Button type="button" variant="outline" class="min-h-11 gap-2" :disabled="loading" @click="refresh">
        <RefreshCcw class="size-4" :class="{ 'animate-spin': loading }" aria-hidden="true" />
        Làm mới
      </Button>
    </header>

    <div class="tenant-records-body">
      <section class="tenant-records-panel overflow-hidden" aria-label="Danh sách liên hệ" :aria-busy="loading">
        <div class="tenant-records-tools">
          <label class="tenant-records-field flex-[1_1_16rem] sm:max-w-md">
            Tìm liên hệ
            <span class="relative block">
              <Search class="pointer-events-none absolute left-3 top-1/2 size-4 -translate-y-1/2 text-muted-foreground" aria-hidden="true" />
              <Input v-model="searchQuery" type="search" placeholder="Tên, số điện thoại hoặc địa chỉ" class="h-11 w-full pl-9" />
            </span>
          </label>
          <div class="min-w-0">
            <p class="mb-1 text-sm font-medium">Kênh hội thoại</p>
            <div class="flex flex-wrap gap-1" role="group" aria-label="Kênh hội thoại">
              <Button
                v-for="opt in channelFilterOptions"
                :key="opt.value"
                type="button"
                :variant="channelFilter === opt.value ? 'secondary' : 'ghost'"
                :aria-pressed="channelFilter === opt.value"
                :class="{ 'border border-primary/20 bg-accent text-primary': channelFilter === opt.value }"
                @click="channelFilter = opt.value"
              >
                {{ opt.label }}
              </Button>
            </div>
          </div>
        </div>

        <div v-if="loading" class="flex items-center justify-center gap-2 px-4 py-12 text-sm text-muted-foreground" role="status">
          <Loader2 class="size-4 animate-spin" aria-hidden="true" /> Đang tải liên hệ
        </div>
        <div v-else-if="filteredContacts.length === 0" class="px-4 py-12 text-center">
          <h2 class="text-sm font-semibold">{{ searchQuery.trim() || channelFilter !== 'all' ? 'Không tìm thấy liên hệ' : 'Chưa có liên hệ' }}</h2>
          <p v-if="searchQuery.trim() || channelFilter !== 'all'" class="mt-1 text-sm text-muted-foreground">Thử đổi kênh hoặc từ khóa</p>
        </div>
        <template v-else>
          <p class="border-b border-border px-4 py-2 text-sm text-muted-foreground tabular-nums" aria-live="polite">
            {{ filteredContacts.length }} liên hệ
          </p>
          <ul class="divide-y divide-border">
            <li v-for="contact in paginatedContacts" :key="contact.id" class="grid gap-3 px-4 py-4 lg:grid-cols-[minmax(0,1.15fr)_minmax(0,1.15fr)_minmax(0,1fr)_auto] lg:items-start">
              <div class="flex min-w-0 items-start gap-3">
                <span class="grid size-9 shrink-0 place-items-center rounded-lg bg-muted text-sm font-semibold text-muted-foreground" aria-hidden="true">
                  {{ avatarLetter(contact.name) }}
                </span>
                <div class="min-w-0">
                  <h2 class="break-words text-sm font-semibold">{{ contact.name || 'Chưa có tên' }}</h2>
                  <p class="mt-1 text-xs text-muted-foreground">{{ channelLabel(contact.channel) }}</p>
                </div>
              </div>

              <div class="min-w-0 space-y-1 text-sm text-muted-foreground">
                <p v-if="contact.phone" class="break-words tabular-nums">{{ contact.phone }}</p>
                <p v-if="contact.email" class="break-all">{{ contact.email }}</p>
                <p v-if="contact.address" class="break-words">{{ contact.address }}</p>
                <p v-if="!contact.phone && !contact.email && !contact.address" class="text-xs">Chưa có thông tin liên lạc</p>
              </div>

              <div class="min-w-0 space-y-1 text-xs">
                <span class="tenant-records-state" :data-tone="contact.is_verified ? 'success' : undefined">
                  {{ contact.is_verified ? 'Đã xác nhận' : 'Chưa xác nhận' }}
                </span>
                <p class="text-muted-foreground tabular-nums">{{ formatDate(contact.created_at) }}</p>
              </div>

              <div class="flex flex-wrap items-center gap-1">
                <Button v-if="contact.conversation_id" as-child variant="ghost" class="text-primary">
                  <RouterLink :to="{ name: 'conversations', query: { conversation: contact.conversation_id } }">
                    Mở hội thoại <ArrowUpRight class="size-4" aria-hidden="true" />
                  </RouterLink>
                </Button>
                <Button type="button" variant="ghost" size="icon" aria-label="Sửa liên hệ" title="Sửa liên hệ" @click="openEdit(contact)">
                  <Pencil class="size-4" aria-hidden="true" />
                </Button>
                <Button type="button" variant="ghost" size="icon" class="text-muted-foreground hover:text-destructive" aria-label="Xóa liên hệ" title="Xóa liên hệ" @click="openDeleteDialog(contact)">
                  <Trash2 class="size-4" aria-hidden="true" />
                </Button>
              </div>
            </li>
          </ul>
        </template>

        <div v-if="!loading && totalPages > 1" class="flex flex-wrap items-center justify-between gap-2 border-t border-border px-4 py-3">
          <span class="text-sm text-muted-foreground tabular-nums">Trang {{ currentPage }} / {{ totalPages }}</span>
          <div class="flex gap-2">
            <Button variant="outline" size="sm" :disabled="currentPage <= 1" @click="currentPage--">
              <ChevronLeft class="size-4" aria-hidden="true" /> Trước
            </Button>
            <Button variant="outline" size="sm" :disabled="currentPage >= totalPages" @click="currentPage++">
              Sau <ChevronRight class="size-4" aria-hidden="true" />
            </Button>
          </div>
        </div>
      </section>
    </div>

    <!-- Edit dialog -->
    <Dialog :open="editOpen" @update:open="onEditOpenChange">
      <DialogContent
        class="sm:max-w-md p-0 gap-0 overflow-hidden rounded-xl"
      >
        <div class="bg-card px-6 pt-5 pb-4 pr-14 text-left">
          <DialogHeader class="space-y-1 text-left">
            <DialogTitle class="text-foreground text-lg font-semibold">
              Sửa liên hệ
            </DialogTitle>
            <DialogDescription class="sr-only">
              Thông tin liên lạc của người nhắn
            </DialogDescription>
          </DialogHeader>
        </div>
        <div class="bg-muted/30 px-6 py-4 space-y-3 border-y border-border">
          <div class="space-y-1.5">
            <Label for="c-name" class="text-secondary-foreground">Họ tên</Label>
            <Input id="c-name" v-model="editForm.name" placeholder="Họ và tên" class="bg-card border-border" />
          </div>
          <div class="space-y-1.5">
            <Label for="c-phone" class="text-secondary-foreground">Số điện thoại</Label>
            <Input id="c-phone" v-model="editForm.phone" placeholder="Số điện thoại" class="bg-card border-border" />
          </div>
          <div class="space-y-1.5">
            <Label for="c-addr" class="text-secondary-foreground">Địa chỉ chi tiết</Label>
            <Textarea
              id="c-addr"
              v-model="editForm.address"
              rows="3"
              placeholder="Số nhà, đường, phường..."
              class="resize-y min-h-[80px] bg-card border-border"
            />
          </div>
          <div class="space-y-1.5">
            <Label for="c-email" class="text-secondary-foreground">Email</Label>
            <Input id="c-email" v-model="editForm.email" type="email" placeholder="Email" class="bg-card border-border" />
          </div>
        </div>
        <div class="flex flex-col-reverse sm:flex-row sm:justify-end gap-2 bg-card px-6 py-4">
          <Button
            type="button"
            variant="outline"
            class="border-border"
            :disabled="editSaving"
            @click="editOpen = false"
          >
            Hủy
          </Button>
          <Button
            type="button"
            class="bg-primary hover:bg-primary/90 text-white min-w-[120px]"
            :disabled="editSaving"
            @click="saveEdit"
          >
            <Loader2 v-if="editSaving" class="h-4 w-4 mr-2 animate-spin" />
            Lưu thay đổi
          </Button>
        </div>
      </DialogContent>
    </Dialog>

    <!-- Delete confirmation dialog -->
    <Dialog :open="deleteOpen" @update:open="onDeleteOpenChange">
      <DialogContent
        class="sm:max-w-md p-0 gap-0 overflow-hidden rounded-xl"
      >
        <div class="bg-card px-6 pt-5 pb-4 pr-14 text-left">
          <DialogHeader class="space-y-1 text-left">
            <DialogTitle class="text-foreground text-lg font-semibold">
              Xóa liên hệ?
            </DialogTitle>
            <DialogDescription class="text-muted-foreground text-sm">
              Hành động này không thể hoàn tác. Liên hệ sẽ bị gỡ khỏi danh sách.
            </DialogDescription>
          </DialogHeader>
        </div>
        <div class="bg-muted/30 px-6 py-4 border-y border-border">
          <p class="text-sm text-secondary-foreground leading-relaxed">
            Bạn có chắc muốn xóa liên hệ
            <strong class="text-foreground">{{ pendingDelete?.name || 'Chưa có tên' }}</strong>
            <span v-if="pendingDelete?.phone" class="text-muted-foreground"> — {{ pendingDelete.phone }}</span>
            ?
          </p>
        </div>
        <div class="flex flex-col-reverse sm:flex-row sm:justify-end gap-2 bg-card px-6 py-4">
          <Button
            type="button"
            variant="outline"
            class="border-border"
            :disabled="deleteSaving"
            @click="deleteOpen = false"
          >
            Hủy
          </Button>
          <Button
            type="button"
            variant="destructive"
            :disabled="deleteSaving"
            @click="confirmDelete"
          >
            <Loader2 v-if="deleteSaving" class="h-4 w-4 mr-2 animate-spin" />
            Xóa liên hệ
          </Button>
        </div>
      </DialogContent>
    </Dialog>
  </div>
</template>

<script setup lang="ts">
import {
  computed,
  onMounted,
  ref,
  watch,
} from 'vue';

import {
  ArrowUpRight,
  ChevronLeft,
  ChevronRight,
  Loader2,
  Pencil,
  RefreshCcw,
  Search,
  Trash2,
} from 'lucide-vue-next';

import { Button } from '@/components/ui/button';
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Textarea } from '@/components/ui/textarea';
import apiClient from '@/services/api';
import '@/assets/tenant-records.css';

import type { ContactInfo } from '@/types/contact';

const channelFilterOptions = [
  { value: 'all', label: 'Tất cả' },
  { value: 'widget', label: 'Widget' },
  { value: 'facebook', label: 'Fanpage' },
] as const

const contacts = ref<ContactInfo[]>([])
const loading = ref(false)
const searchQuery = ref('')
const channelFilter = ref<string>('all')
const currentPage = ref(1)
const pageSize = 12

const editOpen = ref(false)
const editingId = ref<string | null>(null)
const editSaving = ref(false)
const editForm = ref({
  name: '',
  phone: '',
  address: '',
  email: '',
})

const deleteOpen = ref(false)
const pendingDelete = ref<ContactInfo | null>(null)
const deleteSaving = ref(false)

function channelLabel(ch: string | undefined): string {
  const c = (ch || 'widget').toLowerCase()
  if (c === 'facebook') return 'Fanpage'
  if (c === 'zalo_oa') return 'Zalo (lưu trữ)'
  return 'Widget'
}

function avatarLetter(name: string | undefined): string {
  if (!name?.trim()) return '?'
  const t = name.trim()
  return t.charAt(0).toUpperCase()
}

const filteredContacts = computed(() => {
  let result = contacts.value
  const q = searchQuery.value.trim().toLowerCase()
  if (q) {
    result = result.filter((c) => {
      const name = (c.name || '').toLowerCase()
      const phone = (c.phone || '').toLowerCase()
      const addr = (c.address || '').toLowerCase()
      return name.includes(q) || phone.includes(q) || addr.includes(q)
    })
  }
  return result
})

const totalPages = computed(() => Math.ceil(filteredContacts.value.length / pageSize) || 1)
const paginatedContacts = computed(() => {
  const start = (currentPage.value - 1) * pageSize
  return filteredContacts.value.slice(start, start + pageSize)
})

watch([searchQuery, channelFilter], () => {
  currentPage.value = 1
})

watch(channelFilter, () => {
  loadContacts()
})

function onEditOpenChange(v: boolean) {
  editOpen.value = v
  if (!v) editingId.value = null
}

function onDeleteOpenChange(v: boolean) {
  deleteOpen.value = v
  if (!v) pendingDelete.value = null
}

const loadContacts = async () => {
  loading.value = true
  try {
    const params: Record<string, string | number> = { page: 1, page_size: 500 }
    if (channelFilter.value !== 'all') params.channel = channelFilter.value
    const response = await apiClient.get('/contacts/', { params })
    contacts.value = response.data.contacts || []
  } catch (error) {
    console.error('Failed to load contacts:', error)
  } finally {
    loading.value = false
  }
}

function openEdit(c: ContactInfo) {
  editingId.value = c.id
  editForm.value = {
    name: c.name || '',
    phone: c.phone || '',
    address: c.address || '',
    email: c.email || '',
  }
  editOpen.value = true
}

async function saveEdit() {
  if (!editingId.value) return
  editSaving.value = true
  try {
    const response = await apiClient.patch(`/contacts/${editingId.value}`, {
      name: editForm.value.name || null,
      phone: editForm.value.phone || null,
      address: editForm.value.address || null,
      email: editForm.value.email || null,
    })
    const idx = contacts.value.findIndex((x) => x.id === editingId.value)
    if (idx !== -1) contacts.value[idx] = response.data
    editOpen.value = false
  } catch (e) {
    console.error(e)
  } finally {
    editSaving.value = false
  }
}

function openDeleteDialog(c: ContactInfo) {
  pendingDelete.value = c
  deleteOpen.value = true
}

async function confirmDelete() {
  if (!pendingDelete.value) return
  deleteSaving.value = true
  try {
    await apiClient.delete(`/contacts/${pendingDelete.value.id}`)
    contacts.value = contacts.value.filter((c) => c.id !== pendingDelete.value!.id)
    deleteOpen.value = false
    pendingDelete.value = null
  } catch (error) {
    console.error('Failed to delete contact:', error)
  } finally {
    deleteSaving.value = false
  }
}

const refresh = () => {
  loadContacts()
}

const formatDate = (dateStr: string) => {
  const date = new Date(dateStr)
  return date.toLocaleDateString('vi-VN', {
    day: '2-digit',
    month: '2-digit',
    year: 'numeric',
  })
}

onMounted(() => {
  loadContacts()
})
</script>
