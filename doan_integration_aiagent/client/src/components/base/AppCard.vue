<script setup lang="ts">
withDefaults(defineProps<{
  padding?: boolean
  noBorder?: boolean
  class?: string
}>(), {
  padding: true,
  noBorder: false,
})
</script>

<template>
  <div
    :class="[
      'bg-white border border-slate-200 rounded-xl shadow-sm overflow-hidden font-manrope',
      padding ? 'p-6' : '',
      $props.class,
    ]"
  >
    <slot />
  </div>
</template>
