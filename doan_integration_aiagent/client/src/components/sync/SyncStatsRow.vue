<script setup lang="ts">
import { computed } from 'vue'

const props = withDefaults(defineProps<{
  syncStats: {
    days: number
    trend?: { created: number; updated: number }[]
    summary: {
      total_syncs: number
      error_rate_pct: number
      avg_products_per_run?: number
      sync_failed?: boolean
    }
  } | null
  lastSyncStatus: string | null
  wsConnected: boolean
  itemKind?: 'products' | 'orders'
}>(), { itemKind: 'products' })

const format = new Intl.NumberFormat('vi-VN', { maximumFractionDigits: 1 })
const total = computed(() => props.syncStats?.summary.total_syncs ?? null)
const successRate = computed(() => total.value && props.syncStats
  ? format.format(100 - props.syncStats.summary.error_rate_pct) + '%'
  : '—')
const average = computed(() => {
  if (!total.value || !props.syncStats) return '—'
  if (props.itemKind === 'orders') {
    const changes = props.syncStats.trend?.reduce((sum, day) => sum + day.created + day.updated, 0)
    return changes === undefined ? '—' : format.format(changes / total.value)
  }
  const products = props.syncStats.summary.avg_products_per_run
  return products === undefined ? '—' : format.format(products)
})
const status = computed(() => {
  if (props.syncStats?.summary.sync_failed) return 'Đồng bộ bị tạm dừng'
  switch (props.lastSyncStatus) {
    case 'success': return 'Thành công'
    case 'warning': return 'Có cảnh báo'
    case 'failed':
    case 'error': return 'Có lỗi'
    default: return total.value ? 'Chưa rõ trạng thái' : 'Chưa có kết quả'
  }
})
</script>

<template>
  <section class="space-y-2" aria-label="Thống kê đồng bộ">
    <p class="text-xs text-muted-foreground">{{ syncStats ? 'Trong ' + syncStats.days + ' ngày qua' : 'Thống kê đồng bộ chưa khả dụng' }}</p>
    <dl class="grid grid-cols-2 gap-px overflow-hidden rounded-xl border border-border bg-border lg:grid-cols-4">
      <div class="min-w-0 bg-card px-3 py-3 sm:px-4">
        <dt class="text-xs text-muted-foreground">Lượt đồng bộ</dt>
        <dd class="mt-1 text-xl font-semibold">{{ total === null ? '—' : format.format(total) }}</dd>
      </div>
      <div class="min-w-0 bg-card px-3 py-3 sm:px-4">
        <dt class="text-xs text-muted-foreground">Tỷ lệ thành công</dt>
        <dd class="mt-1 text-xl font-semibold">{{ successRate }}</dd>
      </div>
      <div class="min-w-0 bg-card px-3 py-3 sm:px-4">
        <dt class="text-xs text-muted-foreground">{{ itemKind === 'orders' ? 'Đơn thêm hoặc cập nhật mỗi lượt' : 'Sản phẩm trung bình mỗi lượt' }}</dt>
        <dd class="mt-1 text-xl font-semibold">{{ average }}</dd>
      </div>
      <div class="min-w-0 bg-card px-3 py-3 sm:px-4">
        <dt class="text-xs text-muted-foreground">Lượt đồng bộ gần nhất</dt>
        <dd class="mt-1 text-sm font-semibold">{{ status }}</dd>
        <p class="mt-1 text-xs text-muted-foreground">{{ wsConnected ? 'Đang nhận cập nhật trực tiếp' : 'Cập nhật trực tiếp chưa kết nối' }}</p>
      </div>
    </dl>
  </section>
</template>
