<script setup lang="ts">
withDefaults(defineProps<{
  color?: 'blue' | 'green' | 'red' | 'yellow' | 'purple' | 'slate' | 'orange' | 'indigo'
  size?: 'sm' | 'md' | 'lg'
  rounded?: 'md' | 'lg' | 'full'
}>(), {
  color: 'blue',
  size: 'md',
  rounded: 'lg',
})

const colorMap: Record<string, string> = {
  blue: 'bg-blue-50 text-blue-600',
  green: 'bg-emerald-50 text-emerald-600',
  red: 'bg-red-50 text-red-600',
  yellow: 'bg-amber-50 text-amber-600',
  purple: 'bg-purple-50 text-purple-600',
  slate: 'bg-slate-100 text-slate-600',
  orange: 'bg-orange-50 text-orange-600',
  indigo: 'bg-indigo-50 text-indigo-600',
}

const sizeMap: Record<string, string> = {
  sm: 'w-7 h-7 p-1.5',
  md: 'w-9 h-9 p-2',
  lg: 'w-11 h-11 p-2.5',
}

const roundedMap: Record<string, string> = {
  md: 'rounded-md',
  lg: 'rounded-lg',
  full: 'rounded-full',
}
</script>

<template>
  <span
    :class="[
      'inline-flex items-center justify-center shrink-0',
      colorMap[color],
      sizeMap[size],
      roundedMap[rounded],
    ]"
  >
    <slot />
  </span>
</template>
