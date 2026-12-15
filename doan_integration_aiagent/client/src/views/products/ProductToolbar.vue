<script setup lang="ts">
import { LayoutGrid, LayoutList, RefreshCw, Search, X } from 'lucide-vue-next'
import { AppButton } from '@/components/base'

defineProps<{
  searchQuery: string
  statusFilter: string
  viewMode: 'table' | 'grid'
  searching: boolean
  syncing: boolean
}>()

const emit = defineEmits<{
  'update:searchQuery': [v: string]
  'update:statusFilter': [v: string]
  'update:viewMode': [v: 'table' | 'grid']
  'search': []
  'sync': []
}>()
</script>

<template>
  <div class="tenant-records-tools">
    <form class="flex min-w-0 flex-[1_1_18rem] items-end gap-2" @submit.prevent="emit('search')">
      <label class="tenant-records-field flex-1">
        Tìm sản phẩm
        <span class="relative">
          <Search class="pointer-events-none absolute left-3 top-3.5 size-4 text-muted-foreground" aria-hidden="true" />
          <input :value="searchQuery" type="search" placeholder="Tên, mã SKU hoặc mô tả" autocomplete="off"
            class="tenant-records-control tenant-records-search"
            @input="emit('update:searchQuery', ($event.target as HTMLInputElement).value)" />
          <button v-if="searchQuery" type="button" class="absolute inset-y-0 right-0 grid w-10 place-items-center rounded-r-lg text-muted-foreground hover:bg-muted"
            aria-label="Xóa ô tìm kiếm" @click="emit('update:searchQuery', '')">
            <X class="size-4" aria-hidden="true" />
          </button>
        </span>
      </label>
      <AppButton type="submit" variant="secondary" class="min-h-11" :loading="searching" :disabled="!searchQuery.trim()">Tìm</AppButton>
    </form>
    <label class="tenant-records-field min-w-32">
      Trạng thái
      <select :value="statusFilter" class="tenant-records-control" @change="emit('update:statusFilter', ($event.target as HTMLSelectElement).value)">
        <option value="all">Tất cả</option>
        <option value="active">Đang bán</option>
        <option value="inactive">Ngừng bán</option>
      </select>
    </label>
    <div class="flex rounded-lg border border-border" role="group" aria-label="Kiểu hiển thị">
      <button v-for="mode in (['table', 'grid'] as const)" :key="mode" type="button"
        :aria-pressed="viewMode === mode" :aria-label="mode === 'table' ? 'Dạng bảng' : 'Dạng lưới'"
        class="grid size-11 place-items-center rounded-md hover:bg-muted"
        :class="viewMode === mode ? 'bg-accent text-primary' : 'text-muted-foreground'" @click="emit('update:viewMode', mode)">
        <component :is="mode === 'table' ? LayoutList : LayoutGrid" class="size-4" aria-hidden="true" />
      </button>
    </div>
    <div class="flex flex-wrap items-center gap-2 lg:ml-auto" role="group" aria-label="Thao tác danh sách sản phẩm">
      <AppButton variant="secondary" size="sm" class="min-h-11" :loading="syncing" @click="emit('sync')">
        <RefreshCw v-if="!syncing" class="size-4" aria-hidden="true" />{{ syncing ? 'Đang đồng bộ' : 'Đồng bộ' }}
      </AppButton>
      <slot name="actions" />
    </div>
  </div>
</template>
