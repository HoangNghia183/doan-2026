<template>
  <Popover>
    <PopoverTrigger as-child>
      <Button variant="ghost" size="icon" class="relative" :title="`${unreadCount} thông báo chưa đọc`">
        <Bell class="h-5 w-5" />
        <span
          v-if="unreadCount > 0"
          class="absolute -top-1 -right-1 flex h-4 w-4 items-center justify-center rounded-full bg-destructive text-[10px] font-bold text-destructive-foreground"
        >
          {{ unreadCount > 99 ? '99+' : unreadCount }}
        </span>
      </Button>
    </PopoverTrigger>

    <PopoverContent align="end" class="w-80 p-0" :side-offset="8">
      <!-- Header -->
      <div class="flex items-center justify-between px-4 py-3 border-b">
        <span class="font-semibold text-sm">Thông báo</span>
        <Button
          v-if="notifications.length > 0"
          variant="ghost"
          size="sm"
          class="h-auto py-0.5 px-2 text-xs"
          @click="markAllRead"
        >
          Đánh dấu tất cả đã đọc
        </Button>
      </div>

      <!-- List -->
      <div class="max-h-96 overflow-y-auto">
        <div
          v-if="notifications.length === 0"
          class="flex flex-col items-center justify-center py-10 text-muted-foreground"
        >
          <BellOff class="h-8 w-8 mb-2 opacity-40" />
          <span class="text-sm">Không có thông báo</span>
        </div>

        <div v-else>
          <div
            v-for="notif in notifications"
            :key="notif.id"
            class="flex gap-3 px-4 py-3 border-b last:border-0 cursor-pointer hover:bg-accent/50 transition-colors"
            :class="{ 'bg-accent/30': !notif.read }"
            @click="markRead(notif.id)"
          >
            <!-- Icon by type -->
            <div
              class="mt-0.5 h-8 w-8 rounded-full flex items-center justify-center shrink-0"
              :class="iconBg(notif.type)"
            >
              <component :is="iconFor(notif.type)" class="h-4 w-4" :class="iconColor(notif.type)" />
            </div>

            <div class="flex-1 min-w-0">
              <div class="text-sm font-medium leading-snug">{{ notif.title }}</div>
              <div class="text-xs text-muted-foreground mt-0.5 line-clamp-2">{{ notif.message }}</div>
              <div class="text-[10px] text-muted-foreground/60 mt-1">
                {{ timeAgo(notif.receivedAt) }}
              </div>
            </div>

            <!-- Unread dot -->
            <div v-if="!notif.read" class="mt-1.5 h-2 w-2 rounded-full bg-primary shrink-0" />
          </div>
        </div>
      </div>

      <!-- Footer -->
      <div v-if="notifications.length > 0" class="border-t px-4 py-2">
        <Button variant="ghost" size="sm" class="w-full text-xs" @click="clear">
          Xoá tất cả
        </Button>
      </div>
    </PopoverContent>
  </Popover>
</template>

<script setup lang="ts">
import {
  AlertCircle,
  Bell,
  BellOff,
  Calendar,
  CheckCircle,
  Info,
  RefreshCw,
  XCircle,
} from 'lucide-vue-next';

import { Button } from '@/components/ui/button';
import {
  Popover,
  PopoverContent,
  PopoverTrigger,
} from '@/components/ui/popover';
import type { AppNotification } from '@/composables/useNotifications';

defineOptions({ name: 'NotificationBell' });

const props = defineProps<{
  notifications: AppNotification[];
  unreadCount: number;
}>();

const emit = defineEmits<{
  (e: 'mark-read', id: string): void;
  (e: 'mark-all-read'): void;
  (e: 'clear'): void;
}>();

function markRead(id: string) {
  emit('mark-read', id);
}

function markAllRead() {
  emit('mark-all-read');
}

function clear() {
  emit('clear');
}

// Helpers
function iconFor(type: string) {
  const map: Record<string, unknown> = {
    shift: Calendar,
    swap: RefreshCw,
    leave_approved: CheckCircle,
    leave_rejected: XCircle,
    warning: AlertCircle,
    info: Info,
  };
  return map[type] || Info;
}

function iconBg(type: string) {
  const map: Record<string, string> = {
    shift: 'bg-blue-100 dark:bg-blue-950',
    swap: 'bg-indigo-100 dark:bg-indigo-950',
    leave_approved: 'bg-green-100 dark:bg-green-950',
    leave_rejected: 'bg-red-100 dark:bg-red-950',
    warning: 'bg-amber-100 dark:bg-amber-950',
    info: 'bg-muted',
  };
  return map[type] || 'bg-muted';
}

function iconColor(type: string) {
  const map: Record<string, string> = {
    shift: 'text-blue-600',
    swap: 'text-indigo-600',
    leave_approved: 'text-green-600',
    leave_rejected: 'text-destructive',
    warning: 'text-amber-600',
    info: 'text-muted-foreground',
  };
  return map[type] || 'text-muted-foreground';
}

function timeAgo(iso: string) {
  const diff = Date.now() - new Date(iso).getTime();
  if (diff < 60_000) return 'Vừa xong';
  if (diff < 3_600_000) return `${Math.floor(diff / 60_000)} phút trước`;
  if (diff < 86_400_000) return `${Math.floor(diff / 3_600_000)} giờ trước`;
  return new Date(iso).toLocaleDateString('vi-VN');
}
</script>
