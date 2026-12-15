<script setup lang="ts">
import {
  FileText,
  Scale,
  Users,
} from 'lucide-vue-next';

defineProps<{
  activeTab: 'documents' | 'legal' | 'staff'
  legalCount?: number
}>()

const emit = defineEmits<{
  'update:activeTab': [tab: 'documents' | 'legal' | 'staff']
}>()
</script>

<template>
  <div class="flex flex-wrap items-center gap-x-1 border-b border-border bg-card px-3 sm:px-6">
    <button
      v-for="tab in [
        { key: 'documents', icon: FileText, label: 'Tài liệu nội bộ' },
        { key: 'legal', icon: Scale, label: 'Pháp lý' },
        { key: 'staff', icon: Users, label: 'Tài liệu nhân viên' },
      ]"
      :key="tab.key"
      :class="[
        '-mb-px flex min-h-11 items-center gap-2 border-b-2 px-2 text-sm font-medium transition-colors sm:px-4',
        activeTab === tab.key
          ? 'border-primary text-primary'
          : 'border-transparent text-muted-foreground hover:text-secondary-foreground hover:border-slate-300',
      ]"
      :aria-pressed="activeTab === tab.key"
      @click="emit('update:activeTab', tab.key as 'documents' | 'legal' | 'staff')"
    >
      <component :is="tab.icon" class="hidden size-4 shrink-0 sm:block" />
      {{ tab.label }}
      <span
        v-if="tab.key === 'legal' && legalCount && legalCount > 0"
        class="ml-1 px-1.5 py-0.5 text-[10px] font-semibold bg-[#0D47A1]/10 text-primary rounded-full"
      >
        {{ legalCount }}
      </span>
    </button>
  </div>
</template>
