<script setup lang="ts">
import { computed } from 'vue';

import {
  Bot,
  CheckCircle2,
  ChevronLeft,
  Headphones,
  ImagePlus,
  Loader2,
  MessageCircle,
  RotateCcw,
  Send,
  Sparkles,
  User,
  X,
  MessagesSquare,
  ZoomIn,
  ZoomOut,
} from 'lucide-vue-next';

import RAGSourcesPanel from '@/components/RAGSourcesPanel.vue';
import {
  Avatar,
  AvatarFallback,
  AvatarImage,
} from '@/components/ui/avatar';
import { Button } from '@/components/ui/button';
import { ScrollArea } from '@/components/ui/scroll-area';
import { Separator } from '@/components/ui/separator';
import { renderMarkdown } from '@/composables/useMarkdown';
import {
  formatTime,
  getAvatarBg,
  getChannelLabel,
  getCustomerMessageDisplayText,
  getMessageImages,
  getSenderIcon,
  getSenderLabel,
  isAiMessage,
  isCustomerMessage,
} from '@/utils/conversation';

import ConversationList from './ConversationList.vue';
import InternalNotes from './InternalNotes.vue'
import { useConversations } from './useConversations';

const {
  selectedId, messages, newMessage, searchQuery,
  loading, loadingMessages, sendingMessage,
  messagesContainer, messagesInner, messageInput, fileInput,
  attachedImages, showCommandMenu, selectedCommandIndex,
  imageViewerOpen, viewingImage, imageScale, imagePosition, isDragging, imageLoading,
  currentPage, totalPages, activeFilter, channelFilter,
  statusStats, selectedConversation, filteredConversations, hasRAGSources, filteredCommands,
  selectConversation, clearConversationSelection, sendMessage, triggerFileInput, handleFileSelect, removeImage,
  openImageViewer, onImageLoad, closeImageViewer,
  zoomIn, zoomOut, resetZoom, handleWheel, startDrag, onDrag, endDrag,
  handleMessageInput, navigateCommands, selectCommand, closeCommandMenu, toggleCannedResponseMenu, isCannedPickerOpen, handleEnterKey,
  updateStatus, filterByStatus, filterByChannel, goToPage, refresh,
} = useConversations()

/** Chỉ một nút: AI đang xử lý → chuyển NV; nhân viên đang xử lý → chuyển AI. */
const showTransferToStaff = computed(
  () => selectedConversation.value?.status !== 'STAFF_HANDLING',
)

const handlingSubtitle = computed(() => {
  const s = selectedConversation.value?.status
  const ch = getChannelLabel(selectedConversation.value?.channel)
  if (s === 'STAFF_HANDLING') return `Nhân viên đang xử lý · ${ch}`
  if (s === 'RESOLVED' || s === 'CLOSED') return `Đã đóng · ${ch}`
  return `AI đang xử lý · ${ch}`
})

function handleMarkdownImageClick(event: MouseEvent) {
  const target = event.target as HTMLElement | null
  if (!target) return
  if (target.tagName.toLowerCase() !== 'img') return
  const image = target as HTMLImageElement
  if (image.src) {
    openImageViewer(image.src)
  }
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
</script>

<template>
  <div class="flex h-full overflow-hidden font-manrope">
    <!-- Conversation list panel -->
    <ConversationList
      :filtered-conversations="filteredConversations"
      :selected-id="selectedId"
      :loading="loading"
      :search-query="searchQuery"
      :active-filter="activeFilter"
      :channel-filter="channelFilter"
      :status-stats="statusStats"
      :current-page="currentPage"
      :total-pages="totalPages"
      @select="selectConversation"
      @refresh="refresh"
      @filter="filterByStatus"
      @filter-channel="filterByChannel"
      @page="goToPage"
      @update:search-query="searchQuery = $event"
    />

    <!-- Chat panel -->
    <div
      :class="[
        'flex-1 flex flex-col bg-[#f0f2f5] min-w-0 overflow-hidden',
        selectedId ? 'flex' : 'hidden lg:flex',
      ]"
    >
      <!-- Empty state -->
      <div
        v-if="!selectedId"
        class="hidden lg:flex flex-1 flex-col items-center justify-center text-muted-foreground"
      >
        <div class="p-4 rounded-full bg-muted mb-4">
          <MessageCircle class="h-10 w-10 opacity-50 shrink-0" />
        </div>
        <h3 class="text-base font-medium mb-1 text-muted-foreground">Chọn một hội thoại</h3>
        <p class="text-sm text-muted-foreground">Chọn hội thoại từ danh sách bên trái để bắt đầu</p>
      </div>

      <!-- Chat container -->
      <div v-if="selectedId" class="flex-1 flex flex-col h-full">
        <!-- Chat header -->
        <div class="px-3 sm:px-4 py-3 border-b border-border bg-card shadow-sm">
          <div class="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between sm:gap-2">
            <div class="flex items-center gap-2 md:gap-3 min-w-0 flex-1">
              <button
                class="flex size-11 shrink-0 items-center justify-center rounded-lg hover:bg-muted transition-colors lg:hidden"
                aria-label="Về danh sách hội thoại"
                @click="clearConversationSelection"
              >
                <ChevronLeft class="h-5 w-5 text-muted-foreground shrink-0" />
              </button>

              <Avatar class="h-10 w-10 shrink-0 ring-2 ring-sky-100">
                <AvatarImage
                  v-if="selectedConversation?.customer?.avatar_url"
                  :src="selectedConversation.customer.avatar_url"
                  class="object-cover"
                  alt=""
                />
                <AvatarFallback :class="['text-white text-sm', getAvatarBg(selectedId || '')]">
                  <span
                    v-if="selectedConversation?.customer?.name"
                    class="text-[11px] font-semibold"
                  >{{ customerInitials(selectedConversation.customer.name) }}</span>
                  <User v-else class="h-4 w-4 shrink-0" />
                </AvatarFallback>
              </Avatar>

              <div class="min-w-0 flex-1">
                <div class="font-semibold text-sm text-foreground truncate">
                  {{
                    selectedConversation?.customer?.name ||
                    selectedConversation?.customer?.email ||
                    `Khách #${selectedId?.slice(0, 6)}`
                  }}
                </div>
                <p class="text-[11px] text-muted-foreground mt-0.5">
                  {{ handlingSubtitle }}
                </p>
              </div>
            </div>

            <div class="flex flex-wrap items-center justify-end gap-2 shrink-0">
              <InternalNotes v-if="selectedId" :key="selectedId" :conversation-id="selectedId" />
              <RouterLink v-if="selectedId && selectedConversation?.customer"
                :to="{ name: 'orders', query: { conversation: selectedId } }"
                class="inline-flex min-h-11 items-center rounded-lg border border-border bg-card px-3 text-xs font-medium hover:bg-muted">Lập đơn cho khách</RouterLink>
              <Button
                v-if="showTransferToStaff"
                variant="outline"
                class="h-9 text-[11px] sm:text-xs font-semibold border-primary text-primary hover:bg-sky-50"
                @click="updateStatus('STAFF_HANDLING')"
              >
                <Headphones class="h-3.5 w-3.5 mr-1.5 shrink-0" />
                CHUYỂN NHÂN VIÊN
              </Button>
              <Button
                v-else
                variant="outline"
                class="h-9 text-[11px] sm:text-xs font-bold shadow-sm border-2 border-emerald-600 bg-emerald-50 text-emerald-900 hover:bg-emerald-600 hover:text-white hover:border-emerald-600 active:scale-[0.98] transition-colors duration-150"
                @click="updateStatus('AI_HANDLING')"
              >
                <Bot class="h-3.5 w-3.5 mr-1.5 shrink-0" />
                CHUYỂN AI XỬ LÝ
              </Button>
            </div>
          </div>
        </div>

        <!-- Messages -->
        <ScrollArea ref="messagesContainer" class="flex-1 overflow-hidden bg-card">
          <div ref="messagesInner" class="p-5 pb-6 space-y-3 min-h-[200px]">
            <div v-if="loadingMessages" class="flex justify-center py-8">
              <Loader2 class="h-5 w-5 animate-spin text-muted-foreground shrink-0" />
            </div>

            <div v-else-if="messages.length === 0" class="text-center py-16 text-muted-foreground">
              <MessageCircle class="h-10 w-10 mx-auto mb-3 opacity-30 shrink-0" />
              <p class="text-sm">Chưa có tin nhắn</p>
            </div>

            <div v-for="msg in messages" :key="msg.id" class="space-y-0.5">
              <div v-if="msg.extra_data?.type === 'storefront_event' && !msg.extra_data?.detail" class="my-3 border-l-2 border-primary bg-accent/60 px-3 py-2 text-sm">
                <div class="flex flex-wrap items-center justify-between gap-1 text-xs text-muted-foreground">
                  <span>{{ isCustomerMessage(msg.sender) ? 'Khách tại cửa hàng' : 'Cửa hàng' }}</span>
                  <time :datetime="msg.created_at">{{ formatTime(msg.created_at) }}</time>
                </div>
                <p class="mt-1 break-words">{{ msg.content.replace(/^(Đơn MM-[A-Z0-9]+ đã thanh toán) mô phỏng\.$/, '$1.') }}</p>
              </div>
              <div v-else :class="['flex items-end gap-2', isCustomerMessage(msg.sender) ? 'justify-start' : 'justify-end']">
                <Avatar v-if="isCustomerMessage(msg.sender)" class="h-8 w-8 shrink-0">
                  <AvatarFallback :class="['text-white', getAvatarBg(selectedId || '')]">
                    <User class="h-4 w-4 shrink-0" />
                  </AvatarFallback>
                </Avatar>

                <div
                  :class="[
                    'min-w-0 max-w-[88%] break-words rounded-xl px-3 py-2 sm:max-w-[75%]',
                    isCustomerMessage(msg.sender)
                      ? 'bg-card border border-border rounded-bl-sm'
                      : isAiMessage(msg.sender)
                        ? 'bg-accent text-accent-foreground rounded-br-sm'
                        : 'bg-primary text-primary-foreground rounded-br-sm',
                  ]"
                >
                  <div :class="['flex items-center gap-1.5 mb-1 text-[11px] font-medium', isCustomerMessage(msg.sender) ? 'text-muted-foreground' : 'opacity-80']">
                    <component :is="getSenderIcon(msg.sender)" class="h-3 w-3 shrink-0" />
                    <span>{{ msg.extra_data?.detail && isAiMessage(msg.sender) ? 'Chatbot cửa hàng' : getSenderLabel(msg.sender) }}</span>
                  </div>

                  <div v-if="getMessageImages(msg).length > 0" class="flex flex-wrap gap-2 mb-2">
                    <div
                      v-for="(imgUrl, imgIdx) in getMessageImages(msg)"
                      :key="imgIdx"
                      class="relative cursor-pointer group"
                      @click="openImageViewer(imgUrl)"
                    >
                      <img
                        :src="imgUrl"
                        :alt="`Ảnh ${imgIdx + 1}`"
                        class="max-w-[200px] max-h-[200px] rounded-lg object-cover hover:opacity-90 transition-opacity"
                      />
                      <div class="absolute inset-0 flex items-center justify-center bg-black/0 group-hover:bg-black/20 rounded-lg transition-colors">
                        <ZoomIn class="h-6 w-6 text-white opacity-0 group-hover:opacity-100 transition-opacity drop-shadow-lg shrink-0" />
                      </div>
                    </div>
                  </div>

                  <template v-if="msg.content && msg.content !== '[Hình ảnh]'">
                    <p
                      v-if="isCustomerMessage(msg.sender) && getCustomerMessageDisplayText(msg)"
                      class="text-[13px] leading-relaxed whitespace-pre-wrap text-foreground"
                    >
                      {{ getCustomerMessageDisplayText(msg) }}
                    </p>
                    <div
                      v-else-if="!isCustomerMessage(msg.sender)"
                      class="chat-markdown text-[13px] leading-relaxed"
                      v-html="renderMarkdown(msg.content)"
                      @click="handleMarkdownImageClick"
                    />
                  </template>

                  <section v-if="msg.extra_data?.order_contact" class="mt-3 rounded-lg border border-border bg-card px-3 py-2.5 text-xs text-foreground">
                    <p class="mb-2 font-semibold">Thông tin giao hàng · {{ msg.extra_data.order_contact.order_id }}</p>
                    <dl class="grid grid-cols-[max-content_minmax(0,1fr)] gap-x-3 gap-y-1.5">
                      <dt class="text-muted-foreground">Người nhận</dt>
                      <dd class="break-words">{{ msg.extra_data.order_contact.recipient_name }}</dd>
                      <dt class="text-muted-foreground">Điện thoại</dt>
                      <dd class="break-words">{{ msg.extra_data.order_contact.phone }}</dd>
                      <dt class="text-muted-foreground">Địa chỉ</dt>
                      <dd class="break-words">{{ msg.extra_data.order_contact.address }}</dd>
                    </dl>
                  </section>

                  <div :class="['flex items-center gap-2 mt-1.5 text-[10px]', isCustomerMessage(msg.sender) ? 'text-muted-foreground' : 'opacity-60']">
                    <span>{{ formatTime(msg.created_at) }}</span>
                    <span v-if="msg.confidence" class="flex items-center gap-0.5">
                      <Sparkles class="h-2.5 w-2.5 shrink-0" />
                      {{ (msg.confidence * 100).toFixed(0) }}%
                    </span>
                  </div>
                </div>

                <Avatar v-if="!isCustomerMessage(msg.sender)" class="h-8 w-8 shrink-0">
                  <AvatarImage
                    v-if="!isAiMessage(msg.sender) && selectedConversation?.assigned_staff_avatar_url"
                    :src="selectedConversation.assigned_staff_avatar_url"
                    class="object-cover"
                    alt=""
                  />
                  <AvatarFallback :class="['text-white', isAiMessage(msg.sender) ? 'bg-emerald-500' : 'bg-primary']">
                    <component :is="getSenderIcon(msg.sender)" class="h-4 w-4 shrink-0" />
                  </AvatarFallback>
                </Avatar>
              </div>

              <div v-if="isAiMessage(msg.sender) && hasRAGSources(msg)" class="flex justify-end pr-10">
                <RAGSourcesPanel
                  :products="msg.extra_data?.rag_products"
                  :kb-documents="msg.extra_data?.kb_documents"
                  :rewritten-query="msg.extra_data?.rewritten_query"
                />
              </div>
            </div>
          </div>
        </ScrollArea>

        <!-- Composer -->
        <div class="p-4 border-t border-border bg-card shadow-[0_-4px_24px_-12px_rgba(15,23,42,0.12)]">
          <!-- Attached images preview -->
          <div v-if="attachedImages.length > 0" class="flex gap-2 mb-3 flex-wrap">
            <div v-for="(img, index) in attachedImages" :key="index" class="relative group">
              <div class="relative">
                <img
                  :src="img.preview"
                  :alt="`Ảnh ${index + 1}`"
                  :class="['h-16 w-16 object-cover rounded-lg border', img.error ? 'border-red-300' : 'border-border', img.uploading ? 'opacity-50' : '']"
                />
                <div v-if="img.uploading" class="absolute inset-0 flex items-center justify-center bg-white/50 rounded-lg">
                  <Loader2 class="h-5 w-5 animate-spin text-primary shrink-0" />
                </div>
                <div v-if="img.uploaded && !img.uploading" class="absolute bottom-1 right-1 h-4 w-4 bg-emerald-500 rounded-full flex items-center justify-center">
                  <CheckCircle2 class="h-3 w-3 text-white shrink-0" />
                </div>
              </div>
              <button
                :disabled="img.uploading"
                class="absolute -top-2 -right-2 h-5 w-5 bg-red-500 text-white rounded-full flex items-center justify-center opacity-0 group-hover:opacity-100 transition-opacity disabled:opacity-50"
                @click="removeImage(index)"
              >
                <X class="h-3 w-3 shrink-0" />
              </button>
            </div>
          </div>

          <div class="flex min-w-0">
            <input ref="fileInput" type="file" accept="image/*" multiple class="hidden" @change="handleFileSelect" />

            <div class="flex-1 min-w-0 flex flex-col rounded-2xl border border-border bg-card shadow-sm">
              <div class="relative">
                <textarea
                  ref="messageInput"
                  v-model="newMessage"
                  placeholder="Nhập tin nhắn..."
                  rows="1"
                  class="w-full min-h-[48px] max-h-[120px] border-0 bg-card px-4 py-3 pr-14 text-sm resize-none focus:outline-none focus:ring-0 placeholder:text-muted-foreground overflow-y-auto font-manrope transition-colors rounded-t-2xl"
                  style="scrollbar-width: thin; scrollbar-color: transparent transparent"
                  @keydown.enter.exact.prevent="handleEnterKey"
                  @keydown.arrow-down.prevent="navigateCommands(1)"
                  @keydown.arrow-up.prevent="navigateCommands(-1)"
                  @keydown.escape="closeCommandMenu"
                  @input="handleMessageInput"
                />
                <span class="absolute right-3 bottom-3 text-[10px] text-slate-300 pointer-events-none">Enter ↵</span>

                <!-- Command menu -->
                <div
                  v-if="showCommandMenu"
                  id="reply-template-picker"
                  class="absolute inset-x-0 bottom-full z-[200] mb-2 max-h-[min(280px,48dvh)] w-full max-w-md overflow-y-auto rounded-lg border border-border bg-card shadow-md"
                >
                  <div class="p-2">
                    <div class="text-xs text-muted-foreground px-2 py-1 mb-1">
                      Câu trả lời mẫu
                    </div>
                    <div
                      v-for="(cmd, index) in filteredCommands"
                      :key="cmd.id"
                      :class="[
                        'flex items-start gap-2 px-3 py-2 rounded-lg cursor-pointer transition-colors',
                        index === selectedCommandIndex ? 'bg-accent text-accent-foreground' : 'hover:bg-muted',
                      ]"
                      @click="selectCommand(cmd)"
                    >
                      <div class="flex-1 min-w-0">
                        <div class="flex items-center gap-2">
                          <code class="text-xs font-mono text-primary">{{ cmd.shortcut }}</code>
                          <span class="text-xs text-muted-foreground">{{ cmd.title }}</span>
                        </div>
                        <div class="text-xs text-muted-foreground mt-1 line-clamp-2">
                          {{ cmd.content || '' }}
                        </div>
                      </div>
                    </div>
                    <div v-if="filteredCommands.length === 0" class="px-3 py-2 text-sm text-muted-foreground">
                      Không tìm thấy câu trả lời mẫu
                    </div>
                  </div>
                </div>
              </div>

              <div class="flex flex-wrap items-center justify-between gap-2 rounded-b-2xl border-t border-border bg-muted/40 px-3 py-2">
                <div class="flex items-center gap-0.5 sm:gap-1">
                  <button
                    type="button"
                    class="grid size-10 shrink-0 place-items-center rounded-md text-muted-foreground transition-colors hover:bg-accent hover:text-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring"
                    :class="sendingMessage ? 'opacity-40 pointer-events-none' : ''"
                    aria-label="Đính kèm ảnh"
                    title="Đính kèm ảnh"
                    @click="triggerFileInput"
                  >
                    <ImagePlus class="h-5 w-5 shrink-0" />
                  </button>
                  <button
                    type="button"
                    :class="[
                      'inline-flex min-h-10 items-center gap-2 rounded-md border px-2.5 text-xs font-medium transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring sm:px-3 sm:text-sm',
                      isCannedPickerOpen
                        ? 'border-primary/25 bg-accent text-primary'
                        : 'border-transparent text-muted-foreground hover:bg-accent hover:text-foreground',
                    ]"
                    :aria-expanded="showCommandMenu"
                    :aria-controls="showCommandMenu ? 'reply-template-picker' : undefined"
                    :title="isCannedPickerOpen ? 'Đóng câu trả lời mẫu' : 'Mở câu trả lời mẫu'"
                    @click.stop="toggleCannedResponseMenu"
                  >
                    <MessagesSquare class="size-4 shrink-0" stroke-width="1.5" aria-hidden="true" />
                    Câu trả lời mẫu
                  </button>
                </div>

                <button
                  type="button"
                  :disabled="(!newMessage.trim() && attachedImages.length === 0) || sendingMessage"
                  class="inline-flex min-h-10 shrink-0 items-center gap-2 rounded-md bg-primary px-3 text-xs font-semibold text-primary-foreground transition-colors hover:bg-primary/90 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring disabled:cursor-not-allowed disabled:opacity-50 sm:text-sm"
                  @click="sendMessage"
                >
                  Gửi tin nhắn
                  <Send v-if="!sendingMessage" class="h-4 w-4 shrink-0 opacity-90" />
                  <Loader2 v-else class="h-4 w-4 animate-spin shrink-0" />
                </button>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  </div>

  <!-- Image viewer -->
  <Teleport to="body">
    <div v-show="imageViewerOpen" class="fixed inset-0 z-50" @keydown.escape="closeImageViewer">
      <div class="absolute inset-0 bg-black/90 backdrop-blur-sm" @click="closeImageViewer" />

      <div class="absolute inset-0 flex flex-col items-center justify-center p-4" @wheel.prevent="handleWheel">
        <div class="absolute top-4 left-1/2 -translate-x-1/2 z-10 flex items-center gap-2 bg-black/60 rounded-full px-4 py-2 backdrop-blur-sm">
          <button class="w-8 h-8 flex items-center justify-center text-white hover:bg-white/20 rounded-full transition-colors" :disabled="imageScale <= 0.5" @click="zoomOut">
            <ZoomOut class="h-4 w-4 shrink-0" />
          </button>
          <span class="text-white text-sm min-w-[60px] text-center">{{ Math.round(imageScale * 100) }}%</span>
          <button class="w-8 h-8 flex items-center justify-center text-white hover:bg-white/20 rounded-full transition-colors" :disabled="imageScale >= 5" @click="zoomIn">
            <ZoomIn class="h-4 w-4 shrink-0" />
          </button>
          <Separator orientation="vertical" class="h-4 bg-white/30" />
          <button class="w-8 h-8 flex items-center justify-center text-white hover:bg-white/20 rounded-full transition-colors" @click="resetZoom">
            <RotateCcw class="h-4 w-4 shrink-0" />
          </button>
        </div>

        <button class="absolute top-4 right-4 z-10 w-8 h-8 flex items-center justify-center text-white hover:bg-white/20 rounded-full transition-colors" @click="closeImageViewer">
          <X class="h-5 w-5 shrink-0" />
        </button>

        <div
          class="flex items-center justify-center w-full h-full overflow-hidden select-none"
          :class="imageScale > 1 ? 'cursor-grab' : 'cursor-default'"
          :style="isDragging ? 'cursor: grabbing' : ''"
          @mousedown="startDrag"
          @mousemove="onDrag"
          @mouseup="endDrag"
          @mouseleave="endDrag"
          @click.self="closeImageViewer"
        >
          <div v-if="imageLoading" class="absolute flex items-center justify-center">
            <Loader2 class="h-8 w-8 animate-spin text-white shrink-0" />
          </div>
          <img
            v-if="viewingImage"
            :src="viewingImage"
            alt="Xem ảnh"
            class="max-w-[90vw] max-h-[85vh] object-contain transition-transform duration-100"
            :class="imageLoading ? 'opacity-0' : 'opacity-100'"
            :style="{ transform: `scale(${imageScale}) translate(${imagePosition.x / imageScale}px, ${imagePosition.y / imageScale}px)` }"
            draggable="false"
            @load="onImageLoad"
          />
        </div>

        <div class="absolute bottom-4 left-1/2 -translate-x-1/2 text-white/60 text-xs pointer-events-none">
          Cuộn chuột để zoom • Kéo để di chuyển • Click ngoài để đóng
        </div>
      </div>
    </div>
  </Teleport>
</template>
