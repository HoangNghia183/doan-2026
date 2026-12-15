<script setup lang="ts">
import { AppSectionHeader } from '@/components/base'

withDefaults(defineProps<{ title?: string; description?: string }>(), {
  title: 'Đồng bộ sản phẩm',
  description: 'Kết nối API, ánh xạ dữ liệu và theo dõi các lượt đồng bộ sản phẩm.',
})
</script>

<template>
  <AppSectionHeader :title="title" :subtitle="description" />
</template>
