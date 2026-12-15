<script setup lang="ts">
withDefaults(defineProps<{
  rightBg?: string
}>(), {
  rightBg: 'bg-slate-50',
})
</script>

<template>
  <div class="flex min-h-screen font-manrope">
    <!-- Left hero panel -->
    <slot name="hero" />

    <!-- Right form panel -->
    <div :class="['flex w-full items-center justify-center px-4 py-8 lg:w-1/2', rightBg]">
      <div class="w-full max-w-md">
        <!-- Mobile logo -->
        <slot name="mobile-logo" />
        <slot />
      </div>
    </div>
  </div>
</template>
