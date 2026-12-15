<template>
  <SettingsLayout title="Kịch bản AI">
    <div class="flex h-full flex-col">
      <!-- Toolbar -->
      <div class="flex shrink-0 flex-wrap items-center justify-between gap-3 border-b bg-card px-6 py-3">
        <div>
          <h1 class="text-base font-semibold text-foreground">Kịch bản AI</h1>
          <p class="mt-0.5 text-xs text-muted-foreground">
            Mỗi ý định = 1 kịch bản. AI tự chọn đúng kịch bản theo từng tình huống.
          </p>
        </div>
        <div class="flex w-full flex-wrap items-center gap-3 sm:w-auto">
          <div class="flex flex-wrap items-center gap-2">
            <button
              v-for="tab in typeTabs"
              :key="tab.value"
              type="button"
              class="rounded-full px-3 py-1 text-xs font-medium transition-colors"
              :class="activeTab === tab.value
                ? 'bg-accent text-accent-foreground'
                : 'bg-muted text-muted-foreground hover:bg-accent hover:text-accent-foreground'"
              :aria-pressed="activeTab === tab.value"
              @click="selectTab(tab.value)"
            >
              {{ tab.label }}
            </button>
          </div>
          <Button
            v-if="activeTab !== 'system'"
            type="button"
            class="h-11 w-full sm:h-10 sm:w-auto"
            :disabled="loading || loadFailed"
            aria-controls="prompt-intent-picker"
            :aria-expanded="showIntentPicker"
            @click="showIntentPicker = !showIntentPicker"
          >
            <Plus class="size-4" :stroke-width="1.5" aria-hidden="true" />
            Thêm kịch bản
          </Button>
        </div>
      </div>

      <!-- Card grid -->
      <div class="flex-1 overflow-y-auto bg-background p-6">
        <div v-if="loading" class="flex items-center justify-center py-20">
          <Loader2 class="h-6 w-6 animate-spin text-muted-foreground" />
        </div>

        <div v-else-if="loadFailed" class="flex flex-wrap items-center gap-3" role="alert">
          <p class="text-sm text-muted-foreground">Không tải được danh sách kịch bản.</p>
          <AppButton size="sm" variant="secondary" @click="loadPrompts">Thử lại</AppButton>
        </div>

        <div v-else>
          <section v-show="showIntentPicker" id="prompt-intent-picker" class="mb-4 rounded-xl border bg-card p-4" aria-label="Chọn ý định để thêm kịch bản">
            <template v-if="missingIntents.length">
              <h2 class="mb-3 text-sm font-semibold text-foreground">Chọn ý định chưa có kịch bản</h2>
              <div class="flex flex-wrap gap-2">
                <AppButton v-for="intent in missingIntents" :key="intent.slug" size="sm" variant="secondary" @click="openCardSidebar(intent)">
                  {{ intent.label }}
                </AppButton>
              </div>
            </template>
            <p v-else class="text-sm text-muted-foreground" role="status">
              Tất cả ý định đã có kịch bản. Chọn một kịch bản bên dưới để chỉnh sửa.
            </p>
          </section>
          <!-- Intent cards grid -->
          <div class="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4">
            <div
              v-for="intent in visibleIntents"
              :key="intent.slug"
              class="group relative flex cursor-pointer flex-col overflow-hidden rounded-xl border border-border bg-card shadow-sm transition-colors hover:border-primary/50"
              @click="openCardSidebar(intent)"
            >
              <!-- Card header -->
              <div class="p-4">
                <p class="pr-4 text-sm font-semibold text-foreground">{{ intent.label }}</p>
                <p class="mt-0.5 line-clamp-2 text-[11px] leading-relaxed text-muted-foreground">{{ intent.description }}</p>
              </div>

              <!-- Prompt status -->
              <div class="border-t border-border px-4 py-3">
                <template v-if="getPromptForIntent(intent.slug)">
                  <div class="flex items-center justify-between gap-2">
                    <span class="min-w-0 text-[11px] font-medium text-muted-foreground">
                      {{ getPromptForIntent(intent.slug)?.name }}
                    </span>
                    <div class="flex shrink-0 items-center gap-1 text-[10px] text-muted-foreground">
                      <BarChart2 class="h-3 w-3" />
                      {{ usageMap[getPromptForIntent(intent.slug)!.id]?.used_count ?? 0 }}
                    </div>
                  </div>
                  <p v-if="getPromptForIntent(intent.slug)?.template" class="mt-1.5 line-clamp-2 font-mono text-[10px] text-muted-foreground">
                    {{ getPromptForIntent(intent.slug)?.template }}
                  </p>
                </template>
                <template v-else>
                  <div class="flex items-center gap-1.5">
                    <span class="text-[11px] text-muted-foreground">Chưa có kịch bản</span>
                    <Plus class="ml-auto h-3.5 w-3.5 text-muted-foreground group-hover:text-primary" />
                  </div>
                </template>
              </div>

              <!-- Edit overlay indicator -->
              <div class="absolute right-3 top-3 opacity-0 transition-opacity group-hover:opacity-100">
                <Pencil class="h-3.5 w-3.5 text-muted-foreground" />
              </div>
            </div>
          </div>

          <!-- System prompt special card (only in system tab) -->
          <div v-if="activeTab === 'system' || activeTab === 'all'" class="mt-6">
            <p class="mb-3 text-xs font-semibold uppercase tracking-wider text-muted-foreground">Kịch bản hệ thống mặc định</p>
            <div
              class="cursor-pointer rounded-xl border border-border bg-card p-4 shadow-sm transition-colors hover:border-primary/50"
              @click="openSystemDefault()"
            >
              <div class="flex items-start gap-3">
                <div class="min-w-0 flex-1">
                  <div class="flex items-center gap-2">
                    <p class="text-sm font-semibold text-foreground">Kịch bản hệ thống mặc định</p>
                    <span v-if="systemDefaultPrompt" class="rounded-full bg-accent px-2 py-0.5 text-[10px] font-semibold text-accent-foreground">Mặc định</span>
                  </div>
                  <p class="mt-0.5 text-[11px] text-muted-foreground">
                    Luôn áp dụng cho mọi cuộc trò chuyện. Định nghĩa vai trò & tính cách AI.
                  </p>
                  <p v-if="systemDefaultPrompt" class="mt-1.5 line-clamp-1 font-mono text-[10px] text-muted-foreground">
                    {{ systemDefaultPrompt.template }}
                  </p>
                  <p v-else class="mt-1.5 text-[11px] text-muted-foreground">Chưa có kịch bản hệ thống mặc định</p>
                </div>
                <Pencil class="h-3.5 w-3.5 shrink-0 text-muted-foreground" />
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>

    <!-- Edit/Create Sidebar -->
    <Sheet v-model:open="showSidebar">
      <SheetContent side="right" class="w-[820px] sm:w-[900px] sm:max-w-none p-0 overflow-y-auto">
        <div class="flex h-full flex-col">
          <!-- Header -->
          <div class="border-b px-5 py-4">
            <div class="flex items-center gap-3">
              <div class="min-w-0">
                <h3 class="font-semibold text-foreground">
                  {{ editingPrompt ? 'Chỉnh sửa kịch bản' : 'Tạo kịch bản' }}
                  <span v-if="currentIntentMeta" class="font-normal text-muted-foreground"> — {{ currentIntentMeta.label }}</span>
                </h3>
                <p class="text-xs text-muted-foreground">{{ currentIntentMeta?.description }}</p>
              </div>
            </div>
          </div>

          <div class="flex-1 space-y-4 overflow-y-auto px-5 py-4">
            <!-- Context box: ví dụ câu hỏi + phong cách trả lời -->
            <div v-if="currentIntentMeta" class="rounded-lg bg-background p-3 text-xs text-muted-foreground space-y-1.5">
              <p><span class="font-medium text-muted-foreground">Ví dụ khách hỏi:</span> "{{ currentIntentMeta.exampleUserMessage }}"</p>
              <p><span class="font-medium text-muted-foreground">Phong cách trả lời:</span> {{ currentIntentMeta.exampleAssistantStyle }}</p>
            </div>

            <!-- AI generation helper -->
            <div class="rounded-lg border border-primary/20 bg-primary/5 p-3">
              <div class="mb-2 flex items-center gap-1.5">
                <Sparkles class="h-3.5 w-3.5 text-primary" />
                <span class="text-xs font-semibold text-primary">Tạo nhanh bằng AI</span>
              </div>
              <div class="flex gap-2">
                <Input
                  v-model="aiDescription"
                  class="text-xs"
                  :placeholder="`VD: ${currentIntentMeta?.exampleAssistantStyle || 'Mô tả kịch bản bạn muốn...'}`"
                  @keyup.enter="generateWithAI"
                />
                <AppButton variant="primary" size="sm" :disabled="!aiDescription || generatingAI" @click="generateWithAI">
                  <Loader2 v-if="generatingAI" class="h-3.5 w-3.5 animate-spin" />
                  <Sparkles v-else class="h-3.5 w-3.5" />
                  {{ generatingAI ? 'Đang tạo...' : 'Tạo AI' }}
                </AppButton>
              </div>
            </div>


            <!-- Template editor with variable highlight -->
            <div class="space-y-1">
              <div class="flex items-center justify-between">
                <span class="text-xs font-medium text-secondary-foreground">Nội dung kịch bản</span>
                <span class="text-[10px] text-indigo-500">
                  <span class="rounded bg-indigo-50 px-1 font-mono text-indigo-600">{biến}</span> được highlight tự động
                </span>
              </div>
              <PromptTextarea
                v-model="promptForm.template"
                :rows="10"
                min-height="200px"
                placeholder="Ví dụ: Bạn là nhân viên tư vấn của {organization_name}. Hãy trả lời thân thiện và ngắn gọn..."
              />
              <!-- AI Review button inline -->
              <div class="flex items-center justify-between">
                <div class="flex flex-wrap items-center gap-x-2 gap-y-1 rounded-md bg-background px-2.5 py-2 flex-1">
                  <span class="text-[10px] font-medium text-muted-foreground">Biến hỗ trợ:</span>
                  <code
                    v-for="v in availableVars"
                    :key="v"
                    class="cursor-pointer rounded bg-indigo-50 px-1.5 py-0.5 font-mono text-[10px] text-indigo-600 hover:bg-indigo-100"
                    :title="'Click để chèn ' + v"
                    @click="insertVar(v)"
                  >{{ v }}</code>
                </div>
                <AppButton
                  variant="secondary"
                  size="sm"
                  class="ml-2 shrink-0"
                  :disabled="!promptForm.template || reviewingAI"
                  @click="reviewWithAI"
                >
                  <Loader2 v-if="reviewingAI" class="h-3.5 w-3.5 animate-spin" />
                  <Shield v-else class="h-3.5 w-3.5" />
                  {{ reviewingAI ? 'Đang đánh giá...' : 'AI đánh giá' }}
                </AppButton>
              </div>
            </div>

            <!-- AI Review Results -->
            <div v-if="reviewResult" class="rounded-xl border transition-colors" :class="reviewResult.overall_score >= 80 ? 'border-emerald-200 bg-emerald-50/30' : reviewResult.overall_score >= 60 ? 'border-amber-200 bg-amber-50/30' : 'border-red-200 bg-red-50/30'">
              <!-- Header -->
              <button
                class="flex w-full items-center justify-between px-4 py-3"
                @click="reviewExpanded = !reviewExpanded"
              >
                <div class="flex items-center gap-3">
                  <div
                    class="flex h-10 w-10 items-center justify-center rounded-full ring-2"
                    :class="[scoreColor(reviewResult.overall_score).bg, scoreColor(reviewResult.overall_score).ring]"
                  >
                    <span class="text-sm font-bold" :class="scoreColor(reviewResult.overall_score).text">
                      {{ reviewResult.overall_score }}
                    </span>
                  </div>
                  <div class="text-left">
                    <p class="text-xs font-semibold text-foreground">AI Review</p>
                    <p class="text-[11px] text-muted-foreground">{{ reviewResult.summary }}</p>
                  </div>
                </div>
                <component :is="reviewExpanded ? ChevronUp : ChevronDown" class="h-4 w-4 text-muted-foreground" />
              </button>

              <!-- Issues list -->
              <div v-if="reviewExpanded" class="border-t px-4 py-3 space-y-2.5">
                <div
                  v-for="(issue, idx) in reviewResult.issues"
                  :key="idx"
                  class="rounded-lg bg-white/80 p-3 border border-border"
                >
                  <div class="flex items-start gap-2">
                    <component :is="issueIcon(issue.type)" class="h-4 w-4 mt-0.5 shrink-0" :class="issueColor(issue.type)" />
                    <div class="flex-1 min-w-0">
                      <div class="flex items-center gap-2">
                        <span class="text-xs font-semibold text-foreground">{{ issue.title }}</span>
                        <span
                          class="w-max shrink-0 rounded-full px-1.5 py-0.5 text-[9px] font-semibold uppercase whitespace-nowrap"
                          :class="{
                            'bg-red-100 text-red-600': issue.type === 'missing_rule',
                            'bg-amber-100 text-amber-600': issue.type === 'warning',
                            'bg-emerald-100 text-emerald-600': issue.type === 'good',
                            'bg-blue-100 text-blue-600': issue.type === 'improvement',
                          }"
                        >
                          {{ issue.type === 'missing_rule' ? 'Thiếu' : issue.type === 'good' ? 'Tốt' : issue.type === 'warning' ? 'Cảnh báo' : 'Gợi ý' }}
                        </span>
                      </div>
                      <p class="mt-1 text-[11px] text-muted-foreground leading-relaxed">{{ issue.detail }}</p>
                      <div v-if="issue.suggested_text" class="mt-2">
                        <div class="flex items-center justify-between mb-1">
                          <span class="text-[10px] font-medium text-muted-foreground">Gợi ý thêm:</span>
                          <button
                            class="flex items-center gap-1 text-[10px] font-medium text-blue-600 hover:text-blue-800 transition-colors"
                            @click="applySuggestion(issue.suggested_text!)"
                          >
                            <Plus class="h-3 w-3" /> Chèn vào cuối
                          </button>
                        </div>
                        <pre class="whitespace-pre-wrap text-[10px] font-mono text-muted-foreground bg-background border border-border rounded-md p-2 max-h-24 overflow-y-auto">{{ issue.suggested_text }}</pre>
                      </div>
                    </div>
                  </div>
                </div>

                <!-- Action buttons -->
                <div class="flex gap-2 pt-2 border-t border-border">
                  <AppButton
                    v-if="hasSuggestions"
                    variant="secondary"
                    size="sm"
                    class="flex-1"
                    @click="applyAllSuggestions"
                  >
                    <Plus class="h-3.5 w-3.5" />
                    Chèn tất cả gợi ý
                  </AppButton>
                  <AppButton
                    v-if="reviewResult.improved_template"
                    variant="primary"
                    size="sm"
                    class="flex-1"
                    @click="applyImprovedTemplate"
                  >
                    <Sparkles class="h-3.5 w-3.5" />
                    Áp dụng bản hoàn chỉnh
                  </AppButton>
                </div>
              </div>
            </div>

            <!-- System flag + version -->
            <div class="rounded-lg border bg-slate-50/70 p-3 space-y-3">
              <div class="flex items-center gap-2 flex-wrap">
                <span
                  v-if="isSystemDefaultMode"
                  class="w-max whitespace-nowrap rounded-full bg-purple-100 px-2 py-0.5 text-[10px] font-semibold text-purple-700"
                >
                  SYSTEM_DEFAULT
                </span>
                <span
                  v-else
                  class="w-max whitespace-nowrap rounded-full bg-emerald-100 px-2 py-0.5 text-[10px] font-semibold text-emerald-700"
                >
                  INTENT_ASSISTANT
                </span>
                <span class="w-max whitespace-nowrap rounded-full bg-slate-200 px-2 py-0.5 text-[10px] text-muted-foreground">
                  Always active
                </span>
              </div>

              <div class="border-t pt-2">
                <div class="flex items-center gap-1.5 flex-wrap">
                  <span class="w-max whitespace-nowrap rounded-full bg-indigo-100 px-2 py-0.5 text-[10px] font-semibold text-indigo-700">
                    {{ promptVersionLabel }}
                  </span>
                  <span
                    v-if="hasChanges"
                    class="w-max whitespace-nowrap rounded-full bg-amber-100 px-2 py-0.5 text-[10px] font-semibold text-amber-700"
                  >
                    Draft chưa lưu
                  </span>
                  <span class="ml-auto text-[10px] text-muted-foreground whitespace-nowrap">
                    {{ formatDateTime(editingPromptData?.updated_at) }}
                  </span>
                </div>
              </div>

              <div v-if="editingPrompt && currentUsage" class="flex items-center gap-1.5 rounded-full bg-teal-50 px-2.5 py-1 w-max">
                <BarChart2 class="h-3 w-3 text-teal-600" />
                <span class="text-xs font-semibold text-teal-700 tabular-nums">{{ currentUsage.used_count }} lần dùng</span>
              </div>
            </div>
          </div>

          <!-- Footer -->
          <div class="flex shrink-0 items-center justify-between border-t bg-card px-5 py-3">
            <span
              v-if="hasChanges && editingPrompt"
              class="flex items-center gap-1.5 text-[11px] text-amber-600"
            >
              <span class="inline-block h-2 w-2 animate-pulse rounded-full bg-amber-500" />
              Nội dung thay đổi — sẽ re-tạo embedding
            </span>
            <span v-else />
            <div class="flex gap-2">
              <AppButton variant="secondary" @click="showSidebar = false">Hủy</AppButton>
              <AppButton variant="primary" @click="savePrompt">
                {{ editingPrompt ? 'Cập nhật' : 'Tạo mới' }}
              </AppButton>
            </div>
          </div>
        </div>
      </SheetContent>
    </Sheet>
  </SettingsLayout>
</template>

<script setup lang="ts">
import {
  computed,
  onMounted,
  ref,
} from 'vue';

import {
  AlertCircle,
  BarChart2,
  CheckCircle2,
  ChevronDown,
  ChevronUp,
  Copy,
  Loader2,
  Pencil,
  Plus,
  Shield,
  Sparkles,
  XCircle,
} from 'lucide-vue-next';
import { toast } from 'vue-sonner';

import AppButton from '@/components/base/AppButton.vue';
import PromptTextarea from '@/components/base/PromptTextarea.vue';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import {
  Sheet,
  SheetContent,
} from '@/components/ui/sheet';
import {
  CANONICAL_INTENTS,
  type IntentMeta,
} from '@/constants/intents';
import { confirmDialog } from '@/lib/confirm-dialog';
import apiClient from '@/services/api';

import SettingsLayout from '../SettingsLayout.vue';

// ─── Types ──────────────────────────────────────────────────────────────────
interface Prompt {
  id: string;
  name: string;
  type: string;
  category: string;
  template: string;
  variables: string[];
  is_active: boolean;
  is_default: boolean;
  trigger_mode: string;
  trigger_intent: string | null;
  priority: number;
  created_at?: string;
  updated_at?: string;
}

interface PromptUsage {
  prompt_id: string;
  used_count: number;
  last_used_at: string | null;
  reason_breakdown: Record<string, number>;
}

interface PromptForm {
  name: string;
  type: string;
  category: string;
  template: string;
  is_active: boolean;
  is_default: boolean;
  trigger_mode: string;
  trigger_intent: string | null;
  priority: number;
}

// ─── State ─────────────────────────────────────────────────────────────────
const loading = ref(true);
const loadFailed = ref(false);
const showIntentPicker = ref(false);
const prompts = ref<Prompt[]>([]);
const usageMap = ref<Record<string, PromptUsage>>({});

const showSidebar = ref(false);
const editingPrompt = ref<string | null>(null);
const currentIntentMeta = ref<IntentMeta | null>(null);
const isSystemDefaultMode = ref(false);

// Tab: 'all' | 'system' | 'assistant'
const activeTab = ref<'all' | 'system' | 'assistant'>('all');

const typeTabs = [
  { value: 'all', label: 'Tất cả' },
  { value: 'system', label: 'Hệ thống' },
  { value: 'assistant', label: 'Trả lời mẫu' },
] as const;

// ─── Form ──────────────────────────────────────────────────────────────────
const defaultForm = (): PromptForm => ({
  name: '',
  type: 'assistant',
  category: 'general',
  template: '',
  is_active: true,
  is_default: false,
  trigger_mode: 'intent_exact',
  trigger_intent: null,
  priority: 100,
});

const promptForm = ref<PromptForm>(defaultForm());
const originalPrompt = ref<PromptForm | null>(null);

const hasChanges = computed(() => {
  if (!editingPrompt.value || !originalPrompt.value) return true;
  const f = promptForm.value;
  const o = originalPrompt.value;
  return (
    f.name !== o.name || f.template !== o.template ||
    f.is_default !== o.is_default
  );
});

const currentUsage = computed(() =>
  editingPrompt.value ? usageMap.value[editingPrompt.value] ?? null : null,
);

const editingPromptData = computed(() =>
  editingPrompt.value ? prompts.value.find((p) => p.id === editingPrompt.value) ?? null : null,
);

const promptVersionLabel = computed(() => {
  if (!editingPromptData.value?.updated_at) return 'v1';
  const ts = new Date(editingPromptData.value.updated_at).getTime();
  if (Number.isNaN(ts)) return 'v1';
  // Stable version marker from update timestamp
  return `v${Math.max(1, Math.floor(ts / 1000))}`;
});

const formatDateTime = (iso?: string | null) => {
  if (!iso) return '—';
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return '—';
  return d.toLocaleString('vi-VN', {
    hour: '2-digit',
    minute: '2-digit',
    day: '2-digit',
    month: '2-digit',
    year: 'numeric',
  });
};

// ─── Available variables ────────────────────────────────────────────────────
const availableVars = [
  '{organization_name}', '{relevant_products}', '{count_product}',
  '{total_product_count}', '{kb_context}', '{intent}',
];

const insertVar = (variable: string) => {
  promptForm.value.template = (promptForm.value.template || '') + variable;
};

// ─── AI generation ──────────────────────────────────────────────────────────
const aiDescription = ref('');
const generatingAI = ref(false);

const generateWithAI = async () => {
  if (!aiDescription.value) return;
  generatingAI.value = true;
  try {
    const intentSlug = currentIntentMeta.value?.slug ?? promptForm.value.category;
    const contextDesc = currentIntentMeta.value
      ? `Intent: ${currentIntentMeta.value.label}. Mô tả: ${currentIntentMeta.value.description}. Phong cách: ${currentIntentMeta.value.exampleAssistantStyle}.`
      : '';
    const response = await apiClient.post('/prompts/generate', {
      description: `${contextDesc} ${aiDescription.value}`,
      type: promptForm.value.type,
      category: intentSlug,
    });
    if (!promptForm.value.name) promptForm.value.name = response.data.name;
    promptForm.value.template = response.data.template;
    toast.success('Tạo kịch bản thành công!');
    aiDescription.value = '';
  } catch (error) {
    const err = error as { response?: { data?: { detail?: string } } };
    toast.error(err.response?.data?.detail || 'Lỗi tạo kịch bản');
  } finally {
    generatingAI.value = false;
  }
};

// ─── AI review ──────────────────────────────────────────────────────────────
interface ReviewIssue {
  type: 'missing_rule' | 'improvement' | 'warning' | 'good';
  title: string;
  detail: string;
  suggested_text?: string | null;
}

interface ReviewResult {
  overall_score: number;
  summary: string;
  issues: ReviewIssue[];
  improved_template?: string | null;
}

const reviewingAI = ref(false);
const reviewResult = ref<ReviewResult | null>(null);
const reviewExpanded = ref(true);

const reviewWithAI = async () => {
  if (!promptForm.value.template) {
    toast.error('Chưa có nội dung kịch bản để đánh giá');
    return;
  }
  reviewingAI.value = true;
  reviewResult.value = null;
  try {
    const response = await apiClient.post('/prompts/review', {
      template: promptForm.value.template,
      type: promptForm.value.type,
      category: promptForm.value.category,
      trigger_intent: promptForm.value.trigger_intent,
    });
    reviewResult.value = response.data;
    reviewExpanded.value = true;
  } catch (error) {
    const err = error as { response?: { data?: { detail?: string } } };
    toast.error(err.response?.data?.detail || 'Lỗi đánh giá AI');
  } finally {
    reviewingAI.value = false;
  }
};

const applyImprovedTemplate = () => {
  if (reviewResult.value?.improved_template) {
    promptForm.value.template = reviewResult.value.improved_template;
    toast.success('Đã áp dụng bản cải thiện từ AI');
  }
};

const applySuggestion = (text: string) => {
  promptForm.value.template = (promptForm.value.template || '').trimEnd() + '\n\n' + text;
  toast.success('Đã chèn gợi ý vào cuối kịch bản');
};

const hasSuggestions = computed(() =>
  reviewResult.value?.issues.some((i) => i.suggested_text) ?? false,
);

const applyAllSuggestions = () => {
  if (!reviewResult.value) return;
  const texts = reviewResult.value.issues
    .filter((i) => i.suggested_text)
    .map((i) => i.suggested_text!);
  if (!texts.length) return;
  promptForm.value.template = (promptForm.value.template || '').trimEnd() + '\n\n' + texts.join('\n\n');
  toast.success(`Đã chèn ${texts.length} gợi ý vào kịch bản`);
};

const scoreColor = (score: number) => {
  if (score >= 80) return { bg: 'bg-emerald-100', text: 'text-emerald-700', ring: 'ring-emerald-500' };
  if (score >= 60) return { bg: 'bg-amber-100', text: 'text-amber-700', ring: 'ring-amber-500' };
  return { bg: 'bg-red-100', text: 'text-red-700', ring: 'ring-red-500' };
};

const issueIcon = (type: string) => {
  switch (type) {
    case 'missing_rule': return XCircle;
    case 'warning': return AlertCircle;
    case 'good': return CheckCircle2;
    default: return Sparkles;
  }
};

const issueColor = (type: string) => {
  switch (type) {
    case 'missing_rule': return 'text-red-500';
    case 'warning': return 'text-amber-500';
    case 'good': return 'text-emerald-500';
    default: return 'text-blue-500';
  }
};

// ─── Data loading ────────────────────────────────────────────────────────────
const loadUsage = async () => {
  try {
    const res = await apiClient.get('/prompts/usage');
    const map: Record<string, PromptUsage> = {};
    for (const item of res.data) map[item.prompt_id] = item;
    usageMap.value = map;
  } catch { /* non-critical */ }
};

const loadPrompts = async () => {
  loading.value = true;
  loadFailed.value = false;
  try {
    const response = await apiClient.get('/prompts', {
      params: { limit: 100, include_inactive: false },
    });
    prompts.value = response.data;
  } catch (error) {
    loadFailed.value = true;
    console.error('Failed to load prompts:', error);
  } finally {
    loading.value = false;
  }
};

// ─── Computed helpers ─────────────────────────────────────────────────────────
/** Returns the active assistant prompt for the intent. */
const getPromptForIntent = (intentSlug: string): Prompt | undefined => {
  return prompts.value.find(
    (p) =>
      p.trigger_mode === 'intent_exact' &&
      p.trigger_intent === intentSlug &&
      p.type === 'assistant' &&
      p.is_active,
  );
};

/** System default prompt */
const systemDefaultPrompt = computed(() =>
  prompts.value.find((p) => p.type === 'system' && p.is_default),
);

/** Intents shown in the grid based on activeTab */
const visibleIntents = computed(() => {
  if (activeTab.value === 'system') return [];
  return CANONICAL_INTENTS;
});

const missingIntents = computed(() => CANONICAL_INTENTS.filter((intent) => !getPromptForIntent(intent.slug)));

const selectTab = (tab: typeof activeTab.value) => {
  activeTab.value = tab;
  showIntentPicker.value = false;
};

// ─── Sidebar open actions ─────────────────────────────────────────────────────
const openCardSidebar = (intent: IntentMeta) => {
  showIntentPicker.value = false;
  currentIntentMeta.value = intent;
  isSystemDefaultMode.value = false;

  const existing = getPromptForIntent(intent.slug);
  const type = 'assistant';

  if (existing) {
    editingPrompt.value = existing.id;
    const fd: PromptForm = {
      name: existing.name,
      type: existing.type,
      category: existing.category || intent.slug,
      template: existing.template,
      is_active: existing.is_active,
      is_default: existing.is_default,
      trigger_mode: 'intent_exact',
      trigger_intent: intent.slug,
      priority: existing.priority ?? 100,
    };
    promptForm.value = { ...fd };
    originalPrompt.value = { ...fd };
  } else {
    editingPrompt.value = null;
    originalPrompt.value = null;
    promptForm.value = {
      ...defaultForm(),
      type,
      category: intent.slug,
      trigger_mode: 'intent_exact',
      trigger_intent: intent.slug,
      name: `${intent.label} — Trả lời mẫu`,
    };
  }

  aiDescription.value = '';
  reviewResult.value = null;
  showSidebar.value = true;
};

const openSystemDefault = () => {
  currentIntentMeta.value = null;
  isSystemDefaultMode.value = true;

  const sys = systemDefaultPrompt.value;
  if (sys) {
    editingPrompt.value = sys.id;
    const fd: PromptForm = {
      name: sys.name, type: sys.type, category: sys.category,
      template: sys.template, is_active: sys.is_active, is_default: sys.is_default,
      trigger_mode: sys.trigger_mode || 'semantic', trigger_intent: sys.trigger_intent,
      priority: sys.priority ?? 100,
    };
    promptForm.value = { ...fd };
    originalPrompt.value = { ...fd };
  } else {
    editingPrompt.value = null;
    originalPrompt.value = null;
    promptForm.value = {
      ...defaultForm(),
      type: 'system',
      is_default: true,
      trigger_mode: 'semantic',
      name: 'Kịch bản hệ thống mặc định',
    };
  }

  aiDescription.value = '';
  reviewResult.value = null;
  showSidebar.value = true;
};

// ─── Save ─────────────────────────────────────────────────────────────────────
const savePrompt = async () => {
  if (!promptForm.value.name || !promptForm.value.template) {
    toast.error('Vui lòng nhập tên và nội dung kịch bản');
    return;
  }

  try {
    const payload = { ...promptForm.value };
    // Simplified model:
    // - intent prompts: assistant + intent_exact + always active
    // - system prompt: system + semantic + default
    payload.is_active = true;
    if (isSystemDefaultMode.value) {
      payload.type = 'system';
      payload.is_default = true;
      payload.trigger_mode = 'semantic';
      payload.trigger_intent = null;
    } else {
      payload.type = 'assistant';
      payload.is_default = false;
      payload.trigger_mode = 'intent_exact';
      payload.trigger_intent = currentIntentMeta.value?.slug ?? payload.trigger_intent;
    }

    if (editingPrompt.value) {
      await apiClient.put(`/prompts/${editingPrompt.value}`, payload);
    } else {
      // For intent_exact: try creating, if conflict ask user to replace
      try {
        await apiClient.post('/prompts', payload);
      } catch (createError) {
        const ce = createError as { response?: { status?: number; data?: { detail?: { conflicting_prompt_name?: string; intent?: string } | string } } };
        if (ce.response?.status === 409) {
          const detail = ce.response.data?.detail;
          const conflictName = typeof detail === 'object' ? detail?.conflicting_prompt_name : '';
          const confirmed = await confirmDialog({
            title: 'Ghi đè kịch bản hiện tại?',
            message: `Đã có kịch bản "${conflictName || 'hiện tại'}" cho ý định này. Bạn có muốn thay thế bằng kịch bản mới không?`,
            confirmText: 'Ghi đè',
            destructive: true,
          });
          if (!confirmed) return;
          await apiClient.post('/prompts', { ...payload, replace_existing: true });
        } else {
          throw createError;
        }
      }
    }

    showSidebar.value = false;
    await Promise.all([loadPrompts(), loadUsage()]);
    toast.success(editingPrompt.value ? 'Cập nhật thành công' : 'Tạo mới thành công');
  } catch (error) {
    const err = error as { response?: { data?: { detail?: string | object } } };
    const detail = err.response?.data?.detail;
    const msg = typeof detail === 'string' ? detail : typeof detail === 'object' ? JSON.stringify(detail) : 'Lỗi lưu kịch bản';
    toast.error(msg);
  }
};

onMounted(async () => {
  await Promise.all([loadPrompts(), loadUsage()]);
});
</script>
