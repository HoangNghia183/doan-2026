<script setup lang="ts">
withDefaults(defineProps<{
  class?: string
}>(), {})
</script>

<template>
  <!-- Không dùng overflow riêng ở đây để thead sticky hoạt động với overflow của cha (overflow-auto) -->
  <div class="w-full min-w-0">
    <table :class="['w-full border-collapse text-sm font-manrope', $props.class]">
      <slot />
    </table>
  </div>
</template>
