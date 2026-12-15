<script setup lang="ts">
withDefaults(defineProps<{
  title?: string
  subtitle?: string
  class?: string
}>(), {})
</script>

<template>
  <div :class="['flex items-center justify-between mb-6 font-manrope', $props.class]">
    <div>
      <h1 v-if="title" class="text-2xl font-bold text-slate-900">{{ title }}</h1>
      <p v-if="subtitle" class="text-sm text-slate-500 mt-0.5">{{ subtitle }}</p>
    </div>
    <div v-if="$slots.actions" class="flex items-center gap-3">
      <slot name="actions" />
    </div>
  </div>
</template>
