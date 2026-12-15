<template>
  <div class="space-y-2">
    <textarea
      ref="textareaRef"
      :value="modelValue"
      :placeholder="placeholder"
      spellcheck="false"
      class="json-editor-textarea font-mono text-sm w-full resize-y p-3 rounded-md border bg-background placeholder:text-muted-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring"
      :style="{ minHeight: minHeight }"
      :class="{ 'border-destructive ring-2 ring-destructive/20': validationError }"
      @input="onInput"
    />
    <div class="flex flex-wrap items-center gap-2">
      <Button type="button" variant="outline" size="sm" @click="formatJson">
        <Braces class="mr-1.5 h-4 w-4" />
        Định dạng
      </Button>
      <Button type="button" variant="outline" size="sm" @click="validateJson">
        <CheckCircle class="mr-1.5 h-4 w-4" />
        Kiểm tra
      </Button>
      <span v-if="validationError" class="text-sm text-destructive">
        {{ validationError }}
      </span>
      <span v-else-if="lastValidated" class="text-sm text-muted-foreground">
        JSON hợp lệ
      </span>
    </div>
    <!-- Preview with syntax highlight when valid -->
    <div
      v-if="showHighlight && formattedPreview && !validationError"
      class="rounded-md border bg-muted/30 p-3 overflow-auto max-h-[200px]"
    >
      <pre class="font-mono text-sm whitespace-pre-wrap break-words m-0" v-html="highlightedHtml" />
    </div>
  </div>
</template>

<script setup lang="ts">
import {
  computed,
  ref,
  watch,
} from 'vue';

import {
  Braces,
  CheckCircle,
} from 'lucide-vue-next';

import { Button } from '@/components/ui/button';

const props = withDefaults(
  defineProps<{
    modelValue: string;
    placeholder?: string;
    minHeight?: string;
    showHighlight?: boolean;
  }>(),
  { placeholder: '', minHeight: '280px', showHighlight: true }
);

const emit = defineEmits<{
  (e: 'update:modelValue', value: string): void;
}>();

const textareaRef = ref<HTMLTextAreaElement | null>(null);
const validationError = ref('');
const lastValidated = ref(false);

const modelValue = computed({
  get: () => props.modelValue,
  set: (v: string) => emit('update:modelValue', v),
});

function onInput(e: Event) {
  const target = e.target as HTMLTextAreaElement;
  validationError.value = '';
  lastValidated.value = false;
  emit('update:modelValue', target.value);
}

function tryParse(): unknown | null {
  const raw = props.modelValue.trim();
  if (!raw) return null;
  try {
    return JSON.parse(raw);
  } catch {
    return null;
  }
}

function getParseError(): string | null {
  const raw = props.modelValue.trim();
  if (!raw) return null;
  try {
    JSON.parse(raw);
    return null;
  } catch (e) {
    const err = e as Error;
    return err.message || 'JSON không hợp lệ';
  }
}

function formatJson() {
  const parsed = tryParse();
  if (parsed !== null) {
    emit('update:modelValue', JSON.stringify(parsed, null, 2));
    validationError.value = '';
    lastValidated.value = true;
  } else {
    validationError.value = getParseError() || 'Không thể định dạng: JSON không hợp lệ';
  }
}

function validateJson() {
  const err = getParseError();
  if (err) {
    validationError.value = err;
    lastValidated.value = false;
  } else {
    validationError.value = '';
    lastValidated.value = true;
  }
}

// Simple JSON syntax highlight: key / string / number / boolean / null
function highlightJsonString(raw: string): string {
  const escape = (s: string) =>
    s
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;');
  let out = '';
  let i = 0;
  const n = raw.length;
  while (i < n) {
    // Key: "key":
    const keyMatch = raw.slice(i).match(/^"([^"\\]*(?:\\.[^"\\]*)*)"\s*:/);
    if (keyMatch) {
      out += '<span class="text-blue-600 dark:text-blue-400">"' + escape(keyMatch[1] ?? '') + '"</span><span class="text-foreground">:</span>';
      i += keyMatch[0].length;
      continue;
    }
    // String value
    const strMatch = raw.slice(i).match(/^"([^"\\]*(?:\\.[^"\\]*)*)"/);
    if (strMatch) {
      out += '<span class="text-emerald-600 dark:text-emerald-400">"' + escape(strMatch[1] ?? '') + '"</span>';
      i += strMatch[0].length;
      continue;
    }
    // Number
    const numMatch = raw.slice(i).match(/^-?\d+\.?\d*([eE][+-]?\d+)?/);
    if (numMatch) {
      out += '<span class="text-amber-600 dark:text-amber-400">' + escape(numMatch[0]) + '</span>';
      i += numMatch[0].length;
      continue;
    }
    // true / false / null
    if (raw.slice(i, i + 4) === 'true') {
      out += '<span class="text-purple-600 dark:text-purple-400">true</span>';
      i += 4;
      continue;
    }
    if (raw.slice(i, i + 5) === 'false') {
      out += '<span class="text-purple-600 dark:text-purple-400">false</span>';
      i += 5;
      continue;
    }
    if (raw.slice(i, i + 4) === 'null') {
      out += '<span class="text-slate-500">null</span>';
      i += 4;
      continue;
    }
    // Single char
    out += escape(raw.charAt(i));
    i += 1;
  }
  return out;
}

const formattedPreview = computed(() => {
  const parsed = tryParse();
  if (parsed === null && props.modelValue.trim()) return '';
  try {
    return JSON.stringify(parsed, null, 2);
  } catch {
    return '';
  }
});

const highlightedHtml = computed(() => {
  const fp = formattedPreview.value;
  if (!fp) return '';
  return highlightJsonString(fp);
});

watch(
  () => props.modelValue,
  () => {
    validationError.value = '';
  }
);
</script>
