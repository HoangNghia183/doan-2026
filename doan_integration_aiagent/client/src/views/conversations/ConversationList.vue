<script setup lang="ts">
import {
  ChevronLeft,
  ChevronRight,
  MessageCircle,
  MessagesSquare,
  RefreshCcw,
  Search,
  User,
} from 'lucide-vue-next';

import {
  Avatar,
  AvatarFallback,
  AvatarImage,
} from '@/components/ui/avatar';
import { ScrollArea } from '@/components/ui/scroll-area';
import { Skeleton } from '@/components/ui/skeleton';
import {
  Tooltip,
  TooltipContent,
  TooltipTrigger,
} from '@/components/ui/tooltip';
import type { Conversation } from '@/types/conversation';
import {
  formatMessagePreviewForSidebar,
  formatTime,
  getAvatarBg,
  getChannelBadgeLabel,
  getChannelFilterOptions,
  getChannelPillClass,
  getStatusIconForPill,
  getStatusPillClass,
  getStatusPillLabel,
} from '@/utils/conversation';

const channelFilterOptions = getChannelFilterOptions()

const props = defineProps<{
  filteredConversations: Conversation[]
  selectedId: string | null
  loading: boolean
  searchQuery: string
  activeFilter: string | null
  channelFilter: string | null
  statusStats: Array<{ key: string | null; label: string; count: number }>
  currentPage: number
  totalPages: number
}>()

const emit = defineEmits<{
  'select': [id: string]
  'refresh': []
  'filter': [key: string | null]
  'filter-channel': [key: string | null]
  'page': [page: number]
  'update:searchQuery': [value: string]
}>()

function previewText(conv: Conversation): string {
  return formatMessagePreviewForSidebar(conv.last_message || conv.last_message_preview || '')
}

function customerInitials(name: string | null | undefined): string {
  const n = (name || '').trim()
  if (!n) return '?'
  const parts = n.split(/\s+/).filter(Boolean)
  if (parts.length >= 2) {
    return (parts[0]!.charAt(0) + parts[parts.length - 1]!.charAt(0)).toUpperCase()
  }
  return n.slice(0, 2).toUpperCase()
}

function statusFilterTitle(key: string | null): string {
  if (key === null) return 'Tất cả'
  if (key === 'AI_HANDLING') return 'AI xử lý'
  if (key === 'STAFF_HANDLING') return 'Nhân viên'
  return 'Chưa xử lý'
}

</script>

<template>
  <div
    :class="[
      'flex-col bg-background border-r border-border',
      'w-full lg:w-[332px] shrink-0',
      selectedId ? 'hidden lg:flex' : 'flex',
    ]"
  >
    <!-- Header + filters -->
    <div class="p-4 border-b border-border bg-card">
      <div class="flex items-center justify-between mb-3">
        <h2 class="text-lg font-semibold text-foreground font-manrope">
          Hội thoại
        </h2>
        <button
          type="button"
          class="w-10 h-10 flex items-center justify-center rounded-full hover:bg-muted transition-colors"
          aria-label="Làm mới hội thoại"
          @click="emit('refresh')"
        >
          <RefreshCcw :class="['h-4 w-4 text-muted-foreground shrink-0', { 'animate-spin': loading }]" />
        </button>
      </div>

      <!-- Platform: Tất cả / Fanpage / Widget -->
      <div class="flex flex-wrap gap-2 mb-3">
        <button
          v-for="opt in channelFilterOptions"
          :key="opt.key ?? 'all'"
          type="button"
          :class="[
            'px-3 py-2 rounded-xl text-xs font-semibold font-manrope transition-colors duration-150 border',
            channelFilter === opt.key
              ? 'bg-primary text-primary-foreground border-primary shadow-sm'
              : 'bg-background text-muted-foreground border-border hover:bg-muted',
          ]"
          :aria-pressed="channelFilter === opt.key"
          @click="emit('filter-channel', opt.key)"
        >
          {{ opt.label }}
        </button>
      </div>

      <!-- Status: large icon buttons -->
      <div class="flex flex-wrap gap-1.5">
        <button
          v-for="stat in statusStats"
          :key="stat.key ?? 'all'"
          type="button"
          :class="[
            'inline-flex min-h-9 items-center justify-center gap-1.5 rounded-lg border px-2 text-center transition-colors',
            activeFilter === stat.key
              ? 'bg-accent text-accent-foreground border-primary/40'
              : 'bg-card text-secondary-foreground border-border hover:bg-muted',
          ]"
          :aria-pressed="activeFilter === stat.key"
          @click="emit('filter', stat.key)"
        >

          <span class="text-xs font-medium leading-tight">{{
            statusFilterTitle(stat.key)
          }}</span>
          <span
            class="text-[11px] font-semibold tabular-nums"
            :class="activeFilter === stat.key ? 'text-accent-foreground' : 'text-muted-foreground'"
          >{{ stat.count }}</span>
        </button>
      </div>
    </div>

    <!-- Search -->
    <div class="p-3 border-b border-border bg-card">
      <div class="relative">
        <Search class="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-muted-foreground shrink-0" />
        <input
          :value="searchQuery"
          type="text"
          placeholder="Tìm kiếm hội thoại..."
          class="w-full pl-9 pr-3 py-2.5 bg-background border border-border rounded-xl text-sm focus:outline-none focus:ring-2 focus:ring-[#0D47A1]/20 focus:border-primary transition-colors font-manrope placeholder:text-muted-foreground"
          @input="emit('update:searchQuery', ($event.target as HTMLInputElement).value)"
        />
      </div>
    </div>

    <!-- List -->
    <ScrollArea class="flex-1 overflow-hidden min-h-0 bg-background">
      <div v-if="loading && filteredConversations.length === 0" class="p-3 space-y-2">
        <Skeleton v-for="i in 5" :key="i" class="h-[88px] w-full rounded-xl" />
      </div>

      <div
        v-else-if="filteredConversations.length === 0"
        class="flex flex-col items-center justify-center py-16 text-muted-foreground"
      >
        <MessagesSquare class="h-8 w-8 mb-2 opacity-50 shrink-0" />
        <p class="text-sm font-manrope">
          Không có hội thoại
        </p>
      </div>

      <div v-else class="p-2 space-y-1.5">
        <button
          v-for="conv in filteredConversations"
          :key="conv.id"
          type="button"
            :class="[
            'w-full p-3 text-left rounded-lg transition-colors border border-l-4',
            selectedId === conv.id
              ? 'bg-accent border-border border-l-primary'
              : 'bg-card border-transparent hover:border-border',
          ]"
          :aria-pressed="selectedId === conv.id"
          @click="emit('select', conv.id)"
        >
          <div class="flex items-start gap-3">
            <Avatar class="h-10 w-10 shrink-0 ring-2 ring-white shadow-sm">
              <AvatarImage
                v-if="conv.customer?.avatar_url"
                :src="conv.customer.avatar_url"
                class="object-cover"
                alt=""
              />
              <AvatarFallback :class="['text-white text-sm', getAvatarBg(conv.id)]">
                <span v-if="conv.customer?.name" class="text-[11px] font-semibold">{{
                  customerInitials(conv.customer.name)
                }}</span>
                <User v-else class="h-4 w-4 shrink-0" />
              </AvatarFallback>
            </Avatar>
            <div class="flex-1 min-w-0">
              <div class="flex items-center justify-between gap-2">
                <span class="font-semibold text-sm text-foreground truncate">
                  {{ conv.customer?.name || conv.customer?.email || `Khách #${conv.id.slice(0, 6)}` }}
                </span>
                <span class="text-[10px] text-muted-foreground whitespace-nowrap shrink-0">
                  {{ formatTime(conv.updated_at) }}
                </span>
              </div>

              <Tooltip>
                <TooltipTrigger as-child>
                  <p
                    class="text-xs text-muted-foreground mt-0.5 truncate text-left w-full cursor-default"
                    :title="previewText(conv)"
                  >
                    {{ previewText(conv) }}
                  </p>
                </TooltipTrigger>
                <TooltipContent
                  side="bottom"
                  align="start"
                  class="max-w-sm text-xs"
                >
                  {{ previewText(conv) }}
                </TooltipContent>
              </Tooltip>

              <div class="flex items-center gap-1.5 mt-2 flex-wrap">
                <span
                  :class="[
                    'inline-flex items-center rounded-md px-1.5 py-0.5 text-xs font-medium',
                    getChannelPillClass(),
                  ]"
                >
                  {{ getChannelBadgeLabel(conv.channel) }}
                </span>
                <span
                  :class="[
                    'inline-flex items-center gap-1 rounded-md px-1.5 py-0.5 text-xs font-medium',
                    getStatusPillClass(conv.status, conv.needs_human_review),
                  ]"
                >
                  <component
                    :is="getStatusIconForPill(conv.status, conv.needs_human_review)"
                    class="h-2.5 w-2.5 shrink-0"
                  />
                  {{ getStatusPillLabel(conv.status, conv.needs_human_review) }}
                </span>
                <span class="text-[10px] text-muted-foreground flex items-center gap-0.5 ml-auto">
                  <MessageCircle class="h-2.5 w-2.5 shrink-0" />
                  {{ conv.message_count || 0 }}
                </span>
              </div>
            </div>
          </div>
        </button>
      </div>
    </ScrollArea>

    <!-- Pagination -->
    <div
      v-if="totalPages > 1"
      class="p-3 border-t border-border flex items-center justify-between bg-card"
    >
      <span class="text-xs text-muted-foreground font-manrope">Trang {{ currentPage }}/{{ totalPages }}</span>
      <div class="flex gap-1">
        <button
          type="button"
          :disabled="currentPage <= 1"
          class="w-8 h-8 flex items-center justify-center rounded-lg border border-border hover:bg-muted disabled:opacity-40 disabled:cursor-not-allowed transition-colors"
          @click="emit('page', currentPage - 1)"
        >
          <ChevronLeft class="h-4 w-4 text-muted-foreground shrink-0" />
        </button>
        <button
          type="button"
          :disabled="currentPage >= totalPages"
          class="w-8 h-8 flex items-center justify-center rounded-lg border border-border hover:bg-muted disabled:opacity-40 disabled:cursor-not-allowed transition-colors"
          @click="emit('page', currentPage + 1)"
        >
          <ChevronRight class="h-4 w-4 text-muted-foreground shrink-0" />
        </button>
      </div>
    </div>
  </div>
</template>
