<template>
  <div class="h-full overflow-auto bg-background font-manrope">
    <!-- Header -->
    <div class="border-b border-border bg-card px-4 py-4 sm:px-6">
      <h1 class="text-2xl font-semibold text-foreground">{{ title }}</h1>
      <p v-if="subtitle" class="mt-1 text-sm text-muted-foreground">{{ subtitle }}</p>
    </div>

    <!-- Content -->
    <div class="p-4 sm:p-6">
      <div class="mx-auto min-w-0" :class="wide ? 'max-w-6xl' : 'max-w-4xl'">
        <slot></slot>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
defineProps<{
  title: string
  subtitle?: string
  wide?: boolean
}>()
</script>
