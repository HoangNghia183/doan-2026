<script setup lang="ts">
withDefaults(defineProps<{
  maxWidth?: string
  tooltip?: string
}>(), {
  maxWidth: '200px',
})
</script>

<template>
  <span class="relative group inline-block">
    <span
      class="truncate block"
      :style="{ maxWidth }"
    >
      <slot />
    </span>
    <span
      v-if="tooltip || $slots.tooltip"
      class="absolute invisible group-hover:visible bg-slate-800 text-white text-[10px] py-1 px-2 rounded -top-8 left-0 z-50 whitespace-nowrap shadow-lg"
    >
      <slot name="tooltip">{{ tooltip }}</slot>
    </span>
  </span>
</template>
