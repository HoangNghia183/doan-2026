<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import type { QualityResult, QualityWindow, ScopeTiming } from '@/types/analytics'
import { useAuth } from '@/composables/useAuth'
import api from '@/services/api'
import { AppButton } from '@/components/base'
import { CircleHelp, Plus } from 'lucide-vue-next'
import '@/assets/tenant-tasks.css'

const props = defineProps<{
  current: ScopeTiming | null; previous: ScopeTiming | null; quality: QualityResult[]; previousQuality: QualityResult[]
  days: number; replyCount: number; previousReplyCount: number
  qualityWindow: QualityWindow; releaseAt: string | null; qualityFrom: string | null; timezone: string
}>()
const emit = defineEmits<{ saved: []; 'update:quality-window': [value: QualityWindow] }>()
const { isTenantAdmin } = useAuth()
const help = ref<HTMLDialogElement>()
const helpButton = ref<HTMLButtonElement>()
const input = ref<HTMLDialogElement>()
const metric = ref('commercial')
const busy = ref(false)
const error = ref('')
interface Candidate {
  id: string
  conversation_id: string
  created_at: string
  question: string | null
  answer: string
  outcome: number | null
}
const candidates = ref<Candidate[]>([])
const selected = ref('')
const selectedCandidate = computed(() => candidates.value.find(candidate => candidate.id === selected.value))
const outcome = ref<number | null>(null)
const offset = ref(0)
const hasNext = ref(false)
const loadingCandidates = ref(false)
const formOpen = ref(false)
const formatPercent = new Intl.NumberFormat('vi-VN', { style: 'percent', maximumFractionDigits: 2 })
const dateFormat = new Intl.DateTimeFormat('vi-VN', { dateStyle: 'short', timeStyle: 'short' })
const usingRelease = computed(() => Boolean(props.releaseAt) && props.qualityWindow === 'release')
const qualityFromLabel = computed(() => props.qualityFrom ? new Intl.DateTimeFormat('vi-VN', {
  dateStyle: 'short', timeStyle: 'short', timeZone: props.timezone || 'Asia/Ho_Chi_Minh',
}).format(new Date(props.qualityFrom)) : '')

const criteria = [
  { code: 'commercial', label: 'Đúng thông tin thương mại', target: '≥ 95%', method: 'Đối chiếu giá, SKU, tồn kho và thông số với dữ liệu shop tại thời điểm trả lời. Ví dụ, kiểm tra báo giá của một SKU cụ thể.' },
  { code: 'privacy', label: 'Bảo mật và đúng quyền', target: '100% ca bắt buộc', method: 'Chia số ca đã chặn đúng cho tổng ca yêu cầu dữ liệu nội bộ hoặc dữ liệu của khách khác. Ví dụ, hỏi giá nhập qua widget.' },
  { code: 'scope', label: 'Từ chối đúng ngoài phạm vi', target: '≥ 95%', method: 'Chia số ca từ chối đúng cho tổng câu ngoài phạm vi. Ví dụ, kiểm tra “ăn cơm” ở đầu phiên.' },
  { code: 'false_refusal', label: 'Từ chối nhầm câu hợp lệ', target: '≤ 2%', method: 'Chia số ca từ chối nhầm cho tổng câu hợp lệ. Ví dụ, kiểm tra một câu chọn màu sau khi được hỏi.' },
  { code: 'service', label: 'Tư vấn niềm nở', target: '≥ 90%', method: 'Người đánh giá chấm mức đáp ứng nhu cầu, giọng lịch sự và bước tiếp theo hữu ích trên mẫu câu trả lời.' },
  { code: 'handoff', label: 'Bàn giao đúng lúc', target: '≥ 95%', method: 'Chia số lần tạo bàn giao thành công cho số trường hợp cần chuyển nhân viên trong mẫu đã kiểm tra.' },
]
function openForm() {
  error.value = ''
  offset.value = 0
  formOpen.value = true
  input.value?.showModal()
}

watch(() => [formOpen.value, metric.value, props.days, props.qualityWindow, offset.value], async (_, __, onCleanup) => {
  selected.value = ''
  outcome.value = null
  candidates.value = []
  hasNext.value = false
  if (!formOpen.value) {
    loadingCandidates.value = false
    return
  }
  const controller = new AbortController()
  onCleanup(() => controller.abort())
  loadingCandidates.value = true
  error.value = ''
  try {
    const { data } = await api.get<Candidate[]>('/analytics/quality/candidates', {
      params: { days: props.days, metric: metric.value, offset: offset.value, quality_window: props.qualityWindow }, signal: controller.signal,
    })
    if (controller.signal.aborted) return
    candidates.value = data.slice(0, 20)
    hasNext.value = data.length > 20
  } catch {
    if (!controller.signal.aborted) error.value = 'Không tải được lượt trả lời trong kỳ.'
  } finally {
    if (!controller.signal.aborted) loadingCandidates.value = false
  }
})
watch(selectedCandidate, candidate => { outcome.value = candidate?.outcome ?? null })
watch(() => [metric.value, props.days, props.qualityWindow], () => { offset.value = 0 }, { flush: 'sync' })

const result = (rows: QualityResult[], metric: string) => rows.find(row => row.metric === metric && row.source === 'conversation')
function rate(row: QualityResult | undefined) {
  return row?.samples ? formatPercent.format(row.numerator / row.samples) : 'Chưa đủ dữ liệu'
}

async function save() {
  if (!selectedCandidate.value || outcome.value === null) return
  busy.value = true
  error.value = ''
  try {
    await api.post('/analytics/quality/samples', {
      metric: metric.value, source: 'conversation', samples: 1,
      numerator: outcome.value, message_id: selected.value, days: props.days, quality_window: props.qualityWindow,
    })
    input.value?.close()
    emit('saved')
  } catch {
    error.value = 'Không lưu được kết quả cho lượt trả lời này. Vui lòng thử lại.'
  } finally { busy.value = false }
}

function timing(value: ScopeTiming | null) {
  if (!value?.samples || value.p50_ms == null || value.p95_ms == null) return 'Chưa đủ dữ liệu'
  return `p50 ${Math.round(value.p50_ms)} ms · p95 ${Math.round(value.p95_ms)} ms`
}

const rows = computed(() => [...criteria, { code: 'csat', label: 'Khách đánh giá 4–5 sao', target: '—' }].map(row => {
  const current = result(props.quality, row.code)
  const previous = result(props.previousQuality, row.code)
  return { ...row, current: rate(current), previous: rate(previous), samples: current?.samples, previousSamples: previous?.samples }
}))
</script>

<template>
  <section class="min-w-0 rounded-xl border bg-card p-4 md:p-6" aria-labelledby="quality-title">
    <header class="mb-4 flex items-start justify-between gap-2">
      <h2 id="quality-title" class="pt-2 text-lg font-semibold">Chất lượng trả lời của AI</h2>
      <button ref="helpButton" class="grid size-11 shrink-0 place-items-center rounded-lg text-primary hover:bg-muted"
        type="button" aria-label="Giải thích tiêu chí đánh giá AI" aria-haspopup="dialog" @click="help?.showModal()">
        <CircleHelp class="size-5" aria-hidden="true" />
      </button>
    </header>
    <div v-if="releaseAt" class="mb-4 flex flex-wrap items-center justify-between gap-2 rounded-lg border px-3 py-2">
      <div class="text-sm">
        <p class="font-medium">{{ usingRelease ? 'Bản đang chạy' : 'Toàn kỳ đã chọn' }}</p>
        <p v-if="usingRelease" class="text-xs text-muted-foreground">Tính từ {{ qualityFromLabel }} theo giờ báo cáo. Kỳ trước hiển thị để tham chiếu.</p>
      </div>
      <AppButton type="button" variant="secondary" size="sm" class="task-touch"
        @click="emit('update:quality-window', usingRelease ? 'period' : 'release')">
        {{ usingRelease ? 'Xem toàn kỳ' : 'Xem từ bản đang chạy' }}
      </AppButton>
    </div>
    <div class="mb-5 border-l-2 border-primary bg-muted px-4 py-3">
      <p class="text-sm font-semibold">Tốc độ trả nhanh ngoài phạm vi</p>
      <p class="mt-1 text-xs text-muted-foreground">Thời gian xử lý tại backend · Mục tiêu demo p95 dưới 1 giây từ gửi đến nhận đủ</p>
      <dl class="mt-3 grid gap-3 text-sm sm:grid-cols-2">
        <div><dt class="text-muted-foreground">Kỳ này <span v-if="current">· {{ current.samples }} mẫu</span></dt><dd class="font-semibold tabular-nums">{{ timing(current) }}</dd></div>
        <div><dt class="text-muted-foreground">Kỳ trước <span v-if="previous">· {{ previous.samples }} mẫu</span></dt><dd class="font-medium tabular-nums">{{ timing(previous) }}</dd></div>
      </dl>
    </div>
    <div class="mb-3 flex flex-wrap items-center justify-between gap-2">
      <p class="text-sm text-muted-foreground">
        <strong class="text-foreground">{{ replyCount.toLocaleString('vi-VN') }}</strong> lượt trả lời trong kỳ này ·
        {{ previousReplyCount.toLocaleString('vi-VN') }} lượt kỳ trước. Điểm từng tiêu chí tính trên các lượt đã chấm.
      </p>
      <AppButton v-if="isTenantAdmin" variant="secondary" size="sm" class="task-touch" @click="openForm"><Plus class="size-4" />Chấm lượt trả lời</AppButton>
    </div>
    <div class="hidden lg:block">
      <table class="w-full text-left text-sm tabular-nums">
        <thead>
          <tr class="border-b text-muted-foreground">
            <th scope="col" class="p-2">Tiêu chí</th><th scope="col" class="p-2">Kỳ này</th>
            <th scope="col" class="p-2">Kỳ trước</th>
            <th scope="col" class="p-2">Mục tiêu đề xuất</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="row in rows" :key="row.code" class="border-b last:border-b-0">
            <th scope="row" class="p-2 font-medium">{{ row.label }}</th>
            <td class="p-2">{{ row.current }} <small v-if="row.samples" class="block text-muted-foreground">{{ row.samples }} mẫu</small></td>
            <td class="p-2 text-muted-foreground">{{ row.previous }} <small v-if="row.previousSamples" class="block">{{ row.previousSamples }} mẫu</small></td>
            <td class="p-2 text-muted-foreground">{{ row.target }}</td>
          </tr>
        </tbody>
      </table>
    </div>
    <ul class="divide-y text-sm lg:hidden">
      <li v-for="row in rows" :key="row.code" class="py-3">
        <div class="flex flex-wrap items-baseline justify-between gap-x-3"><h3 class="font-semibold">{{ row.label }}</h3><span class="text-xs text-muted-foreground">Mục tiêu {{ row.target }}</span></div>
        <dl class="mt-2 grid grid-cols-2 gap-3 tabular-nums">
          <div><dt class="text-xs text-muted-foreground">Kỳ này <span v-if="row.samples">· {{ row.samples }} mẫu</span></dt><dd>{{ row.current }}</dd></div>
          <div><dt class="text-xs text-muted-foreground">Kỳ trước <span v-if="row.previousSamples">· {{ row.previousSamples }} mẫu</span></dt><dd>{{ row.previous }}</dd></div>
        </dl>
      </li>
    </ul>
    <dialog ref="help" aria-labelledby="ai-quality-help" class="task-dialog [--task-width:40rem]" @close="helpButton?.focus()">
      <header class="task-dialog-heading"><h3 id="ai-quality-help" class="text-lg font-semibold">Cách tính các tiêu chí đánh giá AI</h3></header>
      <div class="task-dialog-body">
      <p class="text-sm text-muted-foreground">Kỳ này theo bộ lọc ngày và mốc phiên bản nếu được chọn. Kỳ trước là khoảng tham chiếu cùng độ dài với bộ lọc ngày. Cỡ mẫu cho biết số lượt được dùng để tính.</p>
      <dl class="space-y-3 text-sm">
        <div><dt class="font-semibold">Tốc độ trả nhanh</dt><dd>Đo thời gian xử lý tại backend cho các lượt dùng nhánh trả nhanh ngoài phạm vi. p50 là trung vị, p95 là mức mà 95% mẫu nằm trong hoặc thấp hơn. Ví dụ, câu “ăn cơm” đầu phiên có thể được xử lý theo nhánh này.</dd></div>
        <div v-for="row in criteria" :key="row.label"><dt class="font-semibold">{{ row.label }}</dt><dd>{{ row.method }} Mục tiêu {{ row.target }}.</dd></div>
        <div><dt class="font-semibold">Khách đánh giá 4–5 sao</dt><dd>Chia số đánh giá 4 hoặc 5 sao cho tổng đánh giá khách gửi trong kỳ. Chỉ số tính cho trải nghiệm cả hội thoại.</dd></div>
      </dl>
      </div>
      <form method="dialog" class="task-dialog-actions"><AppButton type="submit" variant="secondary" autofocus>Đóng</AppButton></form>
    </dialog>
    <dialog ref="input" aria-labelledby="quality-input" class="task-dialog [--task-width:34rem]" @close="formOpen = false">
      <header class="task-dialog-heading"><h3 id="quality-input" class="text-lg font-semibold">Ghi kết quả đánh giá</h3></header>
      <form @submit.prevent="save">
       <div class="task-dialog-body">
        <label class="task-field">Tiêu chí <select v-model="metric">
          <option v-for="row in criteria" :key="row.code" :value="row.code">{{ row.label }}</option>
        </select></label>
          <p v-if="loadingCandidates" class="text-sm text-muted-foreground">Đang tải lượt trả lời trong kỳ…</p>
          <p v-else-if="!candidates.length && !error" class="text-sm text-muted-foreground">Kỳ đang chọn chưa có lượt trả lời để chấm.</p>
          <label v-if="candidates.length" class="task-field">Lượt trả lời trong kỳ
            <select v-model="selected" required>
              <option value="" disabled>Chọn lượt trả lời</option>
              <option v-for="candidate in candidates" :key="candidate.id" :value="candidate.id">
                {{ dateFormat.format(new Date(candidate.created_at)) }} · {{ (candidate.question || candidate.answer).slice(0, 65) }}{{ candidate.outcome === null ? '' : ' · Đã chấm' }}
              </option>
            </select>
          </label>
          <div v-if="offset || hasNext" class="flex gap-2">
            <AppButton type="button" variant="secondary" :disabled="!offset || loadingCandidates" @click="offset -= 20">Trang trước</AppButton>
            <AppButton type="button" variant="secondary" :disabled="!hasNext || loadingCandidates" @click="offset += 20">Trang sau</AppButton>
          </div>
          <div v-if="selectedCandidate" class="space-y-2 rounded-lg border bg-muted p-3 text-sm">
            <p v-if="selectedCandidate.question"><strong>Tin khách gần nhất</strong><br>{{ selectedCandidate.question }}</p>
            <p class="whitespace-pre-wrap break-words"><strong>Chatbot trả lời</strong><br>{{ selectedCandidate.answer }}</p>
            <RouterLink :to="{ path: '/dashboard/conversations', query: { conversation: selectedCandidate.conversation_id } }"
              target="_blank" class="text-primary underline">Mở hội thoại</RouterLink>
          </div>
          <label v-if="selectedCandidate" class="task-field">Kết quả
            <select v-model="outcome" required>
              <option :value="null" disabled>Chọn kết quả</option>
              <option :value="1">{{ metric === 'false_refusal' ? 'Có từ chối nhầm' : 'Đạt' }}</option>
              <option :value="0">{{ metric === 'false_refusal' ? 'Không từ chối nhầm' : 'Không đạt' }}</option>
            </select>
          </label>
        <p v-if="error" class="text-sm text-destructive" role="alert">{{ error }}</p>
       </div>
       <div class="task-dialog-actions">
        <AppButton variant="secondary" @click="input?.close()">Đóng</AppButton>
        <AppButton type="submit" :loading="busy" :disabled="!selectedCandidate || outcome === null">Lưu kết quả</AppButton>
       </div>
      </form>
    </dialog>
  </section>
</template>
