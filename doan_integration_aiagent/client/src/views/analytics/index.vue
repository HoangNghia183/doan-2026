<template>
  <div class="h-full min-w-0 overflow-auto bg-background font-manrope" :aria-busy="loading">
    <!-- Header -->
    <div class="border-b border-border bg-card px-4 py-4 sm:px-6">
      <div class="mx-auto flex max-w-screen-2xl flex-wrap items-center justify-between gap-4">
        <div class="min-w-0">
          <h1 class="text-2xl font-semibold text-foreground">Phân tích</h1>
          <p v-if="periodLabel" class="mt-1 text-sm text-muted-foreground tabular-nums">{{ periodLabel }}<span v-if="reportTimezone"> · {{ reportTimezone }}</span></p>
        </div>
        <div class="flex flex-wrap items-center gap-2">
          <Select v-model="selectedDaysStr">
            <SelectTrigger class="h-11 w-36 shadow-none" aria-label="Khoảng thời gian phân tích">
              <SelectValue />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value="7">7 ngày qua</SelectItem>
              <SelectItem value="14">14 ngày qua</SelectItem>
              <SelectItem value="30">30 ngày qua</SelectItem>
              <SelectItem value="60">60 ngày qua</SelectItem>
              <SelectItem value="90">90 ngày qua</SelectItem>
            </SelectContent>
          </Select>
          <AppButton variant="secondary" class="min-h-11" :loading="loading" @click="loadDashboard">
            <RefreshCw v-if="!loading" class="size-4" aria-hidden="true" />
            Làm mới
          </AppButton>
        </div>
      </div>
    </div>

    <div v-if="loading" class="flex h-96 items-center justify-center">
      <div class="flex items-center gap-3 text-muted-foreground">
        <svg class="h-6 w-6 animate-spin" fill="none" viewBox="0 0 24 24">
          <circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4"></circle>
          <path class="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
        </svg>
        Đang tải phân tích...
      </div>
    </div>

    <div v-else-if="loadError" role="alert" class="p-6 text-sm text-destructive">
      Không tải được dữ liệu phân tích. Hãy thử bấm Làm mới.
    </div>
    <div v-else class="mx-auto max-w-screen-2xl space-y-6 p-4 sm:p-6">
      <section aria-labelledby="analytics-overview-title" class="analytics-overview">
        <h2 id="analytics-overview-title" class="sr-only">Tổng quan theo kỳ</h2>
        <dl class="analytics-metrics">
          <div v-for="metric in metrics" :key="metric.label"
            class="grid min-w-0 grid-rows-[2.5rem_auto_1fr] gap-2 rounded-xl border border-border bg-card px-3 py-4 sm:px-4"
            data-metric>
            <dt class="grid min-w-0 grid-cols-[minmax(0,1fr)_1.25rem] items-start gap-1.5 text-sm font-medium leading-5 text-muted-foreground">
              <span>{{ metric.label }}</span>
              <component :is="metric.icon" class="size-5 text-primary" aria-hidden="true" />
            </dt>
            <dd class="flex min-w-0 flex-wrap items-baseline gap-x-1.5 font-semibold leading-8 tabular-nums text-foreground">
              <span class="break-all text-2xl sm:text-[1.75rem]">{{ metric.value }}</span>
              <span v-if="metric.unit" class="text-sm font-medium leading-5 text-muted-foreground">{{ metric.unit }}</span>
            </dd>
            <dd class="space-y-0.5 text-xs leading-4.5 text-muted-foreground tabular-nums">
              <p v-for="line in metric.details" :key="line">{{ line }}</p>
            </dd>
          </div>
        </dl>
      </section>

      <!-- Trends Chart -->
      <section aria-labelledby="analytics-trends-title" class="rounded-xl border border-border bg-card p-4 sm:p-6">
        <header class="mb-4">
          <h2 id="analytics-trends-title" class="text-lg font-semibold text-foreground">Xu hướng hội thoại</h2>
          <p class="mt-1 text-sm text-muted-foreground">{{ count(overview.total_conversations) }} hội thoại mới trong kỳ</p>
        </header>
        <p v-if="!overview.total_conversations" class="rounded-lg bg-muted px-4 py-8 text-center text-sm text-muted-foreground">Chưa có hội thoại mới trong kỳ đã chọn.</p>
        <div v-else aria-hidden="true" class="grid grid-cols-[2.75rem_minmax(0,1fr)] tabular-nums">
          <div class="relative h-44 text-right text-xs text-muted-foreground sm:h-52">
            <span v-for="tick in chartTicks" :key="tick" class="absolute right-2 translate-y-1/2"
              :style="{ bottom: getBarHeight(tick) + '%' }">{{ count(tick) }}</span>
          </div>
          <div class="relative flex h-44 items-end gap-px sm:h-52">
            <span v-for="tick in chartTicks" :key="tick" class="pointer-events-none absolute inset-x-0 border-t border-border"
              :style="{ bottom: getBarHeight(tick) + '%' }"></span>
            <div
              v-for="trend in trends"
              :key="trend.date"
              class="relative h-full min-w-0 flex-1"
              :title="formatDate(trend.date) + ': ' + trend.total + ' hội thoại'"
              aria-hidden="true"
            >
              <div class="flex h-full flex-col-reverse">
                <div
                  class="w-full rounded-t bg-chart-1 transition-colors hover:bg-chart-2"
                  :style="{ height: getBarHeight(trend.total) + '%', minHeight: trend.total > 0 ? '4px' : '0' }"
                ></div>
              </div>

            </div>
          </div>

          <div class="col-start-2 mt-2 flex justify-between gap-2 text-xs text-muted-foreground">
            <span v-for="(date, index) in chartDates" :key="date" class="whitespace-nowrap"
              :class="{ 'hidden sm:inline': index % 2 === 1 && index !== chartDates.length - 1 }">{{ formatDateShort(date) }}</span>
          </div>
        </div>
        <details class="mt-4 border-t border-border pt-3">
          <summary class="cursor-pointer text-sm font-medium text-primary">Xem bảng dữ liệu theo ngày</summary>
          <div class="mt-3 overflow-x-auto">
            <table class="w-full min-w-[460px] text-left text-sm">
              <thead><tr class="border-b border-border">
                <th scope="col" class="p-2">Ngày</th><th scope="col" class="p-2 text-right">Hội thoại mới</th>
                <th scope="col" class="p-2 text-right">AI trả lời</th><th scope="col" class="p-2 text-right">Nhân viên trả lời</th>
                <th scope="col" class="p-2 text-right">Đã xử lý</th>
              </tr></thead>
              <tbody><tr v-for="day in trends" :key="day.date" class="border-b border-border">
                <th scope="row" class="p-2 font-normal">{{ formatDate(day.date) }}</th>
                <td class="p-2 text-right">{{ day.total }}</td><td class="p-2 text-right">{{ day.ai_handled }}</td>
                <td class="p-2 text-right">{{ day.staff_handled }}</td><td class="p-2 text-right">{{ day.resolved }}</td>
              </tr></tbody>
            </table>
          </div>
        </details>
      </section>

      <AiQualityTable :current="scopeTiming" :previous="previousScopeTiming" :quality="quality"
        :previous-quality="previousQuality" :days="selectedDays" :reply-count="qualityReplyCount"
        :previous-reply-count="previousQualityReplyCount" :quality-window="qualityWindow"
        :release-at="qualityReleaseAt" :quality-from="qualityFrom" :timezone="reportTimezone"
        @update:quality-window="qualityWindow = $event" @saved="loadDashboard" />

      <!-- AI Performance & Costs -->
      <div class="grid grid-cols-1 gap-4 xl:grid-cols-2">
        <!-- AI Performance -->
        <div class="min-w-0 rounded-xl border border-border bg-card p-4 sm:p-6">
          <h2 class="mb-4 text-lg font-semibold text-foreground">Hiệu suất AI</h2>

          <div class="mb-6 grid grid-cols-2 gap-4">
            <div class="rounded-lg bg-muted p-4">
              <p class="text-sm text-primary">Độ tin cậy trung bình</p>
              <p class="mt-1 text-2xl font-semibold tabular-nums text-foreground">
                {{ aiPerformance.avg_confidence != null ? (aiPerformance.avg_confidence * 100).toFixed(1) + '%' : '—' }}
              </p>
            </div>
            <div class="rounded-lg bg-muted p-4">
              <p class="text-sm text-primary">Đơn hàng do chatbot tạo</p>
              <p class="mt-1 text-2xl font-semibold tabular-nums text-foreground">{{ count(overview.chatbot_orders) }}</p>
              <p class="mt-1 text-xs text-muted-foreground">Đơn đã được tạo trong kỳ</p>
            </div>
          </div>

          <div class="space-y-3">
            <h3 class="text-sm font-medium text-secondary-foreground">Phân bố độ tin cậy</h3>

            <div class="space-y-2">
              <div class="flex items-center justify-between">
                <span class="text-sm text-muted-foreground">Cao (&gt;80%)</span>
                <span class="font-semibold text-primary">{{ aiPerformance.high_confidence_count.toLocaleString() }}</span>
              </div>
              <div class="h-2 rounded-full bg-muted">
                <div
                  class="h-2 rounded-full bg-chart-1"
                  :style="{ width: getConfidenceWidth('high') + '%' }"
                ></div>
              </div>
            </div>

            <div class="space-y-2">
              <div class="flex items-center justify-between">
                <span class="text-sm text-muted-foreground">Trung bình (50–80%)</span>
                <span class="font-semibold text-yellow-600">{{ aiPerformance.medium_confidence_count.toLocaleString() }}</span>
              </div>
              <div class="h-2 rounded-full bg-muted">
                <div
                  class="h-2 rounded-full bg-chart-2"
                  :style="{ width: getConfidenceWidth('medium') + '%' }"
                ></div>
              </div>
            </div>

            <div class="space-y-2">
              <div class="flex items-center justify-between">
                <span class="text-sm text-muted-foreground">Thấp (&lt;50%)</span>
                <span class="font-semibold text-red-600">{{ aiPerformance.low_confidence_count.toLocaleString() }}</span>
              </div>
              <div class="h-2 rounded-full bg-muted">
                <div
                  class="h-2 rounded-full bg-chart-4"
                  :style="{ width: getConfidenceWidth('low') + '%' }"
                ></div>
              </div>
            </div>
          </div>

          <div class="mt-5 flex items-center justify-between gap-3 border-t border-border pt-4 tabular-nums">
            <div>
              <p class="text-sm text-muted-foreground">Chuyển nhân viên</p>
              <p class="text-xl font-semibold text-foreground">{{ count(aiPerformance.escalations) }}</p>
            </div>
            <p class="text-sm text-muted-foreground">
              {{ overview.escalation_rate != null ? percent.format(overview.escalation_rate / 100) : '—' }}
            </p>
          </div>
        </div>

        <!-- Cost Analytics -->
        <div class="min-w-0 rounded-xl border border-border bg-card p-4 sm:p-6">
          <h2 class="mb-4 text-lg font-semibold text-foreground">Chi phí API</h2>

          <div class="mb-6 grid grid-cols-1 gap-2 sm:grid-cols-3">
            <div class="rounded-lg bg-muted p-4">
              <p class="text-sm text-primary">Tổng chi phí</p>
              <p class="mt-1 break-all text-xl font-semibold tabular-nums text-foreground">{{ costAnalytics.has_recorded_cost ? '$' + costAnalytics.total_cost_usd.toFixed(4) : '—' }}</p>
            </div>
            <div class="rounded-lg bg-muted p-4">
              <p class="text-sm text-primary">Tổng token</p>
              <p class="mt-1 break-all text-xl font-semibold tabular-nums text-foreground">{{ formatNumber(costAnalytics.total_tokens) }}</p>
            </div>
            <div class="rounded-lg bg-muted p-4">
              <p class="text-sm text-primary">TB / hội thoại</p>
              <p class="mt-1 break-all text-xl font-semibold tabular-nums text-foreground">
                {{ costAnalytics.avg_cost_per_conversation != null ? '$' + costAnalytics.avg_cost_per_conversation.toFixed(4) : '—' }}
              </p>
            </div>
          </div>

          <p class="mb-3 text-xs text-muted-foreground">
            {{ costAnalytics.total_requests.toLocaleString() }} lượt gọi được ghi nhận trong kỳ.
            <span v-if="!costAnalytics.has_recorded_cost">Chưa có số tiền ghi nhận.</span>
          </p>
          <h3 class="mb-3 text-sm font-medium text-secondary-foreground">Mức sử dụng theo mô hình</h3>
          <div class="space-y-2">
            <div
              v-for="(data, model) in costAnalytics.cost_by_model"
              :key="model"
              class="flex flex-wrap items-center justify-between gap-2 border-b border-border py-3 last:border-b-0"
            >
              <div class="min-w-0">
                <p class="break-all text-sm font-medium text-foreground">{{ model }}</p>
                <span class="text-sm text-muted-foreground">{{ data.count.toLocaleString() }} lượt gọi</span>
              </div>
              <div class="text-right tabular-nums">
                <p class="font-semibold text-foreground">{{ data.cost_usd > 0 ? '$' + data.cost_usd.toFixed(4) : '—' }}</p>
                <p class="text-xs text-muted-foreground">{{ formatNumber(data.tokens) }} tokens</p>
              </div>
            </div>
            <div v-if="Object.keys(costAnalytics.cost_by_model).length === 0" class="py-4 text-center text-muted-foreground">
              Chưa có dữ liệu sử dụng API trong kỳ
            </div>
          </div>
        </div>
      </div>

      <!-- Channels & Staff Performance -->
      <div class="grid grid-cols-1 gap-4 xl:grid-cols-2">
        <!-- Channels -->
        <div class="min-w-0 rounded-xl border border-border bg-card p-4 sm:p-6">
          <h2 class="mb-4 text-lg font-semibold text-foreground">Kênh</h2>

          <div v-if="channels.length === 0" class="py-8 text-center text-muted-foreground">
            Chưa có dữ liệu kênh
          </div>
          <div v-else class="divide-y">
            <div
              v-for="channel in channels"
              :key="channel.channel"
              class="flex items-center justify-between gap-3 py-3"
            >
              <div class="flex min-w-0 items-center gap-3">
                <div class="shrink-0 text-primary">
                  <svg class="h-5 w-5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                    <path v-if="channel.channel === 'widget'" stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M8 12h.01M12 12h.01M16 12h.01M21 12c0 4.418-4.03 8-9 8a9.863 9.863 0 01-4.255-.949L3 20l1.395-3.72C3.512 15.042 3 13.574 3 12c0-4.418 4.03-8 9-8s9 3.582 9 8z" />
                    <path v-else-if="channel.channel === 'api'" stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M10 20l4-16m4 4l4 4-4 4M6 16l-4-4 4-4" />
                    <path v-else stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M13.828 10.172a4 4 0 00-5.656 0l-4 4a4 4 0 105.656 5.656l1.102-1.101m-.758-4.899a4 4 0 005.656 0l4-4a4 4 0 00-5.656-5.656l-1.1 1.1" />
                  </svg>
                </div>
                <div>
                  <p class="break-words font-medium text-foreground">{{ formatChannelLabel(channel.channel) }}</p>
                  <p class="text-sm text-muted-foreground">{{ count(channel.messages) }} tin nhắn</p>
                </div>
              </div>
              <div class="shrink-0 text-right tabular-nums">
                <p class="text-xl font-semibold text-foreground">{{ count(channel.conversations) }}</p>
                <p class="text-xs text-muted-foreground">hội thoại mới</p>
              </div>
            </div>
          </div>
        </div>

        <!-- Staff Performance -->
        <div class="min-w-0 rounded-xl border border-border bg-card p-4 sm:p-6">
          <h2 class="mb-4 text-lg font-semibold text-foreground">Nhân viên xử lý nhiều nhất</h2>
          <p v-if="overview.unattributed_staff_messages > 0" class="mb-3 text-xs text-muted-foreground">
            {{ overview.unattributed_staff_messages }} tin nhắn chưa có thông tin người gửi để tính vào bảng xếp hạng.
          </p>

          <div v-if="staffPerformance.length === 0" class="py-8 text-center text-muted-foreground">
            Chưa có dữ liệu nhân viên
          </div>
          <div v-else class="divide-y">
            <div
              v-for="(staff, index) in staffPerformance"
              :key="staff.staff_id"
              class="flex items-center justify-between gap-3 py-3"
            >
              <div class="flex min-w-0 items-center gap-3">
                <div class="w-5 shrink-0 text-center text-sm font-medium tabular-nums text-muted-foreground">
                  {{ index + 1 }}
                </div>
                <div class="min-w-0">
                  <p class="break-words font-medium text-foreground">{{ staff.staff_name }}</p>
                  <p class="text-sm text-muted-foreground">{{ count(staff.messages_sent) }} tin đã gửi</p>
                </div>
              </div>
              <div class="shrink-0 text-right tabular-nums">
                <p class="text-xl font-semibold text-foreground">{{ count(staff.conversations_handled) }}</p>
                <p class="text-xs text-muted-foreground">hội thoại</p>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import {
  computed,
  onMounted,
  ref,
  watch,
} from 'vue';
import { CircleCheck, Clock3, MessageCircle, MessagesSquare, RefreshCw, Star, UsersRound } from 'lucide-vue-next'
import { AppButton } from '@/components/base'

import apiClient from '@/services/api';
import AiQualityTable from './AiQualityTable.vue'
import type { QualityResult, QualityWindow, ScopeTiming } from '@/types/analytics'
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select';
import type {
  AIPerformance,
  ChannelStats,
  ConfidenceLevel,
  ConversationTrend,
  CostAnalytics,
  DashboardResponse,
  OverviewStats,
  StaffPerformance,
} from '@/types/analytics';
import { formatNumber } from '@/utils/format';

const loading = ref(true)
const loadError = ref(false)
const reportTimezone = ref('')
let loadVersion = 0
const selectedDays = ref(30)
// shadcn Select works with strings; bridge to numeric selectedDays
const selectedDaysStr = computed({
  get: () => String(selectedDays.value),
  set: (v: string) => { selectedDays.value = parseInt(v, 10) },
})

const overview = ref<OverviewStats>({
  total_conversations: 0,
  active_conversations: 0,
  resolved_conversations: 0,
  chatbot_orders: 0,
  completed_chatbot_orders: 0,
  total_messages: 0,
  ai_messages: 0,
  staff_messages: 0,
  customer_messages: 0,
  system_messages: 0,
  unattributed_staff_messages: 0,
  total_customers: 0,
  new_customers_today: 0,
  new_customers_in_period: 0,
  avg_ai_confidence: null,
  escalation_rate: null,
  avg_ai_response_ms: null,
  ai_response_samples: 0,
  csat_avg: null,
  csat_submissions: 0,
})

const integers = new Intl.NumberFormat('vi-VN')
const decimals = new Intl.NumberFormat('vi-VN', { maximumFractionDigits: 1 })
const percent = new Intl.NumberFormat('vi-VN', { style: 'percent', maximumFractionDigits: 1 })
const count = (value: number) => integers.format(value)
const metrics = computed(() => {
  const data = overview.value
  const latency = data.avg_ai_response_ms
  return [
    {
      label: 'Hội thoại mới', icon: MessageCircle, value: count(data.total_conversations),
      details: [`${count(data.active_conversations)} hội thoại còn mở`],
    },
    {
      label: 'Tin nhắn', icon: MessagesSquare, value: count(data.total_messages),
      details: [
        `Khách ${count(data.customer_messages)} · AI ${count(data.ai_messages)}`,
        `Nhân viên ${count(data.staff_messages)} · Hệ thống ${count(data.system_messages)}`,
      ],
    },
    {
      label: 'Tổng hồ sơ khách', icon: UsersRound, value: count(data.total_customers),
      details: [`${count(data.new_customers_in_period)} hồ sơ tạo trong kỳ`],
    },
    {
      label: 'Tỷ lệ hoàn tất đơn qua chatbot', icon: CircleCheck,
      value: data.chatbot_orders ? percent.format(data.completed_chatbot_orders / data.chatbot_orders) : '—',
      details: [data.chatbot_orders
        ? `${count(data.completed_chatbot_orders)} / ${count(data.chatbot_orders)} đơn qua chatbot đã giao hoặc hoàn tất`
        : 'Chưa có đơn qua chatbot trong kỳ'],
    },
    {
      label: 'Xử lý AI trung bình', icon: Clock3,
      value: latency == null ? '—' : latency >= 1000 ? decimals.format(latency / 1000) : count(Math.round(latency)),
      unit: latency == null ? undefined : latency >= 1000 ? 'giây' : 'ms',
      details: [data.ai_response_samples
        ? `${count(data.ai_response_samples)} lượt có thời gian tại máy chủ`
        : 'Chưa có lượt được đo'],
    },
    {
      label: 'Hài lòng (CSAT)', icon: Star,
      value: data.csat_avg == null ? '—' : decimals.format(data.csat_avg),
      unit: data.csat_avg == null ? undefined : '/ 5',
      details: [data.csat_submissions ? `${count(data.csat_submissions)} lượt đánh giá` : 'Chưa có đánh giá trong kỳ'],
    },
  ]
})

const aiPerformance = ref<AIPerformance>({
  total_ai_responses: 0,
  avg_confidence: null,
  high_confidence_count: 0,
  medium_confidence_count: 0,
  low_confidence_count: 0,
  escalations: 0,
  auto_resolved: 0,
})

const costAnalytics = ref<CostAnalytics>({
  total_cost_usd: 0,
  total_tokens: 0,
  total_requests: 0,
  cost_by_model: {},
  avg_cost_per_conversation: null,
  has_recorded_cost: false,
})

const trends = ref<ConversationTrend[]>([])
const channels = ref<ChannelStats[]>([])
const staffPerformance = ref<StaffPerformance[]>([])

const scopeTiming = ref<ScopeTiming | null>(null)
const previousScopeTiming = ref<ScopeTiming | null>(null)
const quality = ref<QualityResult[]>([])
const previousQuality = ref<QualityResult[]>([])
const qualityReplyCount = ref(0)
const previousQualityReplyCount = ref(0)
const qualityWindow = ref<QualityWindow>('release')
const qualityReleaseAt = ref<string | null>(null)
const qualityFrom = ref<string | null>(null)

const loadDashboard = async () => {
  const version = ++loadVersion
  loading.value = true
  loadError.value = false
  try {
    const { data } = await apiClient.get<DashboardResponse>('/analytics/dashboard', {
      params: { days: selectedDays.value, quality_window: qualityWindow.value }
    })
    if (version !== loadVersion) return

    overview.value = data.overview
    aiPerformance.value = data.ai_performance
    scopeTiming.value = data.scope_timing
    previousScopeTiming.value = data.previous_scope_timing
    quality.value = data.quality
    previousQuality.value = data.previous_quality
    qualityReplyCount.value = data.quality_reply_count
    previousQualityReplyCount.value = data.previous_quality_reply_count
    qualityReleaseAt.value = data.quality_release_at ?? null
    qualityFrom.value = data.quality_from ?? null
    costAnalytics.value = data.cost_analytics
    trends.value = data.trends
    channels.value = data.channels
    staffPerformance.value = data.top_staff
    reportTimezone.value = data.timezone
  } catch {
    if (version === loadVersion) loadError.value = true
  } finally {
    if (version === loadVersion) loading.value = false
  }
}

const getConfidenceWidth = (level: ConfidenceLevel) => {
  const total = aiPerformance.value.high_confidence_count +
                aiPerformance.value.medium_confidence_count +
                aiPerformance.value.low_confidence_count

  if (total === 0) return 0

  const count = level === 'high'
    ? aiPerformance.value.high_confidence_count
    : level === 'medium'
      ? aiPerformance.value.medium_confidence_count
      : aiPerformance.value.low_confidence_count

  return (count / total) * 100
}

const chartStep = computed(() => Math.max(1, Math.ceil(Math.max(0, ...trends.value.map(trend => trend.total)) / 4)))
const chartMax = computed(() => Math.max(chartStep.value, Math.ceil(Math.max(0, ...trends.value.map(trend => trend.total)) / chartStep.value) * chartStep.value))
const chartTicks = computed(() => Array.from({ length: 1 + chartMax.value / chartStep.value }, (_, index) => index * chartStep.value))
const getBarHeight = (value: number) => value / chartMax.value * 100
const chartDates = computed(() => [...new Set(
  [0, .25, .5, .75, 1].flatMap(ratio => {
    const day = trends.value[Math.round((trends.value.length - 1) * ratio)]?.date
    return day ? [day] : []
  }),
)])

function formatChannelLabel(channel: string): string {
  const labels: Record<string, string> = {
    widget: 'Widget',
    facebook: 'Facebook Fanpage',
    zalo_oa: 'Zalo (lưu trữ)',
    api: 'API',
    n8n: 'n8n',
  }
  return labels[channel] || channel || '—'
}

const fullDateFormatter = new Intl.DateTimeFormat('vi-VN', { dateStyle: 'long', timeZone: 'UTC' })
const shortDateFormatter = new Intl.DateTimeFormat('vi-VN', { day: '2-digit', month: '2-digit', timeZone: 'UTC' })
const periodDateFormatter = new Intl.DateTimeFormat('vi-VN', { day: 'numeric', month: 'numeric', year: 'numeric', timeZone: 'UTC' })
const formatDate = (value: string) => fullDateFormatter.format(new Date(`${value}T00:00:00Z`))
const formatDateShort = (value: string) => shortDateFormatter.format(new Date(`${value}T00:00:00Z`))
const periodLabel = computed(() => {
  const days = trends.value
  const start = days[0]?.date
  const end = days[days.length - 1]?.date
  if (!start || !end) return ''
  const first = periodDateFormatter.format(new Date(`${start}T00:00:00Z`))
  const last = periodDateFormatter.format(new Date(`${end}T00:00:00Z`))
  return first === last ? first : `${first} – ${last}`
})

watch([selectedDays, qualityWindow], loadDashboard)
onMounted(loadDashboard)
</script>

<style scoped>
.analytics-overview { container-type: inline-size; }
.analytics-metrics { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 12px; }
@container (min-width: 37rem) {
  .analytics-metrics { grid-template-columns: repeat(3, minmax(0, 1fr)); }
}
@container (min-width: 66rem) {
  .analytics-metrics { grid-template-columns: repeat(6, minmax(0, 1fr)); }
}
</style>
