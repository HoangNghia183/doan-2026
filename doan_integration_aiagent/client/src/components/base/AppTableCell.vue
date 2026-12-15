<script setup lang="ts">
withDefaults(defineProps<{
  class?: string
}>(), {})
</script>

<template>
  <td :class="['py-4 px-4 text-sm text-slate-700', $props.class]">
    <slot />
  </td>
</template>
