<script setup lang="ts">
import { type Component } from 'vue';

import {
  File,
  FileText,
  Globe,
  MessageCircle,
  Pencil,
  Trash2,
} from 'lucide-vue-next';

import type { KBDocument } from '@/types/knowledge-base';
import { formatDate } from '@/utils/format';
import { formatTagLabel } from './tag-labels';

const props = defineProps<{ doc: KBDocument }>()
const emit = defineEmits<{ edit: [doc: KBDocument]; delete: [id: string] }>()

const iconMap: Record<string, Component> = {
  faq: MessageCircle, website: Globe, document: File,
}
const colorMap: Record<string, string> = {
  faq: 'bg-purple-50 text-purple-600',
  website: 'bg-blue-50 text-blue-600',
  document: 'bg-orange-50 text-orange-600',
}

const getDocIcon = (tags: string[]): Component => {
  for (const t of tags) if (iconMap[t]) return iconMap[t]
  return FileText
}
const getDocColor = (tags: string[]): string => {
  for (const t of tags) if (colorMap[t]) return colorMap[t]
  return 'bg-slate-100 text-slate-600'
}
</script>

<template>
  <article
    class="bg-card border border-border rounded-xl p-4 cursor-pointer hover:shadow-md hover:border-[#0D47A1]/30 transition-colors duration-150 font-manrope"
    @click="emit('edit', doc)"
  >
    <div class="flex items-start justify-between mb-3">
      <div :class="['w-9 h-9 rounded-lg flex items-center justify-center shrink-0', getDocColor(doc.tags)]">
        <component :is="getDocIcon(doc.tags)" class="h-4 w-4 shrink-0" />
      </div>
      <div class="flex items-center gap-1" @click.stop>
        <div
          class="w-7 h-7 flex items-center justify-center rounded-full hover:bg-muted transition-colors cursor-pointer text-muted-foreground hover:text-secondary-foreground"
          title="Chỉnh sửa"
          @click="emit('edit', doc)"
        >
          <Pencil class="h-3.5 w-3.5 shrink-0" />
        </div>
        <div
          class="w-7 h-7 flex items-center justify-center rounded-full hover:bg-red-50 transition-colors cursor-pointer text-muted-foreground hover:text-red-500"
          title="Xóa"
          @click="emit('delete', doc.id)"
        >
          <Trash2 class="h-3.5 w-3.5 shrink-0" />
        </div>
      </div>
    </div>

    <h3 class="font-semibold text-foreground text-sm mb-2 line-clamp-2">{{ doc.title }}</h3>

    <div class="flex flex-wrap gap-1 mb-3">
      <span
        v-for="tag in doc.tags.slice(0, 3)"
        :key="tag"
        class="text-[10px] px-2 py-0.5 rounded-full bg-muted text-muted-foreground font-medium"
      >
        {{ formatTagLabel(tag) }}
      </span>
      <span v-if="doc.tags.length > 3" class="text-[10px] px-2 py-0.5 rounded-full bg-muted text-muted-foreground">
        +{{ doc.tags.length - 3 }}
      </span>
    </div>

    <p class="text-[11px] text-muted-foreground">{{ formatDate(doc.updated_at) }}</p>
  </article>
</template>
