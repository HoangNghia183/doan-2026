<template>
  <Collapsible v-if="hasAnySources" v-model:open="isOpen" class="mt-1.5">
    <CollapsibleTrigger as-child>
      <button
        class="flex items-center gap-1.5 px-2.5 py-1 rounded-lg text-[11px] text-muted-foreground hover:text-foreground hover:bg-muted/60 transition-colors"
      >
        <BookOpen class="h-3 w-3" />
        <span>Nguồn tham khảo ({{ totalCount }})</span>
        <ChevronDown
          :class="['h-3 w-3 transition-transform duration-200', isOpen && 'rotate-180']"
        />
      </button>
    </CollapsibleTrigger>

    <CollapsibleContent>
      <div class="mt-1.5 space-y-1.5 pl-1">
        <!-- Rewritten query -->
        <div
          v-if="rewrittenQuery"
          class="flex items-start gap-1.5 px-2.5 py-1.5 rounded-md bg-blue-50 dark:bg-blue-950/30 text-[11px] text-blue-700 dark:text-blue-300"
        >
          <RefreshCw class="h-3 w-3 mt-0.5 shrink-0" />
          <span class="leading-relaxed">
            Câu hỏi đã được làm rõ: <em>{{ rewrittenQuery }}</em>
          </span>
        </div>

        <!-- KB Documents -->
        <div v-for="doc in kbDocuments" :key="doc.id" class="flex items-start gap-2 px-2.5 py-1.5 rounded-md bg-muted/40">
          <FileText class="h-3.5 w-3.5 mt-0.5 shrink-0 text-amber-600 dark:text-amber-400" />
          <div class="flex-1 min-w-0">
            <div class="flex items-center gap-1.5 flex-wrap">
              <span class="text-[11px] font-medium text-foreground truncate">
                {{ doc.title }}
              </span>
              <span class="text-[10px] px-1.5 py-0 rounded-full bg-amber-100 dark:bg-amber-900/40 text-amber-700 dark:text-amber-300 font-mono">
                {{ (doc.similarity * 100).toFixed(0) }}%
              </span>
            </div>
            <div v-if="doc.tags && doc.tags.length > 0" class="flex gap-1 mt-0.5 flex-wrap">
              <span
                v-for="tag in doc.tags.slice(0, 3)"
                :key="tag"
                class="text-[9px] px-1 py-0 rounded bg-secondary text-secondary-foreground"
              >
                {{ tag }}
              </span>
            </div>
          </div>
        </div>

        <!-- Products -->
        <div v-for="prod in products" :key="prod.id" class="flex items-start gap-2 px-2.5 py-1.5 rounded-md bg-muted/40">
          <Package class="h-3.5 w-3.5 mt-0.5 shrink-0 text-emerald-600 dark:text-emerald-400" />
          <div class="flex items-center gap-1.5 flex-1 min-w-0">
            <span class="text-[11px] font-medium text-foreground truncate">
              {{ prod.name }}
            </span>
            <span class="text-[10px] px-1.5 py-0 rounded-full bg-emerald-100 dark:bg-emerald-900/40 text-emerald-700 dark:text-emerald-300 font-mono">
              {{ (prod.similarity * 100).toFixed(0) }}%
            </span>
          </div>
        </div>
      </div>
    </CollapsibleContent>
  </Collapsible>
</template>

<script setup lang="ts">
import { computed, ref } from 'vue'
import {
  BookOpen,
  ChevronDown,
  FileText,
  Package,
  RefreshCw,
} from 'lucide-vue-next'
import {
  Collapsible,
  CollapsibleContent,
  CollapsibleTrigger,
} from '@/components/ui/collapsible'
import type { KBDocSource, RAGProductSource } from '@/types/conversation'

const props = defineProps<{
  products?: RAGProductSource[]
  kbDocuments?: KBDocSource[]
  rewrittenQuery?: string | null
}>()

const isOpen = ref(false)

const hasAnySources = computed(() => {
  return (props.products && props.products.length > 0)
    || (props.kbDocuments && props.kbDocuments.length > 0)
})

const totalCount = computed(() => {
  return (props.products?.length ?? 0) + (props.kbDocuments?.length ?? 0)
})
</script>
