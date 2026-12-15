<template>
  <div class="flex flex-col items-center justify-center py-12 text-center">
    <div class="mb-4 text-6xl">{{ icon }}</div>
    <h3 class="mb-2 text-lg font-semibold text-foreground">{{ title }}</h3>
    <p class="mb-6 max-w-sm text-sm text-muted-foreground">{{ description }}</p>
    <slot name="action"></slot>
  </div>
</template>

<script setup lang="ts">
interface Props {
  icon?: string
  title: string
  description: string
}

withDefaults(defineProps<Props>(), {
  icon: '📭',
})
</script>
