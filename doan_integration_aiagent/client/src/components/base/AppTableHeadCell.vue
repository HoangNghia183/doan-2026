<script setup lang="ts">
withDefaults(defineProps<{
  class?: string
}>(), {})
</script>

<template>
  <th
    :class="[
      'bg-slate-50 py-3 px-4 text-left text-slate-500 font-semibold text-xs uppercase tracking-wider border-b border-slate-100',
      $props.class,
    ]"
  >
    <slot />
  </th>
</template>
