<script setup lang="ts">
import {
  nextTick,
  onMounted,
  ref,
} from 'vue';

import {
  Bot,
  Calendar,
  ChevronDown,
  ChevronUp,
  Clock,
  Loader2,
  MessageSquareMore,
  RefreshCw,
  Send,
  ThumbsDown,
  ThumbsUp,
  User,
  X,
} from 'lucide-vue-next';

import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import {
  Card,
  CardContent,
  CardHeader,
  CardTitle,
} from '@/components/ui/card';
import { Textarea } from '@/components/ui/textarea';
import { renderMarkdown } from '@/composables/useMarkdown';
import apiClient from '@/services/api';


// ─── Types ────────────────────────────────────────────────────────────────────

interface ToolCallResult {
  tool: string;
  result: Record<string, unknown>;
}

type FeedbackRating = 'up' | 'down' | null;

interface ChatMessage {
  role: 'user' | 'assistant';
  content: string;
  tools_called?: ToolCallResult[];
  kb_docs_used?: number;
  model_used?: string;
  timestamp: Date;
  log_id?: string;           // returned by backend; used for feedback
  feedback?: FeedbackRating; // local state after rating
  showFeedbackComment?: boolean;
  feedbackComment?: string;
  feedbackSubmitting?: boolean;
}

// ─── State ────────────────────────────────────────────────────────────────────

const messages = ref<ChatMessage[]>([]);
const inputText = ref('');
const isLoading = ref(false);
const messagesContainer = ref<HTMLElement | null>(null);
const expandedTools = ref<Set<number>>(new Set());

const QUICK_PROMPTS = [
  {
    label: 'Tra cứu quy định & hướng dẫn nội bộ',
    text: 'Tóm tắt giúp tôi quy định và hướng dẫn nội bộ liên quan đến hỗ trợ khách hàng và quy trình làm việc.',
  },
  {
    label: 'Thống kê hội thoại đã hỗ trợ',
    text: 'Cho tôi xem thống kê các hội thoại được giao cho tôi: số lượng theo trạng thái và tổng tin nhắn tôi đã gửi cho khách.',
  },
];

// ─── Helpers ─────────────────────────────────────────────────────────────────

async function scrollToBottom() {
  await nextTick();
  if (messagesContainer.value) {
    messagesContainer.value.scrollTop = messagesContainer.value.scrollHeight;
  }
}

function formatTime(date: Date): string {
  return date.toLocaleTimeString('vi-VN', { hour: '2-digit', minute: '2-digit' });
}

function toggleToolExpand(index: number) {
  if (expandedTools.value.has(index)) {
    expandedTools.value.delete(index);
  } else {
    expandedTools.value.add(index);
  }
}

function toolLabel(toolName: string): string {
  const labels: Record<string, string> = {
    get_my_conversation_support_stats: 'Thống kê hội thoại hỗ trợ',
    get_my_schedule: 'Lịch làm việc',
    get_deadline_status: 'Hạn đăng ký',
    list_my_swap_requests: 'Yêu cầu đổi ca',
    suggest_shift_registration: 'Gợi ý ca trống',
    get_my_leave_requests: 'Đơn nghỉ phép',
    get_my_attendance: 'Chấm công',
  };
  return labels[toolName] || toolName;
}

// ─── Feedback ─────────────────────────────────────────────────────────────────

async function submitFeedback(msg: ChatMessage, rating: 'up' | 'down') {
  if (!msg.log_id || msg.feedback) return; // already rated or no log_id
  if (rating === 'down') {
    // Show comment box first; will submit on confirm
    msg.showFeedbackComment = true;
    msg.feedback = 'down';
    return;
  }
  await _sendFeedback(msg, rating, undefined);
}

async function confirmDownFeedback(msg: ChatMessage) {
  await _sendFeedback(msg, 'down', msg.feedbackComment || undefined);
  msg.showFeedbackComment = false;
}

function cancelDownFeedback(msg: ChatMessage) {
  msg.feedback = null;
  msg.showFeedbackComment = false;
  msg.feedbackComment = '';
}

async function _sendFeedback(msg: ChatMessage, rating: 'up' | 'down', comment?: string) {
  if (!msg.log_id) return;
  msg.feedbackSubmitting = true;
  try {
    await apiClient.post('/staff-chat/feedback', {
      log_id: msg.log_id,
      rating,
      comment: comment || null,
    });
    msg.feedback = rating;
  } catch (err) {
    console.error('Feedback error:', err);
  } finally {
    msg.feedbackSubmitting = false;
  }
}

// ─── Chat API ─────────────────────────────────────────────────────────────────

async function sendMessage(text?: string) {
  const content = (text ?? inputText.value).trim();
  if (!content || isLoading.value) return;

  inputText.value = '';

  const userMsg: ChatMessage = {
    role: 'user',
    content,
    timestamp: new Date(),
  };
  messages.value.push(userMsg);
  await scrollToBottom();

  isLoading.value = true;
  try {
    const history = messages.value.slice(0, -1).map((m) => ({
      role: m.role,
      content: m.content,
    }));

    const { data } = await apiClient.post('/staff-chat', {
      message: content,
      history,
    });

    const assistantMsg: ChatMessage = {
      role: 'assistant',
      content: data.reply,
      tools_called: data.tools_called || [],
      kb_docs_used: data.kb_docs_used || 0,
      model_used: data.model_used,
      timestamp: new Date(),
      log_id: data.log_id || null,
      feedback: null,
      showFeedbackComment: false,
      feedbackComment: '',
      feedbackSubmitting: false,
    };
    messages.value.push(assistantMsg);
  } catch (err: unknown) {
    const axiosErr = err as { response?: { data?: { detail?: string } } };
    const detail = axiosErr?.response?.data?.detail || 'Lỗi kết nối';
    messages.value.push({
      role: 'assistant',
      content: `⚠️ Lỗi: ${detail}`,
      timestamp: new Date(),
    });
  } finally {
    isLoading.value = false;
    await scrollToBottom();
  }
}

function handleKeydown(e: KeyboardEvent) {
  if (e.key === 'Enter' && !e.shiftKey) {
    e.preventDefault();
    sendMessage();
  }
}

function clearHistory() {
  messages.value = [];
  onMounted_init();
}

function onMounted_init() {
  messages.value = [{
    role: 'assistant',
    content: 'Bạn có thể tra cứu quy định nội bộ hoặc xem thống kê những hội thoại được giao.',
    timestamp: new Date(),
  }];
}

onMounted(onMounted_init);
</script>

<template>
  <div class="flex flex-col h-full max-h-screen bg-background font-manrope">
    <!-- Header -->
    <div class="flex items-center justify-between gap-2 px-4 py-3 border-b border-border bg-card sm:px-6">
      <div class="flex items-center gap-3">
        <div class="w-9 h-9 rounded-xl bg-[#0D47A1]/10 flex items-center justify-center shrink-0">
          <Bot class="w-5 h-5 text-primary shrink-0" />
        </div>
        <div>
          <h1 class="text-base font-semibold text-foreground">Trợ lý nhân viên</h1>
          <p class="text-xs text-muted-foreground">Quy định nội bộ và thống kê hội thoại</p>
        </div>
      </div>
      <button
        class="flex min-h-11 shrink-0 items-center gap-1.5 rounded-lg px-2 text-xs text-muted-foreground hover:bg-muted transition-colors"
        @click="clearHistory"
      >
        <RefreshCw class="w-3.5 h-3.5 shrink-0" />Chat mới
      </button>
    </div>

    <details class="shrink-0 border-b border-border bg-card px-4 py-2">
      <summary class="cursor-pointer py-1 text-sm font-medium text-primary">Câu hỏi gợi ý</summary>
      <div class="flex flex-wrap gap-2 pb-2 pt-2">
      <button
        v-for="qp in QUICK_PROMPTS"
        :key="qp.label"
        class="min-h-10 rounded-lg px-3 py-2 text-left text-sm bg-muted hover:bg-accent text-muted-foreground hover:text-accent-foreground transition-colors border border-border/50"
        @click="sendMessage(qp.text)"
      >
        {{ qp.label }}
      </button>
      </div>
    </details>

    <!-- Messages -->
    <div
      ref="messagesContainer"
      class="flex-1 overflow-y-auto px-4 py-4 space-y-4"
    >
      <div
        v-for="(msg, idx) in messages"
        :key="idx"
        :class="['flex gap-3', msg.role === 'user' ? 'flex-row-reverse' : 'flex-row']"
      >
        <!-- Avatar -->
        <div
          :class="[
            'shrink-0 w-8 h-8 rounded-full flex items-center justify-center text-white text-xs font-medium',
            msg.role === 'user' ? 'bg-primary' : 'bg-muted border border-border',
          ]"
        >
          <User v-if="msg.role === 'user'" class="w-4 h-4" />
          <Bot v-else class="w-4 h-4 text-foreground" />
        </div>

        <!-- Bubble + meta -->
        <div
          :class="[
            'max-w-[78%] space-y-1.5',
            msg.role === 'user' ? 'items-end' : 'items-start',
          ]"
        >
          <!-- Message bubble -->
          <div
            :class="[
              'px-4 py-3 rounded-2xl text-sm leading-relaxed',
              msg.role === 'user'
                ? 'bg-primary text-primary-foreground rounded-tr-sm whitespace-pre-wrap'
                : 'bg-card border border-border text-foreground rounded-tl-sm chat-markdown',
            ]"
          >
            <template v-if="msg.role === 'user'">{{ msg.content }}</template>
            <div v-else v-html="renderMarkdown(msg.content)" />
          </div>

          <!-- Tool calls disclosure -->
          <template v-if="msg.tools_called && msg.tools_called.length > 0">
            <div class="space-y-1">
              <button
                class="flex items-center gap-1.5 text-xs text-muted-foreground hover:text-foreground transition-colors"
                @click="toggleToolExpand(idx)"
              >
                <Calendar class="w-3.5 h-3.5" />
                {{ msg.tools_called.length }} dữ liệu hệ thống đã tra
                <ChevronDown v-if="!expandedTools.has(idx)" class="w-3.5 h-3.5" />
                <ChevronUp v-else class="w-3.5 h-3.5" />
              </button>

              <div v-if="expandedTools.has(idx)" class="space-y-2">
                <Card
                  v-for="tc in msg.tools_called"
                  :key="tc.tool"
                  class="bg-muted/40 border-border/50"
                >
                  <CardHeader class="pb-1 pt-3 px-3">
                    <CardTitle class="text-xs flex items-center gap-1.5 text-muted-foreground">
                      <Clock class="w-3.5 h-3.5" />
                      {{ toolLabel(tc.tool) }}
                    </CardTitle>
                  </CardHeader>
                  <CardContent class="px-3 pb-3">
                    <pre class="text-xs text-muted-foreground overflow-x-auto whitespace-pre-wrap break-all">{{ JSON.stringify(tc.result, null, 2) }}</pre>
                  </CardContent>
                </Card>
              </div>
            </div>
          </template>

          <!-- Meta row: time · KB badge · model · feedback buttons -->
          <div class="flex items-center gap-2 flex-wrap">
            <span class="text-xs text-muted-foreground/60">{{ formatTime(msg.timestamp) }}</span>

            <Badge
              v-if="msg.kb_docs_used && msg.kb_docs_used > 0"
              variant="secondary"
              class="text-xs px-1.5 py-0"
            >
              {{ msg.kb_docs_used }} tài liệu KB
            </Badge>

            <Badge
              v-if="msg.model_used"
              variant="outline"
              class="text-xs px-1.5 py-0 font-mono"
            >
              {{ msg.model_used }}
            </Badge>

            <!-- Feedback: only for assistant messages that have a log_id -->
            <template v-if="msg.role === 'assistant' && msg.log_id">
              <!-- Already rated -->
              <template v-if="msg.feedback && !msg.showFeedbackComment">
                <span
                  :class="[
                    'text-xs flex items-center gap-1',
                    msg.feedback === 'up' ? 'text-emerald-600' : 'text-red-500',
                  ]"
                >
                  <ThumbsUp v-if="msg.feedback === 'up'" class="w-3.5 h-3.5" />
                  <ThumbsDown v-else class="w-3.5 h-3.5" />
                  {{ msg.feedback === 'up' ? 'Đã đánh giá tốt' : 'Đã gửi phản hồi' }}
                </span>
              </template>

              <!-- Not yet rated -->
              <template v-else-if="!msg.feedback">
                <div class="flex items-center gap-0.5">
                  <button
                    class="p-1 rounded hover:bg-emerald-100 hover:text-emerald-600 text-muted-foreground/50 transition-colors"
                    title="Câu trả lời hữu ích"
                    :disabled="msg.feedbackSubmitting"
                    @click="submitFeedback(msg, 'up')"
                  >
                    <ThumbsUp class="w-3.5 h-3.5" />
                  </button>
                  <button
                    class="p-1 rounded hover:bg-red-100 hover:text-red-500 text-muted-foreground/50 transition-colors"
                    title="Câu trả lời chưa đúng"
                    :disabled="msg.feedbackSubmitting"
                    @click="submitFeedback(msg, 'down')"
                  >
                    <ThumbsDown class="w-3.5 h-3.5" />
                  </button>
                </div>
              </template>
            </template>
          </div>

          <!-- Thumbs-down comment box -->
          <div
            v-if="msg.showFeedbackComment"
            class="mt-1 bg-red-50 border border-red-200 rounded-xl p-3 space-y-2 max-w-sm"
          >
            <div class="flex items-center justify-between">
              <p class="text-xs font-medium text-red-700 flex items-center gap-1.5">
                <MessageSquareMore class="w-3.5 h-3.5" />
                Bạn muốn góp ý thêm? (tuỳ chọn)
              </p>
              <button
                class="text-red-400 hover:text-red-600"
                @click="cancelDownFeedback(msg)"
              >
                <X class="w-3.5 h-3.5" />
              </button>
            </div>
            <Textarea
              v-model="msg.feedbackComment"
              placeholder="Câu trả lời thiếu thông tin, sai dữ liệu, không rõ ràng..."
              class="text-xs min-h-[64px] resize-none border-red-200 focus:ring-red-300"
            />
            <div class="flex justify-end gap-2">
              <Button
                size="sm"
                variant="ghost"
                class="h-7 text-xs text-red-500 hover:text-red-700"
                @click="cancelDownFeedback(msg)"
              >
                Bỏ qua
              </Button>
              <Button
                size="sm"
                class="h-7 text-xs bg-red-500 hover:bg-red-600 text-white"
                :disabled="msg.feedbackSubmitting"
                @click="confirmDownFeedback(msg)"
              >
                <Loader2 v-if="msg.feedbackSubmitting" class="w-3 h-3 mr-1 animate-spin" />
                Gửi phản hồi
              </Button>
            </div>
          </div>
        </div>
      </div>

      <!-- Typing indicator -->
      <div v-if="isLoading" class="flex gap-3">
        <div class="w-8 h-8 rounded-full bg-muted border border-border flex items-center justify-center">
          <Bot class="w-4 h-4 text-foreground" />
        </div>
        <div class="bg-card border border-border rounded-2xl rounded-tl-sm px-4 py-3">
          <div class="flex gap-1 items-center">
            <span class="w-1.5 h-1.5 bg-muted-foreground/50 rounded-full animate-bounce [animation-delay:0ms]" />
            <span class="w-1.5 h-1.5 bg-muted-foreground/50 rounded-full animate-bounce [animation-delay:150ms]" />
            <span class="w-1.5 h-1.5 bg-muted-foreground/50 rounded-full animate-bounce [animation-delay:300ms]" />
          </div>
        </div>
      </div>
    </div>

    <!-- Input -->
    <div class="px-4 py-3 border-t border-border bg-card">
      <div class="flex gap-2 items-end">
        <Textarea
          v-model="inputText"
          aria-label="Nhập câu hỏi" placeholder="Hỏi về quy định hoặc hội thoại"
          class="flex-1 min-h-[44px] max-h-[120px] resize-none text-sm"
          :disabled="isLoading"
          @keydown="handleKeydown"
        />
        <Button
          :disabled="!inputText.trim() || isLoading"
          class="h-11 w-11 p-0 shrink-0"
          @click="sendMessage()"
        >
          <Loader2 v-if="isLoading" class="w-4 h-4 animate-spin" />
          <Send v-else class="w-4 h-4" />
        </Button>
      </div>
      <p class="text-xs text-muted-foreground/50 mt-1.5 text-center">
        Trợ lý nội bộ — thông tin từ hệ thống và tài liệu của tổ chức
      </p>
    </div>
  </div>
</template>
