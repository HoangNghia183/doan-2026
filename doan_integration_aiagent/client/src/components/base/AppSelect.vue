<script setup lang="ts">
import { computed } from 'vue';

const props = withDefaults(defineProps<{
  modelValue?: string | number
  disabled?: boolean
  class?: string
}>(), {
  disabled: false,
})

const emit = defineEmits<{
  'update:modelValue': [value: string]
  change: [event: Event]
}>()

const selectClasses = computed(() => [
  'w-full px-3 py-2 bg-white border border-slate-200 rounded-lg text-sm',
  'focus:outline-none focus:ring-2 focus:ring-[#0D47A1]/20 focus:border-[#0D47A1]',
  'transition-all duration-150 font-manrope text-slate-700',
  'disabled:opacity-50 disabled:cursor-not-allowed disabled:bg-slate-50',
  'appearance-none cursor-pointer',
  props.class,
].filter(Boolean).join(' '))
</script>

<template>
  <div class="relative">
    <select
      :value="modelValue"
      :disabled="disabled"
      :class="selectClasses"
      @change="
        emit('update:modelValue', ($event.target as HTMLSelectElement).value);
        emit('change', $event)
      "
    >
      <slot />
    </select>
    <svg
      class="pointer-events-none absolute right-3 top-1/2 -translate-y-1/2 w-4 h-4 text-slate-400 shrink-0"
      xmlns="http://www.w3.org/2000/svg"
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      stroke-width="2"
    >
      <path d="m6 9 6 6 6-6" />
    </svg>
  </div>
</template>
