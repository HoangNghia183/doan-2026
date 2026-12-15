<script setup lang="ts">
import type { ButtonHTMLAttributes } from 'vue';
import { computed } from 'vue';

const props = withDefaults(defineProps<{
  variant?: 'primary' | 'secondary' | 'icon' | 'destructive' | 'ghost'
  size?: 'sm' | 'md' | 'lg'
  loading?: boolean
  disabled?: boolean
  type?: ButtonHTMLAttributes['type']
}>(), {
  variant: 'primary',
  size: 'md',
  loading: false,
  disabled: false,
  type: 'button',
})

const emit = defineEmits<{ click: [event: MouseEvent] }>()

const classes = computed(() => {
  const base = 'inline-flex shrink-0 whitespace-nowrap items-center justify-center font-medium transition-colors duration-150 disabled:opacity-50 disabled:pointer-events-none font-manrope'
  const variants: Record<string, string> = {
    primary: 'bg-primary text-primary-foreground px-4 py-2 rounded-lg hover:bg-primary/90',
    secondary: 'bg-card border border-border text-foreground px-4 py-2 rounded-lg hover:bg-muted',
    icon: 'size-10 rounded-lg hover:bg-muted text-muted-foreground',
    destructive: 'bg-destructive text-white px-4 py-2 rounded-lg hover:bg-destructive/90',
    ghost: 'text-muted-foreground px-4 py-2 rounded-lg hover:bg-muted',
  }
  const sizes: Record<string, string> = {
    sm: 'text-xs gap-1.5 min-h-[36px]',
    md: 'text-sm gap-2 min-h-[36px]',
    lg: 'text-base gap-2.5 min-h-[40px]',
  }
  return [base, variants[props.variant], sizes[props.size]].join(' ')
})
</script>

<template>
  <button
    :type="type"
    :class="classes"
    :disabled="disabled || loading"
    @click="emit('click', $event)"
  >
    <svg
      v-if="loading"
      class="animate-spin shrink-0"
      :class="size === 'sm' ? 'w-3 h-3' : 'w-4 h-4'"
      xmlns="http://www.w3.org/2000/svg"
      fill="none"
      viewBox="0 0 24 24"
    >
      <circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4" />
      <path class="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z" />
    </svg>
    <slot />
  </button>
</template>
