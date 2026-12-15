<script setup lang="ts">
import {
  computed,
  nextTick,
  onMounted,
  reactive,
  ref,
} from 'vue';

import {
  AlertCircle,
  AlertTriangle,
  ArrowUpRight,
  BarChart3,
  ChevronDown,
  ChevronUp,
  Download,
  Loader2,
  MessageSquareMore,
  Send,
  SquarePen,
  ThumbsDown,
  ThumbsUp,
  X,
} from 'lucide-vue-next';
import { toast } from 'vue-sonner';

import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuTrigger,
} from '@/components/ui/dropdown-menu';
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

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000/api/v1';

// ─── Types ────────────────────────────────────────────────────────────────────

interface ToolCallResult {
  tool: string;
  result: Record<string, unknown>;
}

type FeedbackRating = 'up' | 'down' | null;
type AgentMode = 'ops' | 'legal' | 'auto';

interface ChatMessage {
  role: 'user' | 'assistant';
  content: string;
  agent_used?: string;
  tools_called?: ToolCallResult[];
  kb_docs_used?: number;
  model_used?: string;
  has_disclaimer?: boolean;
  timestamp: Date;
  log_id?: string;
  feedback?: FeedbackRating;
  showFeedbackComment?: boolean;
  feedbackComment?: string;
  feedbackSubmitting?: boolean;
}

// ─── State ────────────────────────────────────────────────────────────────────

const messages = ref<ChatMessage[]>([]);
const inputText = ref('');
const isLoading = ref(false);
/** Nội dung đang stream — cập nhật từng chunk để UI có hiệu ứng viết chữ */
const streamingContent = ref('');
const messagesContainer = ref<HTMLElement | null>(null);
const expandedTools = ref<Set<number>>(new Set());
const agentMode = ref<AgentMode>('auto');

const OPS_QUICK_PROMPTS = [
  { label: 'Doanh thu tháng này', text: 'Doanh thu tháng này là bao nhiêu?' },
  { label: 'Lợi nhuận ước tính', text: 'Ước tính lợi nhuận gộp tháng này với tỷ lệ giá vốn 60%' },
  { label: 'Tổng nhân sự', text: 'Tổng hợp nhân sự và ca làm hiện tại' },
  { label: 'Quỹ lương tuần này', text: 'Ước tính quỹ lương tuần này với đơn giá 50.000đ/giờ' },
  { label: 'Tổng sản phẩm', text: 'Có bao nhiêu sản phẩm đang hoạt động?' },
  { label: 'Tìm sản phẩm theo mô tả', text: 'Liệt kê các sản phẩm laptop gaming (hoặc mô tả khác) có trong kho' },
  { label: 'Cảnh báo bất thường', text: 'Có cảnh báo bất thường nào không?' },
  { label: 'Đơn chờ duyệt', text: 'Đơn nào chờ duyệt lâu nhất?' },
  { label: 'So sánh doanh thu tuần', text: 'Doanh thu tuần này so với tuần trước thế nào?' },
  { label: 'Deadline thuế sắp tới', text: 'Các deadline thuế sắp đến trong 30 ngày tới là gì?' },
];

const LEGAL_QUICK_PROMPTS = [
  { label: 'Quy định thương mại điện tử', text: 'Các quy định pháp lý cơ bản cho sàn thương mại điện tử là gì?' },
  { label: 'Thuế GTGT online', text: 'Quy định về thuế GTGT cho bán hàng online như thế nào?' },
  { label: 'Hợp đồng lao động', text: 'Hợp đồng lao động theo Bộ luật Lao động hiện hành cần những điều khoản gì?' },
  { label: 'Bảo vệ dữ liệu khách hàng', text: 'Quy định về bảo vệ dữ liệu cá nhân khách hàng trong e-commerce?' },
];

const agentModes: { value: AgentMode; label: string }[] = [
  { value: 'auto', label: 'Tự động' },
  { value: 'ops', label: 'Vận hành' },
  { value: 'legal', label: 'Pháp lý' },
];
const quickPrompts = computed(() => agentMode.value === 'legal' ? LEGAL_QUICK_PROMPTS : OPS_QUICK_PROMPTS);
const featuredPrompts = computed(() => agentMode.value === 'legal'
  ? LEGAL_QUICK_PROMPTS.slice(0, 3)
  : [OPS_QUICK_PROMPTS[0]!, OPS_QUICK_PROMPTS[7]!, OPS_QUICK_PROMPTS[4]!]);
const morePrompts = computed(() => quickPrompts.value.filter(prompt => !featuredPrompts.value.includes(prompt)));

function selectPrompt(text: string, event: MouseEvent) {
  const button = event.currentTarget as HTMLElement;
  button.closest('details')?.removeAttribute('open');
  void sendMessage(text);
}

// ─── Helpers ─────────────────────────────────────────────────────────────────

async function scrollToBottom() {
  await nextTick();
  if (messagesContainer.value) {
    messagesContainer.value.scrollTop = messagesContainer.value.scrollHeight;
  }
}

/** True nếu đây là tin nhắn assistant cuối và đang stream — dùng để hiển thị streamingContent + cursor */
function isStreamingLast(idx: number): boolean {
  if (!isLoading.value || messages.value.length === 0) return false;
  const last = messages.value[messages.value.length - 1];
  return idx === messages.value.length - 1 && last?.role === 'assistant';
}

function formatTime(date: Date): string {
  return date.toLocaleTimeString('vi-VN', { hour: '2-digit', minute: '2-digit' });
}

function formatToolValue(value: unknown): string {
  if (value == null) return '—';
  if (typeof value === 'number') return value.toLocaleString('vi-VN');
  if (typeof value === 'boolean') return value ? 'Có' : 'Không';
  if (Array.isArray(value)) return value.map(formatToolValue).join(', ') || '—';
  if (typeof value === 'object') return Object.entries(value)
    .map(([key, item]) => key.replace(/_/g, ' ') + ' · ' + formatToolValue(item)).join('\n') || '—';
  return String(value);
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
    get_sales_summary: 'Doanh thu & Đơn hàng',
    calculate_profit: 'Ước tính giá nhập và lợi nhuận',
    order_approval_queue: 'Đơn chờ duyệt tại shop',
    get_staff_summary: 'Tổng hợp Nhân sự',
    calculate_staff_payroll: 'Ước tính Quỹ lương',
    get_product_summary: 'Tổng hợp Sản phẩm',
    search_products_by_description: 'Tìm sản phẩm theo mô tả',
    get_anomaly_alerts: 'Cảnh báo Bất thường',
    get_upcoming_tax_deadlines: 'Deadline Thuế',
    get_org_comparison: 'So sánh Tổ chức',
  };
  return labels[toolName] || toolName;
}

const vnd = new Intl.NumberFormat('vi-VN', { style: 'currency', currency: 'VND' })
function reportAmount(value: unknown) {
  return typeof value === 'number' && Number.isFinite(value) ? vnd.format(value) : 'Chưa đủ dữ liệu'
}

function queueRows(value: unknown) {
  return Array.isArray(value) ? value.filter((item): item is { id: string; submitted_at: string } => (
    item && typeof item.id === 'string' && /^[\da-f-]{36}$/i.test(item.id) && typeof item.submitted_at === 'string'
  )) : []
}

function queueTime(timestamp: string) {
  const date = new Date(timestamp)
  return Number.isNaN(date.getTime()) ? timestamp : date.toLocaleString('vi-VN', { dateStyle: 'short', timeStyle: 'short' })
}

function setAgentMode(mode: AgentMode) {
  agentMode.value = mode;
}

// ─── Feedback ─────────────────────────────────────────────────────────────────

async function submitFeedback(msg: ChatMessage, rating: 'up' | 'down') {
  if (!msg.log_id || msg.feedback) return;
  if (rating === 'down') {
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
    await apiClient.post('/admin-chat/feedback', {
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

  isLoading.value = true;
  inputText.value = '';

  const userMsg: ChatMessage = {
    role: 'user',
    content,
    timestamp: new Date(),
  };
  messages.value.push(userMsg);
  await scrollToBottom();

  // Create assistant message immediately so we can stream content into it
  const assistantMsg = reactive<ChatMessage>({
    role: 'assistant',
    content: '',
    timestamp: new Date(),
    agent_used: undefined,
    tools_called: [],
    kb_docs_used: 0,
    model_used: undefined,
    has_disclaimer: false,
    log_id: undefined,
    feedback: null,
    showFeedbackComment: false,
    feedbackComment: '',
    feedbackSubmitting: false,
  });
  messages.value.push(assistantMsg);
  await scrollToBottom();

  streamingContent.value = '';
  try {
    const history = messages.value
      .slice(0, -1)
      .filter((m) => m.role === 'user' || m.role === 'assistant')
      .map((m) => ({
        role: m.role,
        content: m.content,
      }));

    const payload = {
      message: content,
      history,
      agent: agentMode.value,
    };

    // Use fetch + ReadableStream to consume SSE from /admin-chat/stream
    const headers: Record<string, string> = {
      'Content-Type': 'application/json',
    };
    const token = localStorage.getItem('auth_token');
    if (token) {
      headers.Authorization = `Bearer ${token}`;
    }
    const currentOrgId = localStorage.getItem('current_org_id');
    if (currentOrgId) {
      headers['X-Organization-Id'] = currentOrgId;
    }

    const response = await fetch(`${API_BASE_URL}/admin-chat/stream`, {
      method: 'POST',
      headers,
      body: JSON.stringify(payload),
    });

    if (!response.ok || !response.body) {
      throw new Error(`HTTP ${response.status}`);
    }

    const reader = response.body.getReader();
    const decoder = new TextDecoder();
    let buffer = '';

    while (true) {
      const { done, value } = await reader.read();
      if (done) {
        // Flush remaining buffered data
        buffer += decoder.decode();
        break;
      }
      buffer += decoder.decode(value, { stream: true });

      // Parse SSE events separated by \n\n
      let idx;
       
      while ((idx = buffer.indexOf('\n\n')) !== -1) {
        const rawEvent = buffer.slice(0, idx).trim();
        buffer = buffer.slice(idx + 2);

        if (!rawEvent.startsWith('data:')) continue;
        const dataStr = rawEvent.slice(5).trim();
        if (!dataStr) continue;

        let evt: any;
        try {
          evt = JSON.parse(dataStr);
        } catch {
          continue;
        }

        if (evt.type === 'content' && typeof evt.text === 'string') {
          streamingContent.value += evt.text;
          assistantMsg.content = streamingContent.value;
          await nextTick();
          await scrollToBottom();
        } else if (evt.type === 'done') {
          assistantMsg.agent_used = evt.agent_used as AgentMode | undefined;
          assistantMsg.kb_docs_used = Number(evt.kb_docs_used) || 0;
          assistantMsg.model_used = typeof evt.model_used === 'string' ? evt.model_used : undefined;
          assistantMsg.has_disclaimer = Boolean(evt.has_disclaimer);
          assistantMsg.log_id = typeof evt.log_id === 'string' ? evt.log_id : undefined;
          if (Array.isArray(evt.tools_called)) {
            assistantMsg.tools_called = evt.tools_called as ToolCallResult[];
          }
          assistantMsg.content = streamingContent.value;
          streamingContent.value = '';
        } else if (evt.type === 'error' && typeof evt.text === 'string') {
          assistantMsg.content = streamingContent.value + `\n\nLỗi: ${evt.text}`;
          streamingContent.value = '';
        }

        await scrollToBottom();
      }
    }
  } catch (err: unknown) {
    console.error('Admin chat stream error:', err);
    assistantMsg.content =
      streamingContent.value ||
      'Lỗi: Không thể kết nối tới trợ lý Admin. Vui lòng thử lại hoặc kiểm tra cấu hình API key.';
    streamingContent.value = '';
  } finally {
    isLoading.value = false;
    streamingContent.value = '';
    await scrollToBottom();
  }
}

function handleKeydown(e: KeyboardEvent) {
  if (e.key === 'Enter' && !e.shiftKey && !e.isComposing) {
    e.preventDefault();
    sendMessage();
  }
}

function clearHistory() {
  if (isLoading.value) return;
  messages.value = [];
  expandedTools.value.clear();
}

// ─── Export buttons config ────────────────────────────────────────────────────
const exportButtons = [
  { key: 'sales_csv', type: 'sales', format: 'csv', period: 'this_month', label: 'Doanh thu CSV' },
  { key: 'sales_pdf', type: 'sales', format: 'pdf', period: 'this_month', label: 'Doanh thu PDF' },
  { key: 'payroll_csv', type: 'payroll', format: 'csv', period: 'this_week', label: 'Lương CSV' },
  { key: 'products_csv', type: 'products', format: 'csv', period: 'this_month', label: 'Sản phẩm CSV' },
];

// ─── Anomaly Alerts ───────────────────────────────────────────────────────────

interface AnomalyAlert {
  id: string;
  title: string;
  message: string;
  severity: 'warning' | 'critical';
  rule: string;
  detected_at: string;
}

const alerts = ref<AnomalyAlert[]>([]);
const alertsExpanded = ref(false);
const alertsLoading = ref(false);

async function loadAlerts() {
  alertsLoading.value = true;
  try {
    const { data } = await apiClient.get('/admin-chat/anomaly-alerts?limit=5');
    alerts.value = data.alerts || [];
  } catch {
    // Silently fail — alerts are non-critical
  } finally {
    alertsLoading.value = false;
  }
}

function dismissAlert(id: string) {
  alerts.value = alerts.value.filter((a) => a.id !== id);
}

// ─── Export Report ────────────────────────────────────────────────────────────

const exportLoading = ref<string | null>(null);

async function exportReport(type: string, format: string, period = 'this_month') {
  const key = `${type}_${format}`;
  exportLoading.value = key;
  try {
    const params = new URLSearchParams({ type, period, format });
    const resp = await apiClient.get(`/admin-chat/reports/export?${params}`, {
      responseType: 'blob',
    });
    const blob = new Blob([resp.data], {
      type: format === 'pdf' ? 'application/pdf' : 'text/csv',
    });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    const today = new Date().toISOString().slice(0, 10);
    a.download = `${type}_report_${period}_${today}.${format}`;
    a.click();
    URL.revokeObjectURL(url);
    toast.success(`Đã xuất báo cáo ${type} (${format.toUpperCase()})`);
  } catch {
    toast.error('Không thể xuất báo cáo. Vui lòng thử lại.');
  } finally {
    exportLoading.value = null;
  }
}

async function loadHistory() {
  try {
    const res = await apiClient.get('/admin-chat/history?limit=30')
    const items: Array<{
      id: string
      user_message: string
      assistant_reply: string
      agent: string
      tools_called: string[]
      model_used?: string
      feedback?: { rating: string }
      created_at: string
    }> = res.data
    if (!items || items.length === 0) return
    const historyMsgs: ChatMessage[] = []
    for (const item of items) {
      historyMsgs.push({
        role: 'user',
        content: item.user_message,
        timestamp: new Date(item.created_at),
      })
      historyMsgs.push({
        role: 'assistant',
        content: item.assistant_reply,
        agent_used: item.agent,
        tools_called: item.tools_called.map((t) => ({ tool: t, result: {} })),
        model_used: item.model_used,
        log_id: item.id,
        feedback: (item.feedback?.rating as FeedbackRating) ?? null,
        timestamp: new Date(item.created_at),
      })
    }
    if (!messages.value.length && !isLoading.value) messages.value = historyMsgs
  } catch {
    // History load failure is non-critical — keep welcome message
  }
}

onMounted(async () => {
  await loadHistory();
  loadAlerts();
  await scrollToBottom();
});
</script>

<template>
  <div class="flex h-full min-h-0 min-w-0 flex-col overflow-hidden bg-background font-manrope">
    <header class="shrink-0 border-b border-border bg-card px-4 py-3 sm:px-6">
      <div class="flex flex-wrap items-center justify-between gap-2">
        <h1 class="text-xl font-semibold sm:text-2xl">Trợ lý Admin</h1>
        <div class="flex flex-wrap items-center gap-1">
          <DropdownMenu>
            <DropdownMenuTrigger as-child>
              <Button variant="ghost" class="min-h-10 gap-2" :disabled="!!exportLoading">
                <Loader2 v-if="exportLoading" class="size-4 animate-spin" aria-hidden="true" />
                <Download v-else class="size-4" stroke-width="1.5" aria-hidden="true" />
                Xuất báo cáo
              </Button>
            </DropdownMenuTrigger>
            <DropdownMenuContent align="end">
              <DropdownMenuItem v-for="btn in exportButtons" :key="btn.key" @select="exportReport(btn.type, btn.format, btn.period)">
                {{ btn.label }}
              </DropdownMenuItem>
            </DropdownMenuContent>
          </DropdownMenu>
          <Button type="button" variant="outline" size="icon" class="size-10" aria-label="Cuộc trò chuyện mới" title="Cuộc trò chuyện mới"
            :disabled="isLoading || !messages.length" @click="clearHistory">
            <SquarePen class="size-4" stroke-width="1.5" aria-hidden="true" />
          </Button>
        </div>
      </div>

      <div class="mt-2 flex flex-wrap items-center gap-2">
        <div class="inline-flex max-w-full flex-wrap gap-0.5 rounded-lg border border-border bg-muted/40 p-0.5" role="group" aria-label="Chế độ trợ lý">
          <Button v-for="mode in agentModes" :key="mode.value" type="button" variant="ghost" class="min-h-9 px-2.5 text-sm"
            :class="agentMode === mode.value ? 'bg-card text-primary ring-1 ring-inset ring-border' : 'text-muted-foreground'"
            :aria-pressed="agentMode === mode.value" @click="setAgentMode(mode.value)">
            {{ mode.label }}
          </Button>
        </div>
        <details v-if="messages.length" class="relative ml-auto">
          <summary class="cursor-pointer rounded-md px-2 py-2 text-sm font-medium text-primary focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring">Câu hỏi gợi ý</summary>
          <div class="absolute right-0 z-20 mt-1 grid w-72 max-w-[calc(100vw-2rem)] gap-1 rounded-lg border border-border bg-card p-2 shadow-md">
            <button v-for="prompt in quickPrompts" :key="prompt.label" type="button" :disabled="isLoading"
              class="min-h-9 rounded-md px-2 py-1 text-left text-sm hover:bg-accent focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-inset focus-visible:ring-ring"
              @click="selectPrompt(prompt.text, $event)">
              {{ prompt.label }}
            </button>
          </div>
        </details>
      </div>
    </header>

    <div ref="messagesContainer" class="min-h-0 flex-1 overflow-y-auto overscroll-contain">
      <div class="mx-auto grid w-full min-w-0 max-w-4xl gap-5 px-4 py-4 sm:px-6 sm:py-6">
        <section v-if="alerts.length" class="overflow-hidden rounded-lg border border-border bg-card">
          <button type="button" :aria-expanded="alertsExpanded" aria-controls="assistant-alerts"
            class="flex min-h-10 w-full items-center gap-2 px-3 py-2 text-left text-sm font-medium hover:bg-muted/40 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-inset focus-visible:ring-ring"
            @click="alertsExpanded = !alertsExpanded">
            <AlertTriangle class="size-4 shrink-0 text-muted-foreground" stroke-width="1.5" aria-hidden="true" />
            <span class="flex-1">{{ alerts.length }} cảnh báo bất thường</span>
            <ChevronDown class="size-4 shrink-0 text-muted-foreground transition-transform motion-reduce:transition-none" :class="{ 'rotate-180': alertsExpanded }" aria-hidden="true" />
          </button>
          <div v-show="alertsExpanded" id="assistant-alerts" class="divide-y divide-border border-t border-border">
            <div v-for="alert in alerts" :key="alert.id" class="flex items-start gap-2 px-3 py-2">
              <div class="min-w-0 flex-1">
                <p class="break-words text-sm font-medium" :class="{ 'text-destructive': alert.severity === 'critical' }">{{ alert.title }}</p>
                <p class="mt-1 break-words text-xs text-muted-foreground">{{ alert.message }}</p>
              </div>
              <Button type="button" variant="ghost" size="icon" class="size-8 shrink-0" aria-label="Ẩn cảnh báo" @click="dismissAlert(alert.id)">
                <X class="size-4" aria-hidden="true" />
              </Button>
            </div>
            <Button type="button" variant="ghost" class="m-1 text-primary" :disabled="isLoading" @click="sendMessage('Cho tôi xem báo cáo cảnh báo bất thường gần nhất')">
              Hỏi về cảnh báo
            </Button>
          </div>
        </section>

        <section v-if="!messages.length" class="grid gap-4 py-4 sm:py-8" aria-labelledby="assistant-empty-title">
          <div class="grid gap-2">
            <span class="grid size-10 place-items-center rounded-lg bg-accent text-primary" aria-hidden="true">
              <MessageSquareMore class="size-5" stroke-width="1.5" />
            </span>
            <h2 id="assistant-empty-title" class="text-2xl font-semibold sm:text-3xl">Bạn muốn tra cứu gì?</h2>
          </div>
          <div class="grid gap-2 sm:grid-cols-3">
            <button v-for="prompt in featuredPrompts" :key="prompt.label" type="button"
              class="flex min-h-14 items-center justify-between gap-2 rounded-lg border border-border bg-card px-3 py-2 text-left text-sm font-medium transition-colors hover:bg-accent hover:text-primary focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring"
              @click="sendMessage(prompt.text)">
              {{ prompt.label }}
              <ArrowUpRight class="size-4 shrink-0 text-muted-foreground" stroke-width="1.5" aria-hidden="true" />
            </button>
          </div>
          <details v-if="morePrompts.length" class="text-sm">
            <summary class="inline-block cursor-pointer rounded-md px-1 py-1 font-medium text-primary focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring">
              Xem thêm câu hỏi
            </summary>
            <div class="mt-2 flex flex-wrap gap-2">
              <Button v-for="prompt in morePrompts" :key="prompt.label" type="button" variant="outline" class="min-h-10 whitespace-normal text-left" @click="sendMessage(prompt.text)">
                {{ prompt.label }}
              </Button>
            </div>
          </details>
        </section>

        <div v-else class="min-w-0 space-y-5" aria-label="Cuộc trò chuyện">
          <article v-for="(msg, idx) in messages" :key="idx"
            class="min-w-0 space-y-2"
            :class="msg.role === 'user' ? 'ml-auto max-w-[90%] sm:max-w-[75%]' : 'w-full'">
            <div class="flex flex-wrap items-center gap-x-2 gap-y-1 text-xs text-muted-foreground"
              :class="{ 'justify-end': msg.role === 'user' }">
              <span class="font-medium text-foreground">{{ msg.role === 'user' ? 'Bạn' : 'Trợ lý' }}</span>
              <time class="tabular-nums" :datetime="msg.timestamp.toISOString()">{{ formatTime(msg.timestamp) }}</time>
            </div>

            <div v-if="msg.role === 'user'" class="whitespace-pre-wrap break-words rounded-xl rounded-tr-sm border border-border bg-accent px-4 py-3 text-sm leading-relaxed">
              {{ msg.content }}
            </div>
            <div v-else-if="msg.content" class="chat-markdown min-w-0 break-words rounded-xl rounded-tl-sm border border-border bg-card px-4 py-3 text-sm leading-relaxed"
              v-html="renderMarkdown(msg.content)" />
            <p v-else-if="isStreamingLast(idx)" class="flex min-h-11 items-center gap-2 text-sm text-muted-foreground" role="status">
              <Loader2 class="size-4 animate-spin" aria-hidden="true" /> Đang xử lý câu hỏi
            </p>
            <p v-else-if="msg.tools_called?.length" class="text-sm text-muted-foreground">Xem kết quả tra cứu bên dưới</p>

          <!-- Disclaimer banner for legal answers -->
          <div
            v-if="msg.has_disclaimer && msg.agent_used === 'legal'"
            class="flex items-start gap-2 max-w-xl rounded-lg border border-border bg-muted/40 px-3 py-2 text-xs text-muted-foreground"
          >
            <AlertCircle class="w-3.5 h-3.5 shrink-0 mt-0.5 text-muted-foreground" />
            <span>Câu trả lời pháp lý — chỉ mang tính tham khảo, không thay thế tư vấn chuyên nghiệp.</span>
          </div>

          <!-- Tool calls disclosure -->
          <template v-if="msg.tools_called && msg.tools_called.length > 0">
            <div class="space-y-1">
              <button
                class="flex min-h-11 items-center gap-2 rounded-md px-2 text-sm font-medium text-muted-foreground hover:bg-muted hover:text-foreground transition-colors"
                type="button"
                :aria-expanded="expandedTools.has(idx)"
                @click="toggleToolExpand(idx)"
              >
                <BarChart3 class="w-3.5 h-3.5" />
                Dữ liệu đã tra cứu ({{ msg.tools_called.length }})
                <ChevronDown v-if="!expandedTools.has(idx)" class="w-3.5 h-3.5" />
                <ChevronUp v-else class="w-3.5 h-3.5" />
              </button>

              <div v-if="expandedTools.has(idx)" class="space-y-2">
                <Card
                  v-for="(tc, index) in msg.tools_called"
                  :key="tc.tool + '-' + index"
                  class="bg-muted/40 border-border/50"
                >
                  <CardHeader class="pb-1 pt-3 px-3">
                    <CardTitle class="text-xs flex items-center gap-1.5 text-muted-foreground">
                      <BarChart3 class="w-3.5 h-3.5" />
                      {{ toolLabel(tc.tool) }}
                    </CardTitle>
                  </CardHeader>
                  <CardContent class="px-3 pb-3">
                    <template v-if="tc.tool === 'order_approval_queue'">
                      <ul v-if="queueRows(tc.result.drafts).length" class="divide-y text-sm">
                        <li v-for="draft in queueRows(tc.result.drafts)" :key="draft.id" class="flex min-h-11 flex-wrap items-center justify-between gap-2 py-2">
                          <RouterLink :to="{ name: 'orders', query: { draft: draft.id } }" class="font-medium text-primary underline underline-offset-4">Nháp {{ draft.id.slice(0, 8) }}</RouterLink>
                          <time :datetime="draft.submitted_at" class="text-xs text-muted-foreground tabular-nums">{{ queueTime(draft.submitted_at) }}</time>
                        </li>
                      </ul>
                      <p v-else class="text-sm text-muted-foreground">{{ Array.isArray(tc.result.drafts) ? 'Shop chưa có đơn chờ duyệt.' : 'Chi tiết chỉ có trong lượt tra cứu trực tiếp.' }}</p>
                    </template>
                    <template v-else-if="tc.tool === 'get_sales_summary' || tc.tool === 'calculate_profit'">
                      <p v-if="tc.result.period_start && tc.result.period_end" class="mb-2 text-xs text-muted-foreground tabular-nums">{{ tc.result.period_start }} – {{ tc.result.period_end }}</p>
                      <dl class="grid grid-cols-[minmax(0,1fr)_auto] gap-x-3 gap-y-2 text-sm tabular-nums">
                        <dt>Doanh thu đã xác nhận</dt><dd class="text-right font-semibold">{{ reportAmount(tc.result.confirmed_revenue) }}</dd>
                        <template v-if="tc.tool === 'calculate_profit'">
                          <dt>Giá nhập ước tính</dt><dd class="text-right">{{ reportAmount(tc.result.estimated_cogs) }}</dd>
                          <dt>Lợi nhuận gộp ước tính</dt><dd class="text-right">{{ reportAmount(tc.result.gross_profit) }}</dd>
                        </template>
                      </dl>
                      <p v-if="tc.result.disclaimer" class="mt-3 text-xs leading-relaxed text-muted-foreground">{{ tc.result.disclaimer }}</p>
                    </template>
                    <template v-else-if="tc.tool === 'search_products_by_description' && Array.isArray((tc.result as any)?.products) && (tc.result as any).products.length > 0">
                      <p class="text-xs text-muted-foreground mb-2">
                        Tìm theo: «{{ (tc.result as any).query }}» — {{ (tc.result as any).total }} sản phẩm
                      </p>
                      <div class="grid grid-cols-1 sm:grid-cols-2 gap-2">
                        <div
                          v-for="p in (tc.result as any).products"
                          :key="p.id"
                          class="flex gap-2 rounded-lg border border-border/70 bg-background p-2 text-left"
                        >
                          <div class="shrink-0 w-14 h-14 rounded-md overflow-hidden bg-muted">
                            <img
                              v-if="p.images && p.images[0]"
                              :src="p.images[0]"
                              :alt="p.name"
                              class="w-full h-full object-cover"
                            />
                            <div v-else class="w-full h-full flex items-center justify-center text-muted-foreground text-xs">
                              N/A
                            </div>
                          </div>
                          <div class="min-w-0 flex-1">
                            <p class="text-xs font-medium text-foreground truncate" :title="p.name">{{ p.name }}</p>
                            <p v-if="p.description" class="text-[11px] text-muted-foreground line-clamp-2">{{ p.description }}</p>
                            <p class="text-[11px] text-muted-foreground/80 mt-0.5">{{ (p.similarity * 100).toFixed(0) }}% liên quan</p>
                          </div>
                        </div>
                      </div>
                    </template>
                    <!-- Tìm sản phẩm nhưng không có kết quả / lỗi -->
                    <template v-else-if="tc.tool === 'search_products_by_description'">
                      <p class="text-xs text-muted-foreground">
                        {{ (tc.result as any)?.error || 'Không tìm thấy sản phẩm phù hợp với mô tả.' }}
                      </p>
                      <p v-if="(tc.result as any)?.query" class="text-[11px] text-muted-foreground/80 mt-1">Tìm theo: «{{ (tc.result as any).query }}»</p>
                    </template>
                    <!-- Các tool khác: key-value -->
                    <template v-else>
                      <div class="space-y-1 text-xs">
                        <div
                          v-for="(val, key) in tc.result"
                          :key="key"
                          class="grid min-w-0 grid-cols-[minmax(0,1fr)_minmax(0,1.5fr)] gap-3 text-muted-foreground"
                        >
                          <span class="min-w-0 break-words font-medium capitalize">{{ String(key).replace(/_/g, ' ') }}</span>
                          <span class="min-w-0 break-words text-right tabular-nums">{{ formatToolValue(val) }}</span>
                        </div>
                      </div>
                    </template>
                  </CardContent>
                </Card>
              </div>
            </div>
          </template>

          <!-- Meta row -->
          <div class="flex items-center gap-2 flex-wrap">

            <span v-if="msg.agent_used" class="text-xs text-muted-foreground">{{ msg.agent_used === 'legal' ? 'Pháp lý' : 'Vận hành' }}</span>
            <span v-if="msg.kb_docs_used" class="text-xs text-muted-foreground">{{ msg.kb_docs_used }} tài liệu tham chiếu</span>
            <span v-if="msg.model_used" class="break-all text-xs text-muted-foreground">{{ msg.model_used }}</span>

            <!-- Feedback buttons -->
            <template v-if="msg.role === 'assistant' && msg.log_id">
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
              <template v-else-if="!msg.feedback">
                <div class="flex items-center gap-0.5">
                  <button
                    class="p-1 rounded hover:bg-emerald-100 hover:text-emerald-600 text-muted-foreground/50 transition-colors"
                    aria-label="Câu trả lời hữu ích" title="Câu trả lời hữu ích"
                    :disabled="msg.feedbackSubmitting"
                    @click="submitFeedback(msg, 'up')"
                  >
                    <ThumbsUp class="w-3.5 h-3.5" />
                  </button>
                  <button
                    class="p-1 rounded hover:bg-red-100 hover:text-red-500 text-muted-foreground/50 transition-colors"
                    aria-label="Câu trả lời chưa đúng" title="Câu trả lời chưa đúng"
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
            class="mt-1 max-w-md space-y-2 rounded-lg border border-border bg-card p-3"
          >
            <div class="flex items-center justify-between">
              <p class="text-xs font-medium text-foreground flex items-center gap-1.5">
                <MessageSquareMore class="w-3.5 h-3.5" />
                Bạn muốn góp ý thêm? (tuỳ chọn)
              </p>
              <button
                class="text-muted-foreground hover:text-foreground"
                aria-label="Đóng phần góp ý"
                @click="cancelDownFeedback(msg)"
              >
                <X class="w-3.5 h-3.5" />
              </button>
            </div>
            <Textarea
              v-model="msg.feedbackComment"
              placeholder="Câu trả lời thiếu thông tin, sai dữ liệu, không rõ ràng..."
              class="min-h-16 resize-y text-sm"
            />
            <div class="flex justify-end gap-2">
              <Button
                size="sm"
                variant="ghost"
                class="min-h-9"
                @click="cancelDownFeedback(msg)"
              >
                Bỏ qua
              </Button>
              <Button
                size="sm"
                class="min-h-9"
                :disabled="msg.feedbackSubmitting"
                @click="confirmDownFeedback(msg)"
              >
                <Loader2 v-if="msg.feedbackSubmitting" class="w-3 h-3 mr-1 animate-spin" />
                Gửi phản hồi
              </Button>
            </div>
          </div>
          </article>
        </div>
      </div>
    </div>

    <footer class="shrink-0 border-t border-border bg-card px-4 py-3 sm:px-6">
      <form class="mx-auto flex w-full min-w-0 max-w-4xl items-end gap-2" @submit.prevent="sendMessage()">
        <Textarea v-model="inputText" aria-label="Câu hỏi cho Trợ lý Admin" rows="1"
          :placeholder="agentMode === 'legal' ? 'Nhập câu hỏi pháp lý' : 'Nhập câu hỏi cho trợ lý'"
          class="max-h-[120px] min-h-11 flex-1 resize-y text-sm" @keydown="handleKeydown" />
        <Button type="submit" :disabled="!inputText.trim() || isLoading" class="min-h-11 shrink-0 gap-2" aria-label="Gửi câu hỏi">
          <Loader2 v-if="isLoading" class="size-4 animate-spin" aria-hidden="true" />
          <Send v-else class="size-4" stroke-width="1.5" aria-hidden="true" />
          Gửi
        </Button>
      </form>
    </footer>
  </div>
</template>

<style scoped>
.chat-markdown :deep(pre),
.chat-markdown :deep(table) {
  display: block;
  max-width: 100%;
  overflow-x: auto;
}
.chat-markdown :deep(img) {
  max-width: 100%;
  height: auto;
}
</style>
