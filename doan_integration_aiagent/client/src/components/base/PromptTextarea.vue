<script setup lang="ts">
import { computed, ref } from 'vue';

const props = withDefaults(
  defineProps<{
    modelValue: string;
    placeholder?: string;
    rows?: number;
    minHeight?: string;
  }>(),
  {
    placeholder: '',
    rows: 10,
    minHeight: '180px',
  },
);

const emit = defineEmits<{ 'update:modelValue': [value: string] }>();

const textareaRef = ref<HTMLTextAreaElement | null>(null);
const backdropRef = ref<HTMLDivElement | null>(null);

// Escape HTML then highlight {variable} patterns
const highlighted = computed(() => {
  const raw = props.modelValue || '';
  const escaped = raw
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;');
  // Highlight {variable_name} patterns
  return escaped.replace(
    /\{(\w+)\}/g,
    '<mark class="var-highlight">{$1}</mark>',
  );
});

const syncScroll = () => {
  if (backdropRef.value && textareaRef.value) {
    backdropRef.value.scrollTop = textareaRef.value.scrollTop;
    backdropRef.value.scrollLeft = textareaRef.value.scrollLeft;
  }
};

const onInput = (e: Event) => {
  emit('update:modelValue', (e.target as HTMLTextAreaElement).value);
  syncScroll();
};
</script>

<template>
  <div
    class="prompt-editor relative overflow-hidden rounded-md border border-input bg-white focus-within:ring-2 focus-within:ring-ring focus-within:ring-offset-2"
    :style="{ minHeight }"
  >
    <!-- Backdrop: highlighted HTML, pointer-events none -->
    <div
      ref="backdropRef"
      aria-hidden="true"
      class="pointer-events-none absolute inset-0 overflow-hidden whitespace-pre-wrap wrap-break-word px-3 py-2 text-[13px] leading-relaxed text-slate-900"
      v-html="highlighted"
    />

    <!-- Transparent textarea on top so user types normally -->
    <textarea
      ref="textareaRef"
      :value="modelValue"
      :rows="rows"
      class="relative w-full resize-y bg-transparent px-3 py-2 text-[13px] leading-relaxed text-transparent outline-none placeholder:text-slate-400 focus:ring-0"
      :style="{ minHeight, caretColor: '#0f172a' }"
      :placeholder="placeholder"
      @input="onInput"
      @scroll.passive="syncScroll"
    />
  </div>
</template>

<style scoped>
/* Variable highlight marks */
.prompt-editor :deep(.var-highlight) {
  background-color: #e0e7ff;
  color: #4338ca;
  border-radius: 3px;
  padding: 0 2px;
  font-weight: 600;
}

/* Ensure textarea border/outline is clean */
textarea {
  border: none;
  box-shadow: none;
}
textarea:focus {
  outline: none;
  box-shadow: none;
}
</style>
