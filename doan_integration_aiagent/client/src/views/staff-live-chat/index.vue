<template>
  <div class="flex h-screen overflow-hidden font-manrope">
    <!-- Left: Assigned conversation list -->
    <div
      :class="[
        'flex-col bg-card border-r border-border',
        'w-full lg:w-[340px]',
        selectedId ? 'hidden lg:flex' : 'flex',
      ]"
    >
      <!-- Header -->
      <div class="px-4 py-4 border-b border-border">
        <div class="flex items-center justify-between">
          <div>
            <h2 class="text-base font-semibold text-foreground">Hội thoại được giao</h2>
            <p class="text-xs text-muted-foreground mt-0.5">{{ conversations.length }} cuộc hội thoại đang chờ</p>
          </div>
          <Button variant="ghost" size="icon" @click="loadConversations" :disabled="loading">
            <RefreshCcw :class="['h-4 w-4', { 'animate-spin': loading }]" />
          </Button>
        </div>
      </div>

      <!-- List -->
      <ScrollArea class="flex-1 overflow-hidden">
        <div v-if="loading && conversations.length === 0" class="p-4 space-y-3">
          <Skeleton v-for="i in 5" :key="i" class="h-[76px] w-full rounded-lg" />
        </div>

        <div
          v-else-if="conversations.length === 0"
          class="flex flex-col items-center justify-center py-20 text-muted-foreground"
        >
          <MessagesSquare class="h-10 w-10 mb-3 opacity-40" />
          <p class="text-sm font-medium">Chưa có hội thoại được giao</p>
          <p class="text-xs opacity-60 mt-1">Hội thoại sẽ xuất hiện khi khách cần hỗ trợ</p>
        </div>

        <div v-else class="p-2 space-y-1">
          <button
            v-for="conv in conversations"
            :key="conv.id"
            class="w-full p-3 text-left rounded-lg transition-colors"
            :class="[
              selectedId === conv.id
                ? 'bg-accent text-accent-foreground'
                : 'hover:bg-accent/50',
            ]"
            @click="selectConversation(conv.id)"
          >
            <div class="flex items-start gap-3">
              <Avatar class="h-9 w-9 shrink-0">
                <AvatarFallback :class="['text-white text-sm', getAvatarBg(conv.id)]">
                  <User class="h-4 w-4" />
                </AvatarFallback>
              </Avatar>
              <div class="flex-1 min-w-0">
                <div class="flex items-center justify-between gap-1">
                  <span class="font-medium text-sm truncate">
                    {{ conv.customer?.name || conv.customer?.email || `Khách #${conv.id.slice(0, 6)}` }}
                  </span>
                  <span class="text-[10px] text-muted-foreground whitespace-nowrap">
                    {{ formatTime(conv.updated_at) }}
                  </span>
                </div>
                <div class="text-xs text-muted-foreground line-clamp-1 mt-0.5">
                  {{ conv.last_message_preview || 'Chưa có tin nhắn' }}
                </div>
                <div class="flex items-center gap-2 mt-1">
                  <Badge
                    v-if="conv.needs_human_review"
                    variant="destructive"
                    class="text-[9px] px-1.5 py-0"
                  >
                    <AlertTriangle class="h-2.5 w-2.5 mr-0.5" />
                    Cần hỗ trợ
                  </Badge>
                  <Badge variant="secondary" class="text-[9px] px-1.5 py-0">
                    {{ conv.detected_language?.toUpperCase() || 'VI' }}
                  </Badge>
                </div>
              </div>
            </div>
          </button>
        </div>
      </ScrollArea>
    </div>

    <!-- Right: Conversation thread + reply -->
    <div
      :class="[
        'flex-1 flex flex-col bg-background min-w-0',
        selectedId ? 'flex' : 'hidden lg:flex',
      ]"
    >
      <!-- Empty state -->
      <div
        v-if="!selectedId"
        class="hidden lg:flex flex-1 flex-col items-center justify-center text-muted-foreground"
      >
        <div class="p-4 rounded-full bg-muted/50 mb-4">
          <MessageCircle class="h-10 w-10 opacity-40" />
        </div>
        <h3 class="text-base font-medium mb-1 text-foreground">Chọn một hội thoại</h3>
        <p class="text-sm">Chọn từ danh sách bên trái để bắt đầu trả lời</p>
      </div>

      <!-- Conversation thread -->
      <div v-if="selectedId" class="flex-1 flex flex-col overflow-hidden">
        <!-- Header -->
        <div class="px-4 py-3 border-b border-border bg-card">
          <div class="flex items-center justify-between gap-2">
            <div class="flex items-center gap-2 min-w-0 flex-1">
              <Button
                variant="ghost"
                size="icon"
                class="lg:hidden h-8 w-8 shrink-0 -ml-1"
                @click="selectedId = null"
              >
                <ChevronLeft class="h-5 w-5" />
              </Button>
              <Avatar class="h-8 w-8 shrink-0">
                <AvatarFallback :class="['text-white text-sm', getAvatarBg(selectedId || '')]">
                  <User class="h-4 w-4" />
                </AvatarFallback>
              </Avatar>
              <div class="min-w-0 flex-1">
                <div class="font-medium text-sm truncate">
                  {{
                    selectedConversation?.customer?.name ||
                    selectedConversation?.customer?.email ||
                    `Khách #${selectedId?.slice(0, 6)}`
                  }}
                </div>
                <div class="flex items-center gap-2">
                  <Badge
                    v-if="selectedConversation?.needs_human_review"
                    variant="destructive"
                    class="text-[9px]"
                  >
                    <AlertTriangle class="h-2.5 w-2.5 mr-0.5" />
                    Cần hỗ trợ
                  </Badge>
                  <span class="text-xs text-muted-foreground">
                    {{ selectedConversation?.channel || 'widget' }}
                  </span>
                  <span
                    v-if="selectedConversation?.detected_language"
                    class="text-xs text-muted-foreground uppercase"
                  >
                    {{ selectedConversation.detected_language }}
                  </span>
                </div>
              </div>
            </div>
          </div>
        </div>

        <!-- Messages -->
        <ScrollArea ref="messagesContainer" class="flex-1 overflow-hidden">
          <div ref="messagesInner" class="p-5 pb-6 space-y-3">
            <div v-if="loadingMessages" class="flex justify-center py-8">
              <Loader2 class="h-5 w-5 animate-spin text-muted-foreground" />
            </div>
            <div v-else-if="messages.length === 0" class="text-center py-16 text-muted-foreground">
              <MessageCircle class="h-8 w-8 mx-auto mb-2 opacity-30" />
              <p class="text-sm">Chưa có tin nhắn</p>
            </div>

            <div
              v-for="msg in messages"
              :key="msg.id"
              :class="[
                'flex items-end gap-2',
                isCustomerMessage(msg.sender) ? 'justify-start' : 'justify-end',
              ]"
            >
              <Avatar v-if="isCustomerMessage(msg.sender)" class="h-7 w-7 shrink-0">
                <AvatarFallback :class="['text-white text-xs', getAvatarBg(selectedId || '')]">
                  <User class="h-3.5 w-3.5" />
                </AvatarFallback>
              </Avatar>

              <div
                :class="[
                  'max-w-[70%] rounded-2xl px-4 py-2.5',
                  isCustomerMessage(msg.sender)
                    ? 'bg-card dark:bg-slate-700 border border-border dark:border-slate-600 shadow-sm rounded-bl-sm'
                    : isAiMessage(msg.sender)
                      ? 'bg-emerald-500 text-white rounded-br-sm'
                      : 'bg-primary text-primary-foreground rounded-br-sm',
                ]"
              >
                <div
                  :class="[
                    'flex items-center gap-1.5 mb-1 text-[11px] font-medium',
                    isCustomerMessage(msg.sender)
                      ? 'text-muted-foreground dark:text-slate-300'
                      : 'opacity-80',
                  ]"
                >
                  <component :is="getSenderIcon(msg.sender)" class="h-3 w-3" />
                  <span>{{ getSenderLabel(msg.sender) }}</span>
                </div>
                <p class="text-[13px] leading-relaxed whitespace-pre-wrap">{{ msg.content }}</p>
                <div class="flex items-center gap-2 mt-1.5 text-[10px] opacity-60">
                  <span>{{ formatTime(msg.created_at) }}</span>
                  <span v-if="msg.confidence" class="flex items-center gap-0.5">
                    <Sparkles class="h-2.5 w-2.5" />
                    {{ (msg.confidence * 100).toFixed(0) }}%
                  </span>
                </div>
              </div>

              <Avatar v-if="!isCustomerMessage(msg.sender)" class="h-7 w-7 shrink-0">
                <AvatarFallback
                  :class="['text-white text-xs', isAiMessage(msg.sender) ? 'bg-emerald-500' : 'bg-primary']"
                >
                  <component :is="getSenderIcon(msg.sender)" class="h-3.5 w-3.5" />
                </AvatarFallback>
              </Avatar>
            </div>
          </div>
        </ScrollArea>

        <!-- Reply input -->
        <div class="p-4 border-t border-border bg-card">
          <div class="flex items-end gap-2">
            <Textarea
              ref="replyInput"
              v-model="replyText"
              @keydown.enter.exact.prevent="sendReply"
              placeholder="Nhập tin nhắn trả lời... (Enter để gửi)"
              :rows="1"
              class="flex-1 min-h-[44px] max-h-[120px] rounded-xl resize-none"
            />
            <Button
              @click="sendReply"
              :disabled="!replyText.trim() || sendingReply"
              size="icon"
              class="h-10 w-10 rounded-xl shrink-0"
            >
              <Send v-if="!sendingReply" class="h-4 w-4" />
              <Loader2 v-else class="h-4 w-4 animate-spin" />
            </Button>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import {
  computed,
  nextTick,
  onMounted,
  ref,
  watch,
} from 'vue';

import {
  AlertTriangle,
  ChevronLeft,
  Loader2,
  MessageCircle,
  MessagesSquare,
  RefreshCcw,
  Send,
  Sparkles,
  User,
} from 'lucide-vue-next';

import {
  Avatar,
  AvatarFallback,
} from '@/components/ui/avatar';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { ScrollArea } from '@/components/ui/scroll-area';
import { Skeleton } from '@/components/ui/skeleton';
import { Textarea } from '@/components/ui/textarea';
import apiClient from '@/services/api';
import type {
  Conversation,
  Message,
} from '@/types/conversation';
import {
  formatTime,
  getAvatarBg,
  getSenderIcon,
  getSenderLabel,
  isAiMessage,
  isCustomerMessage,
} from '@/utils/conversation';

// State
const conversations = ref<Conversation[]>([])
const selectedId = ref<string | null>(null)
const messages = ref<Message[]>([])
const replyText = ref('')
const loading = ref(false)
const loadingMessages = ref(false)
const sendingReply = ref(false)
const messagesContainer = ref<InstanceType<typeof ScrollArea> | null>(null)
const messagesInner = ref<HTMLDivElement | null>(null)
const replyInput = ref<{ $el: HTMLTextAreaElement } | null>(null)

const selectedConversation = computed(
  () => conversations.value.find((c) => c.id === selectedId.value) || null,
)

const loadConversations = async () => {
  loading.value = true
  try {
    const response = await apiClient.get('/conversations/staff/assigned')
    conversations.value = response.data.conversations || []
  } catch (error) {
    console.error('Failed to load assigned conversations:', error)
  } finally {
    loading.value = false
  }
}

const loadMessages = async (id: string) => {
  loadingMessages.value = true
  try {
    const response = await apiClient.get(`/conversations/${id}`)
    messages.value = response.data.messages || []
    await nextTick()
    scrollToBottom()
  } catch (error) {
    console.error('Failed to load messages:', error)
  } finally {
    loadingMessages.value = false
  }
}

const selectConversation = (id: string) => {
  selectedId.value = id
  loadMessages(id)
  nextTick(() => replyInput.value?.$el?.focus())
}

const sendReply = async () => {
  if (!replyText.value.trim() || !selectedId.value) return
  const content = replyText.value
  replyText.value = ''
  sendingReply.value = true

  try {
    const response = await apiClient.post(`/chat/${selectedId.value}/staff-message`, {
      content,
    })
    messages.value.push({
      id: response.data.id,
      sender: response.data.sender?.toLowerCase() || 'staff',
      content: response.data.content,
      confidence: null,
      model_used: null,
      created_at: response.data.created_at,
    })
  } catch (error) {
    console.error('Failed to send reply:', error)
    replyText.value = content
  } finally {
    sendingReply.value = false
  }
}

const scrollToBottom = (smooth = false) => {
  nextTick(() => {
    if (messagesInner.value) {
      const last = messagesInner.value.lastElementChild
      last?.scrollIntoView({ behavior: smooth ? 'smooth' : 'auto', block: 'end' })
    }
  })
}

// Auto-scroll when new message arrives
watch(
  () => messages.value.length,
  (newLen, oldLen) => {
    if (newLen > oldLen) scrollToBottom(true)
  },
)

// Listen for WebSocket new messages
onMounted(() => {
  loadConversations()

  addEventListener('ws:new_message', ((event: CustomEvent) => {
    const msg = event.detail
    if (msg.conversation_id === selectedId.value) {
      const exists = messages.value.some((m) => m.id === msg.id)
      if (!exists) {
        messages.value.push({
          id: msg.id,
          sender: msg.sender?.toLowerCase() || msg.sender,
          content: msg.content,
          confidence: msg.confidence || null,
          model_used: null,
          created_at: new Date().toISOString(),
        })
      }
    }
    loadConversations()
  }) as EventListener)

  addEventListener('ws:new_conversation', (() => {
    loadConversations()
  }) as EventListener)
})
</script>
