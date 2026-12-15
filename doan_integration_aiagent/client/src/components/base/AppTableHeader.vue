<script setup lang="ts">
withDefaults(defineProps<{
  class?: string
}>(), {})
</script>

<template>
  <thead
    :class="[
      'sticky top-0 z-30 bg-slate-50 shadow-[0_1px_0_0_rgb(226,232,240)]',
      $props.class,
    ]"
  >
    <slot />
  </thead>
</template>
