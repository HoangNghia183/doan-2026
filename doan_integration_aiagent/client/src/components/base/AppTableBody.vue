<script setup lang="ts">
withDefaults(defineProps<{
  class?: string
}>(), {})
</script>

<template>
  <tbody :class="['divide-y divide-slate-50', $props.class]">
    <slot />
  </tbody>
</template>
