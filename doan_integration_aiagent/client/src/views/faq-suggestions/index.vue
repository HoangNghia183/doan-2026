<template>
  <div class="p-6 max-w-5xl mx-auto space-y-6 font-manrope">
    <!-- Header -->
    <div class="flex flex-wrap items-center justify-between gap-3">
      <div>
        <h1 class="text-2xl font-bold text-foreground">Gợi ý FAQ</h1>
        <p class="text-sm text-muted-foreground mt-0.5">Duyệt gợi ý từ hội thoại để thêm vào Cơ sở tri thức hoặc Câu trả lời mẫu.</p>
      </div>
      <button
        class="flex items-center gap-2 px-4 py-2 rounded-lg border border-border bg-card text-sm font-medium text-secondary-foreground hover:bg-background active:scale-95 transition-colors shadow-sm disabled:opacity-50"
        :disabled="loading || generating || !!actionLoading"
        @click="regenerateSuggestions"
      >
        <RefreshCcw :class="['h-4 w-4 shrink-0', { 'animate-spin': generating }]" />
        {{ generating ? 'Đang phân tích hội thoại…' : 'Tạo gợi ý' }}
      </button>
    </div>

    <p v-if="loadError" role="alert" class="rounded-lg border border-destructive/30 bg-card px-4 py-3 text-sm text-destructive">
      {{ loadError }}
      <Button v-if="!hasLoaded" size="sm" variant="link" @click="loadSuggestions">Tải lại danh sách</Button>
    </p>
    <p v-if="generationNotice" role="status" class="text-sm text-muted-foreground">{{ generationNotice }}</p>

    <!-- Status filter tabs -->
    <div class="flex gap-2 border-b border-border pb-3">
      <button
        v-for="tab in tabs"
        :key="tab.key"
        :class="[
          'px-3 py-1.5 text-sm rounded-lg transition-colors',
          activeTab === tab.key
            ? 'bg-primary text-primary-foreground font-medium'
            : 'text-muted-foreground hover:text-secondary-foreground hover:bg-muted',
        ]"
        @click="activeTab = tab.key"
      >
        {{ tab.label }}
        <span class="ml-1.5 text-xs opacity-70">({{ getTabCount(tab.key) }})</span>
      </button>
    </div>

    <!-- Loading -->
    <div v-if="loading" class="space-y-4">
      <Skeleton v-for="i in 4" :key="i" class="h-[160px] w-full rounded-xl" />
    </div>

    <!-- Empty state -->
    <div
      v-else-if="hasLoaded && filteredSuggestions.length === 0"
      class="flex flex-col items-center justify-center py-20 text-muted-foreground"
    >
      <Sparkles class="h-12 w-12 mb-4 opacity-30" />
      <p class="text-base font-medium">
        {{
          activeTab === 'pending'
            ? 'Chưa có gợi ý FAQ nào chưa duyệt'
            : activeTab === 'approved'
              ? 'Chưa có gợi ý nào được duyệt'
              : 'Chưa có gợi ý nào bị bỏ qua'
        }}
      </p>
      <p v-if="activeTab === 'pending' && !generating && !generationNotice && !loadError" class="mt-1 text-center text-sm">
        Bấm Tạo gợi ý để tìm các câu hỏi lặp lại trong 30 ngày gần đây.
      </p>
    </div>

    <!-- Suggestion cards -->
    <div v-else class="space-y-4">
      <div
        v-for="suggestion in filteredSuggestions"
        :key="suggestion.id"
        class="border border-border rounded-xl bg-card p-5 space-y-4 transition-colors hover:shadow-sm"
        :class="{
          'opacity-60': suggestion.status !== 'pending',
        }"
      >
        <!-- Question -->
        <div class="flex items-start justify-between gap-3">
          <div class="flex-1 min-w-0">
            <div class="flex items-center gap-2 mb-1.5">
              <Badge
                :variant="suggestion.status === 'approved' ? 'default' : suggestion.status === 'dismissed' ? 'secondary' : 'outline'"
                class="text-[10px]"
              >
                {{
                  suggestion.status === 'approved'
                    ? 'Đã duyệt'
                    : suggestion.status === 'dismissed'
                      ? 'Bỏ qua'
                      : 'Chờ duyệt'
                }}
              </Badge>
              <span class="text-xs text-muted-foreground flex items-center gap-1">
                <MessageCircle class="h-3 w-3" />
                {{ suggestion.frequency }} câu hỏi tương tự
              </span>
            </div>
            <h3 class="font-semibold text-foreground text-sm leading-relaxed">
              {{ suggestion.question }}
            </h3>
          </div>
        </div>

        <!-- Suggested answer -->
        <div class="bg-muted/50 rounded-lg p-3">
          <div class="text-xs text-muted-foreground mb-1.5 flex items-center gap-1">
            <Bot class="h-3 w-3" />
            Câu trả lời gợi ý
          </div>
          <p class="text-sm text-foreground leading-relaxed whitespace-pre-wrap">
            {{ suggestion.suggested_answer || '(Chưa có câu trả lời)' }}
          </p>
        </div>

        <!-- Sample cluster questions -->
        <Collapsible v-if="suggestion.cluster_questions.length > 1">
          <CollapsibleTrigger class="flex items-center gap-1 text-xs text-muted-foreground hover:text-foreground cursor-pointer">
            <ChevronRight class="h-3 w-3 transition-transform data-[state=open]:rotate-90" />
            Xem {{ suggestion.cluster_questions.length }} câu hỏi tương tự
          </CollapsibleTrigger>
          <CollapsibleContent>
            <div class="mt-2 pl-4 space-y-1">
              <p
                v-for="(q, i) in suggestion.cluster_questions"
                :key="i"
                class="text-xs text-muted-foreground border-l-2 border-border pl-2"
              >
                {{ q }}
              </p>
            </div>
          </CollapsibleContent>
        </Collapsible>

        <!-- Actions (only for pending) -->
        <div v-if="suggestion.status === 'pending'" class="flex flex-wrap items-center gap-2 pt-1">
          <Button
            size="sm"
            class="h-8 text-xs"
            @click="openPreview(suggestion, 'kb')"
            :disabled="generating || !!actionLoading"
          >
            <BookOpen class="h-3.5 w-3.5 mr-1.5" />
            Thêm vào KB
          </Button>
          <Button
            variant="outline"
            size="sm"
            class="h-8 text-xs"
            @click="openPreview(suggestion, 'canned_response')"
            :disabled="generating || !!actionLoading"
          >
            <MessageSquare class="h-3.5 w-3.5 mr-1.5" />
            Thêm câu trả lời mẫu
          </Button>
          <Button
            variant="ghost"
            size="sm"
            class="h-8 text-xs text-muted-foreground ml-auto"
            @click="dismiss(suggestion.id)"
            :disabled="generating || !!actionLoading"
          >
            <X class="h-3.5 w-3.5 mr-1" />
            Bỏ qua
          </Button>
        </div>
      </div>
    </div>

    <!-- Preview & Edit Dialog -->
    <Dialog v-model:open="previewDialog.open">
      <DialogContent class="max-w-lg">
        <DialogHeader>
          <DialogTitle>
            {{ previewDialog.target === 'kb' ? 'Thêm vào Cơ sở tri thức' : 'Thêm vào Câu trả lời mẫu' }}
          </DialogTitle>
          <DialogDescription>
            Xem lại và chỉnh sửa nội dung trước khi lưu.
          </DialogDescription>
        </DialogHeader>

        <div class="space-y-4 py-2">
          <div class="space-y-1.5">
            <Label>Câu hỏi / Tiêu đề</Label>
            <Input v-model="previewDialog.question" />
          </div>
          <div class="space-y-1.5">
            <Label>Câu trả lời</Label>
            <Textarea v-model="previewDialog.answer" :rows="5" />
          </div>
          <div v-if="previewDialog.target === 'kb'" class="rounded-lg bg-blue-50 border border-blue-200 p-3 text-xs text-blue-700">
            <strong>KB:</strong> Tài liệu sẽ được thêm vào Cơ sở tri thức và tạo embedding để AI tìm kiếm.
          </div>
          <div v-else class="rounded-lg bg-amber-50 border border-amber-200 p-3 text-xs text-amber-700">
            <strong>Câu nhanh:</strong> Nội dung sẽ được thêm vào danh sách câu trả lời mẫu của nhân viên.
          </div>
        </div>

        <DialogFooter>
          <Button variant="outline" @click="previewDialog.open = false">Hủy</Button>
          <Button @click="confirmApprove" :disabled="generating || !!actionLoading || !previewDialog.question.trim() || !previewDialog.answer.trim()">
            <BookOpen v-if="previewDialog.target === 'kb'" class="mr-1.5 h-3.5 w-3.5" />
            <MessageSquare v-else class="mr-1.5 h-3.5 w-3.5" />
            Xác nhận thêm
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  </div>
</template>

<script setup lang="ts">
import {
  computed,
  onMounted,
  ref,
} from 'vue';

import {
  BookOpen,
  Bot,
  ChevronRight,
  MessageCircle,
  MessageSquare,
  RefreshCcw,
  Sparkles,
  X,
} from 'lucide-vue-next';

import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import {
  Collapsible,
  CollapsibleContent,
  CollapsibleTrigger,
} from '@/components/ui/collapsible';
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Skeleton } from '@/components/ui/skeleton';
import { Textarea } from '@/components/ui/textarea';
import apiClient from '@/services/api';
import { toast } from 'vue-sonner';
import { isAxiosError } from 'axios';

interface FAQSuggestion {
  id: string
  question: string
  suggested_answer: string
  frequency: number
  cluster_questions: string[]
  status: 'pending' | 'approved' | 'dismissed'
}

const suggestions = ref<FAQSuggestion[]>([])
const loading = ref(false)
const generating = ref(false)
const hasLoaded = ref(false)
const loadError = ref('')
const generationNotice = ref('')
const actionLoading = ref<string | null>(null)
const activeTab = ref<'pending' | 'approved' | 'dismissed'>('pending')

const previewDialog = ref({
  open: false,
  id: '',
  question: '',
  answer: '',
  target: 'kb' as 'kb' | 'canned_response',
})

function openPreview(suggestion: FAQSuggestion, target: 'kb' | 'canned_response') {
  previewDialog.value = {
    open: true,
    id: suggestion.id,
    question: suggestion.question,
    answer: suggestion.suggested_answer || '',
    target,
  }
}

function errorMessage(error: unknown, fallback: string) {
  const detail = isAxiosError(error) ? error.response?.data?.detail : undefined
  return typeof detail === 'string' ? detail : fallback
}

async function confirmApprove() {
  const { id, target, question, answer } = previewDialog.value
  actionLoading.value = id
  try {
    await apiClient.post(`/admin/faq-suggestions/${id}/approve`, {
      target,
      edited_question: question,
      edited_answer: answer,
    })
    const s = suggestions.value.find((s) => s.id === id)
    if (s) {
      s.status = 'approved'
      if (question) s.question = question
      if (answer) s.suggested_answer = answer
    }
    previewDialog.value.open = false
    toast.success(
      target === 'kb'
        ? 'Đã thêm vào Cơ sở tri thức (đã tạo embedding).'
        : 'Đã thêm vào câu trả lời mẫu.',
    )
  } catch (error) {
    toast.error(errorMessage(error, 'Không thể duyệt gợi ý'))
  } finally {
    actionLoading.value = null
  }
}

const tabs = [
  { key: 'pending' as const, label: 'Chờ duyệt' },
  { key: 'approved' as const, label: 'Đã duyệt' },
  { key: 'dismissed' as const, label: 'Bỏ qua' },
]

const filteredSuggestions = computed(() =>
  suggestions.value.filter((s) => s.status === activeTab.value),
)

const getTabCount = (key: string) => suggestions.value.filter((s) => s.status === key).length

const loadSuggestions = async () => {
  loading.value = true
  loadError.value = ''
  try {
    const response = await apiClient.get<FAQSuggestion[]>('/admin/faq-suggestions')
    suggestions.value = response.data
    hasLoaded.value = true
  } catch (error) {
    loadError.value = errorMessage(error, 'Không thể tải danh sách gợi ý FAQ.')
  } finally {
    loading.value = false
  }
}

const regenerateSuggestions = async () => {
  generating.value = true
  loadError.value = ''
  generationNotice.value = ''
  try {
    const { data } = await apiClient.post<{ generated_count: number; suggestions: FAQSuggestion[] }>('/admin/faq-suggestions/regenerate')
    suggestions.value = data.suggestions
    hasLoaded.value = true
    activeTab.value = 'pending'
    generationNotice.value = data.generated_count
      ? `Đã tạo hoặc cập nhật ${data.generated_count} gợi ý.`
      : 'Chưa có gợi ý mới. Hệ thống cần ít nhất 3 câu hỏi tương tự trong 30 ngày gần đây.'
  } catch (error) {
    loadError.value = errorMessage(error, 'Không thể tạo gợi ý FAQ. Hãy thử lại.')
  } finally {
    generating.value = false
  }
}

const dismiss = async (id: string) => {
  actionLoading.value = id
  try {
    await apiClient.post(`/admin/faq-suggestions/${id}/dismiss`)
    const s = suggestions.value.find((s) => s.id === id)
    if (s) s.status = 'dismissed'
  } catch (error) {
    toast.error(errorMessage(error, 'Không thể bỏ qua gợi ý'))
  } finally {
    actionLoading.value = null
  }
}

onMounted(() => loadSuggestions())
</script>
