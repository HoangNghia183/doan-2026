<script setup lang="ts">
import { computed } from 'vue';

const props = withDefaults(defineProps<{
  modelValue?: string
  placeholder?: string
  rows?: number
  disabled?: boolean
  readonly?: boolean
  class?: string
}>(), {
  rows: 3,
  disabled: false,
  readonly: false,
})

const emit = defineEmits<{
  'update:modelValue': [value: string]
  input: [event: Event]
  change: [event: Event]
  blur: [event: FocusEvent]
  focus: [event: FocusEvent]
  keydown: [event: KeyboardEvent]
}>()

const textareaClasses = computed(() => [
  'w-full px-3 py-2 bg-white border border-slate-200 rounded-lg text-sm',
  'focus:outline-none focus:ring-2 focus:ring-[#0D47A1]/20 focus:border-[#0D47A1]',
  'transition-all duration-150 font-manrope placeholder:text-slate-400 resize-none',
  'disabled:opacity-50 disabled:cursor-not-allowed disabled:bg-slate-50',
  props.class,
].filter(Boolean).join(' '))
</script>

<template>
  <textarea
    :value="modelValue"
    :placeholder="placeholder"
    :rows="rows"
    :disabled="disabled"
    :readonly="readonly"
    :class="textareaClasses"
    @input="emit('update:modelValue', ($event.target as HTMLTextAreaElement).value); emit('input', $event)"
    @change="emit('change', $event)"
    @blur="emit('blur', $event as FocusEvent)"
    @focus="emit('focus', $event as FocusEvent)"
    @keydown="emit('keydown', $event)"
  />
</template>
