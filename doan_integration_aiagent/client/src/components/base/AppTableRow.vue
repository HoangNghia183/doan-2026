<script setup lang="ts">
withDefaults(defineProps<{
  class?: string
  clickable?: boolean
}>(), {
  clickable: false,
})

const emit = defineEmits<{ click: [event: MouseEvent] }>()
</script>

<template>
  <tr
    :class="[
      'border-b border-slate-50 last:border-0 hover:bg-slate-50/80 transition-colors',
      clickable ? 'cursor-pointer' : '',
      $props.class,
    ]"
    @click="clickable && emit('click', $event)"
  >
    <slot />
  </tr>
</template>
