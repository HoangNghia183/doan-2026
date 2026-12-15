<script setup lang="ts">
import { History, CheckCircle2, XCircle, Loader2, RefreshCw, Clock, Filter } from 'lucide-vue-next';
import {
  AppCard,
  AppIconWrapper,
  AppButton,
  AppTable,
  AppTableHeader,
  AppTableHeadCell,
  AppTableBody,
  AppTableRow,
  AppTableCell,
} from '@/components/base';

export interface SyncHistoryItem {
  id: string
  created_at: string
  level: string
  created: number
  updated: number
  deactivated?: number
  errors: number
  triggered_by: string
}

defineProps<{
  history: SyncHistoryItem[]
  isLoading: boolean
  statusFilter: string
}>();

const emit = defineEmits<{
  filter: [status: string]
  refresh: []
}>();

function formatDate(dateStr: string): string {
  try {
    return new Date(dateStr).toLocaleString('vi-VN', {
      dateStyle: 'short',
      timeStyle: 'medium',
    });
  } catch {
    return dateStr;
  }
}

function getSourceLabel(triggeredBy: string): string {
  switch (triggeredBy) {
    case 'manual': return 'Thủ công';
    case 'webhook': return 'Webhook';
    default: return 'Tự động';
  }
}
</script>

<template>
  <AppCard>
    <!-- Header -->
    <div class="flex items-center justify-between mb-5 flex-wrap gap-3">
      <div class="flex items-center gap-3">
        <AppIconWrapper color="slate" size="md" rounded="lg">
          <History class="w-4 h-4" />
        </AppIconWrapper>
        <div>
          <h3 class="text-base font-semibold text-foreground font-manrope">Lịch sử đồng bộ gần đây</h3>
          <p class="text-xs text-muted-foreground">50 lần đồng bộ gần nhất</p>
        </div>
      </div>

      <div class="flex items-center gap-2">
        <!-- Status filter pills -->
        <div class="flex items-center gap-1 p-0.5 bg-background rounded-lg border border-border">
          <button
            class="px-2.5 py-1 text-xs font-medium rounded-md transition-colors duration-150"
            :class="statusFilter === '' ? 'bg-card text-foreground shadow-sm' : 'text-muted-foreground hover:text-secondary-foreground'"
            @click="emit('filter', '')"
          >
            Tất cả
          </button>
          <button
            class="px-2.5 py-1 text-xs font-medium rounded-md transition-colors duration-150"
            :class="statusFilter === 'success' ? 'bg-card text-emerald-700 shadow-sm' : 'text-muted-foreground hover:text-secondary-foreground'"
            @click="emit('filter', 'success')"
          >
            Thành công
          </button>
          <button
            class="px-2.5 py-1 text-xs font-medium rounded-md transition-colors duration-150"
            :class="statusFilter === 'error' ? 'bg-card text-red-700 shadow-sm' : 'text-muted-foreground hover:text-secondary-foreground'"
            @click="emit('filter', 'error')"
          >
            Lỗi
          </button>
        </div>

        <AppButton
          variant="icon"
          size="sm"
          :disabled="isLoading"
          @click="emit('refresh')"
        >
          <Loader2 v-if="isLoading" class="w-4 h-4 animate-spin" />
          <RefreshCw v-else class="w-4 h-4" />
        </AppButton>
      </div>
    </div>

    <!-- Loading -->
    <div v-if="isLoading" class="flex justify-center py-12">
      <Loader2 class="w-6 h-6 animate-spin text-slate-300" />
    </div>

    <!-- Empty -->
    <div v-else-if="history.length === 0" class="text-center py-12 text-muted-foreground">
      <Clock class="w-10 h-10 mx-auto mb-3 opacity-30" />
      <p class="text-sm">Chưa có lịch sử đồng bộ</p>
    </div>

    <!-- Table -->
    <div v-else class="overflow-auto max-h-[400px] rounded-lg border border-border">
      <AppTable>
        <AppTableHeader>
          <tr>
            <AppTableHeadCell>Thời gian</AppTableHeadCell>
            <AppTableHeadCell>Trạng thái</AppTableHeadCell>
            <AppTableHeadCell class="text-center">Mới</AppTableHeadCell>
            <AppTableHeadCell class="text-center">Cập nhật</AppTableHeadCell>
            <AppTableHeadCell class="text-center">Lỗi</AppTableHeadCell>
            <AppTableHeadCell>Nguồn</AppTableHeadCell>
          </tr>
        </AppTableHeader>
        <AppTableBody>
          <AppTableRow v-for="item in history" :key="item.id">
            <AppTableCell class="whitespace-nowrap text-muted-foreground text-xs">
              {{ formatDate(item.created_at) }}
            </AppTableCell>
            <AppTableCell>
              <span
                class="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-[11px] font-semibold"
                :class="item.level === 'success'
                  ? 'bg-emerald-50 text-emerald-700 border border-emerald-100'
                  : 'bg-red-50 text-red-700 border border-red-100'"
              >
                <CheckCircle2 v-if="item.level === 'success'" class="w-3 h-3" />
                <XCircle v-else class="w-3 h-3" />
                {{ item.level === 'success' ? 'SUCCESS' : 'ERROR' }}
              </span>
            </AppTableCell>
            <AppTableCell class="text-center">
              <span class="text-emerald-600 font-semibold text-xs">+{{ item.created }}</span>
            </AppTableCell>
            <AppTableCell class="text-center">
              <span class="text-blue-600 font-semibold text-xs">↑{{ item.updated }}</span>
            </AppTableCell>
            <AppTableCell class="text-center">
              <span
                :class="item.errors > 0 ? 'text-red-600 font-semibold' : 'text-muted-foreground'"
                class="text-xs"
              >
                {{ item.errors }}
              </span>
            </AppTableCell>
            <AppTableCell>
              <span
                class="inline-flex items-center px-2 py-0.5 rounded-full text-[11px] font-medium border"
                :class="item.triggered_by === 'manual'
                  ? 'bg-background text-muted-foreground border-border'
                  : item.triggered_by === 'webhook'
                    ? 'bg-amber-50 text-amber-700 border-amber-100'
                    : 'bg-blue-50 text-blue-700 border-blue-100'"
              >
                {{ getSourceLabel(item.triggered_by) }}
              </span>
            </AppTableCell>
          </AppTableRow>
        </AppTableBody>
      </AppTable>
    </div>
  </AppCard>
</template>
