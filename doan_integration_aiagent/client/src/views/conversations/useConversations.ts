import {
  computed,
  nextTick,
  onMounted,
  ref,
  watch,
} from 'vue';
import { useRoute, useRouter } from 'vue-router';

import { useAuth } from '@/composables/useAuth';
import apiClient from '@/services/api';
import type {
  AttachedImage,
  CannedResponse,
  Conversation,
  ConversationStats,
  Message,
} from '@/types/conversation';

const UUID_RE =
  /^[0-9a-f]{8}-[0-9a-f]{4}-[1-5][0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i

function normalizeConversationQueryParam(q: unknown): string | null {
  const raw = Array.isArray(q) ? q[0] : q
  if (typeof raw !== 'string' || !raw.trim()) return null
  const id = raw.trim()
  return UUID_RE.test(id) ? id : null
}

/** Gộp chi tiết GET /conversations/:id vào dạng Conversation (cho sidebar). */
function conversationFromDetailPayload(d: Record<string, unknown>): Conversation {
  const msgs = (d.messages as Array<{ content?: string }> | undefined) || []
  const last = msgs[msgs.length - 1]
  const lastContent = last?.content ?? null
  return {
    id: String(d.id),
    status: String(d.status),
    channel: String(d.channel),
    customer: (d.customer as Conversation['customer']) ?? null,
    assigned_staff_id: (d.assigned_staff_id as string | null) ?? null,
    assigned_staff_name: (d.assigned_staff_name as string | null) ?? null,
    assigned_staff_avatar_url: (d.assigned_staff_avatar_url as string | null) ?? null,
    ai_messages_count: Number(d.ai_messages_count ?? 0),
    staff_messages_count: Number(d.staff_messages_count ?? 0),
    ai_confidence_avg: (d.ai_confidence_avg as number | null) ?? null,
    last_message_preview: lastContent ? lastContent.slice(0, 160) : null,
    created_at: String(d.created_at),
    updated_at: String(d.updated_at),
    resolved_at: (d.resolved_at as string | null) ?? null,
    last_message: lastContent,
    message_count: msgs.length,
    needs_human_review: Boolean(d.needs_human_review),
    handoff_reason: (d.handoff_reason as string | null) ?? null,
    handoff_at: (d.handoff_at as string | null) ?? null,
    csat_score: (d.csat_score as number | null) ?? null,
    csat_comment: (d.csat_comment as string | null) ?? null,
    csat_submitted_at: (d.csat_submitted_at as string | null) ?? null,
    detected_language: (d.detected_language as string | null) ?? null,
  }
}
import { getMessageImages } from '@/utils/conversation';

export function useConversations() {
  const { currentUser } = useAuth()
  const route = useRoute()
  const router = useRouter()

  const conversations = ref<Conversation[]>([])
  const selectedId = ref<string | null>(null)
  const messages = ref<Message[]>([])
  const newMessage = ref('')
  const searchQuery = ref('')
  const loading = ref(false)
  const loadingMessages = ref(false)
  const sendingMessage = ref(false)
  const messagesContainer = ref<any>(null)
  const messagesInner = ref<HTMLDivElement | null>(null)
  const messageInput = ref<HTMLTextAreaElement | null>(null)
  const fileInput = ref<HTMLInputElement | null>(null)
  const attachedImages = ref<AttachedImage[]>([])

  const cannedResponses = ref<CannedResponse[]>([])
  const showCommandMenu = ref(false)
  const commandMenuQuery = ref('')
  const selectedCommandIndex = ref(0)
  /** Mở từ nút "Câu trả lời mẫu" — không đóng menu khi gõ (khác lệnh /shortcut). */
  const commandMenuFromPicker = ref(false)

  const imageViewerOpen = ref(false)
  const viewingImage = ref<string>('')
  const imageScale = ref(1)
  const imagePosition = ref({ x: 0, y: 0 })
  const isDragging = ref(false)
  const dragStart = ref({ x: 0, y: 0 })
  const preloadedImages = new Set<string>()
  const imageLoading = ref(false)

  const currentPage = ref(1)
  const totalPages = ref(1)
  const pageSize = 20

  const stats = ref<ConversationStats>({
    total: 0,
    ai_handling: 0,
    staff_handling: 0,
    resolved: 0,
    avg_ai_confidence: null,
  })

  const activeFilter = ref<string | null>(null)
  const channelFilter = ref<string | null>(null)

  const handoffCount = computed(
    () => conversations.value.filter((c) => c.needs_human_review && c.status !== 'RESOLVED').length,
  )

  const statusStats = computed(() => [
    { key: null, label: 'Tất cả', count: stats.value.total },
    { key: 'AI_HANDLING', label: 'AI', count: stats.value.ai_handling },
    { key: 'STAFF_HANDLING', label: 'NV', count: stats.value.staff_handling },
    { key: 'HANDOFF', label: 'Handoff', count: handoffCount.value },
  ])

  const selectedConversation = computed(
    () => conversations.value.find((c) => c.id === selectedId.value) || null,
  )

  const filteredConversations = computed(() => {
    let result = conversations.value
    if (activeFilter.value === 'HANDOFF') {
      result = result.filter((c) => c.needs_human_review && c.status !== 'RESOLVED')
    } else if (activeFilter.value) {
      result = result.filter((c) => c.status === activeFilter.value)
    }
    if (searchQuery.value) {
      const query = searchQuery.value.toLowerCase()
      result = result.filter(
        (c) =>
          c.customer?.email?.toLowerCase().includes(query) ||
          c.customer?.name?.toLowerCase().includes(query) ||
          c.last_message_preview?.toLowerCase().includes(query) ||
          (c.last_message && c.last_message.toLowerCase().includes(query)),
      )
    }
    return result
  })

  const hasRAGSources = (msg: Message): boolean => {
    const extra = msg.extra_data
    if (!extra) return false
    return (
      (Array.isArray(extra.rag_products) && extra.rag_products.length > 0) ||
      (Array.isArray(extra.kb_documents) && extra.kb_documents.length > 0)
    )
  }

  const filteredCommands = computed(() => {
    if (!commandMenuQuery.value) return cannedResponses.value.slice(0, 10)
    const query = commandMenuQuery.value.toLowerCase()
    return cannedResponses.value
      .filter(
        (cmd) =>
          cmd.shortcut.toLowerCase().includes(query) ||
          cmd.title.toLowerCase().includes(query) ||
          cmd.content.toLowerCase().includes(query) ||
          cmd.tags.some((tag) => tag.toLowerCase().includes(query)),
      )
      .slice(0, 10)
  })

  const loadConversations = async () => {
    loading.value = true
    try {
      const params: Record<string, string | number> = {
        page: currentPage.value,
        page_size: pageSize,
        sort_by: 'updated_at',
        sort_order: 'desc',
      }
      if (activeFilter.value && activeFilter.value !== 'HANDOFF') params.status = activeFilter.value
      if (activeFilter.value === 'HANDOFF') params.needs_human_review = 'true'
      if (channelFilter.value) params.channel = channelFilter.value

      const response = await apiClient.get('/conversations/', { params })
      const list = response.data.conversations as Conversation[]
      conversations.value = list
      totalPages.value = response.data.total_pages
      const sid = selectedId.value
      if (sid && !list.some((c) => c.id === sid)) {
        void loadMessages(sid)
      }
    } catch (error) {
      console.error('Failed to load conversations:', error)
    } finally {
      loading.value = false
    }
  }

  const loadStats = async () => {
    try {
      const response = await apiClient.get('/conversations/stats')
      stats.value = response.data
    } catch (error) {
      console.error('Failed to load stats:', error)
    }
  }

  const upsertConversationInList = (conv: Conversation) => {
    const idx = conversations.value.findIndex((c) => c.id === conv.id)
    if (idx === -1) conversations.value = [conv, ...conversations.value]
    else conversations.value[idx] = { ...conversations.value[idx], ...conv }
  }

  const loadMessages = async (conversationId: string) => {
    loadingMessages.value = true
    try {
      const response = await apiClient.get(`/conversations/${conversationId}`)
      const data = response.data as Record<string, unknown>
      messages.value = (data.messages as Message[]) || []
      upsertConversationInList(conversationFromDetailPayload(data))
      await nextTick()
      scrollToBottom()
      preloadMessageImages()
    } catch (error) {
      console.error('Failed to load messages:', error)
    } finally {
      loadingMessages.value = false
    }
  }

  /**
   * Chọn hội thoại. Mặc định ghi `?conversation=<uuid>` để deep link (vd. từ trang Liên hệ).
   */
  const selectConversation = (id: string, opts?: { syncRoute?: boolean }) => {
    selectedId.value = id
    void loadMessages(id)
    if (opts?.syncRoute !== false) {
      void router.replace({ name: 'conversations', query: { conversation: id } })
    }
  }

  const clearConversationSelection = () => {
    selectedId.value = null
    messages.value = []
    void router.replace({ name: 'conversations', query: {} })
  }

  const uploadImagesToCloudinary = async (): Promise<string[]> => {
    const uploadedUrls: string[] = []
    for (const img of attachedImages.value) {
      if (img.uploaded && img.url) { uploadedUrls.push(img.url); continue }
      try {
        img.uploading = true
        img.error = undefined
        const formData = new FormData()
        formData.append('file', img.file)
        const response = await apiClient.post('/uploads/image', formData, {
          headers: { 'Content-Type': 'multipart/form-data' },
        })
        img.url = response.data.url
        img.uploaded = true
        uploadedUrls.push(response.data.url)
      } catch {
        img.error = 'Upload thất bại'
      } finally {
        img.uploading = false
      }
    }
    return uploadedUrls
  }

  const sendMessage = async () => {
    if ((!newMessage.value.trim() && attachedImages.value.length === 0) || !selectedId.value) return
    const content = newMessage.value
    newMessage.value = ''
    sendingMessage.value = true
    try {
      let imageUrls: string[] = []
      if (attachedImages.value.length > 0) imageUrls = await uploadImagesToCloudinary()
      const response = await apiClient.post(`/chat/${selectedId.value}/staff-message`, {
        content: content || (imageUrls.length > 0 ? '[Hình ảnh]' : ''),
        images: imageUrls,
      })
      const newMsg: Message = {
        id: response.data.id,
        sender: response.data.sender.toLowerCase(),
        content: response.data.content,
        confidence: null,
        model_used: null,
        created_at: response.data.created_at,
        images: response.data.images,
        extra_data: { images: response.data.images },
      }
      // Guard: ws:new_message + loadMessages may have already inserted this message
      if (!messages.value.find((m) => m.id === newMsg.id)) {
        messages.value.push(newMsg)
      }
      attachedImages.value.forEach((img) => URL.revokeObjectURL(img.preview))
      attachedImages.value = []
      if (messageInput.value) {
        messageInput.value.style.height = '44px'
        messageInput.value.style.scrollbarColor = 'transparent transparent'
      }
    } catch {
      newMessage.value = content
    } finally {
      sendingMessage.value = false
    }
  }

  const triggerFileInput = () => fileInput.value?.click()

  const handleFileSelect = (event: Event) => {
    const target = event.target as HTMLInputElement
    const files = target.files
    if (files) {
      for (const file of Array.from(files)) {
        if (file.type.startsWith('image/')) {
          attachedImages.value.push({ file, preview: URL.createObjectURL(file) })
        }
      }
    }
    if (target) target.value = ''
  }

  const removeImage = (index: number) => {
    const img = attachedImages.value[index]
    if (img) { URL.revokeObjectURL(img.preview); attachedImages.value.splice(index, 1) }
  }

  const preloadImage = (url: string) => {
    if (!url || preloadedImages.has(url)) return
    const img = new Image()
    img.onload = () => preloadedImages.add(url)
    img.src = url
  }

  const preloadMessageImages = () => {
    for (const msg of messages.value) {
      for (const url of getMessageImages(msg)) preloadImage(url)
    }
  }

  const openImageViewer = (imageUrl: string) => {
    imageLoading.value = !preloadedImages.has(imageUrl)
    viewingImage.value = imageUrl
    imageScale.value = 1
    imagePosition.value = { x: 0, y: 0 }
    imageViewerOpen.value = true
  }

  const onImageLoad = () => {
    imageLoading.value = false
    if (viewingImage.value) preloadedImages.add(viewingImage.value)
  }

  const closeImageViewer = () => { imageViewerOpen.value = false }
  const zoomIn = () => { imageScale.value = Math.min(imageScale.value + 0.25, 5) }
  const zoomOut = () => { imageScale.value = Math.max(imageScale.value - 0.25, 0.5) }
  const resetZoom = () => { imageScale.value = 1; imagePosition.value = { x: 0, y: 0 } }

  const handleWheel = (e: WheelEvent) => {
    e.preventDefault()
    e.deltaY < 0 ? zoomIn() : zoomOut()
  }

  const startDrag = (e: MouseEvent) => {
    if (imageScale.value > 1) {
      isDragging.value = true
      dragStart.value = { x: e.clientX - imagePosition.value.x, y: e.clientY - imagePosition.value.y }
    }
  }

  const onDrag = (e: MouseEvent) => {
    if (isDragging.value) {
      imagePosition.value = { x: e.clientX - dragStart.value.x, y: e.clientY - dragStart.value.y }
    }
  }

  const endDrag = () => { isDragging.value = false }

  const autoResizeTextarea = () => {
    if (messageInput.value) {
      messageInput.value.style.height = '44px'
      const newHeight = Math.min(messageInput.value.scrollHeight, 120)
      messageInput.value.style.height = newHeight + 'px'
      messageInput.value.style.scrollbarColor =
        messageInput.value.scrollHeight > 120 ? 'var(--muted-foreground) transparent' : 'transparent transparent'
    }
  }

  const handleTextareaScroll = () => {
    if (messageInput.value && messageInput.value.scrollHeight > 120) {
      messageInput.value.style.scrollbarColor = 'var(--muted-foreground) transparent'
    }
  }

  const loadCannedResponses = async () => {
    try {
      const response = await apiClient.get('/canned-responses')
      const raw = response.data
      const list = Array.isArray(raw) ? raw : []
      cannedResponses.value = list.filter((r: CannedResponse) => r.is_active !== false)
    } catch { /* ignore */ }
  }

  const handleMessageInput = () => {
    autoResizeTextarea()
    if (commandMenuFromPicker.value && showCommandMenu.value) {
      commandMenuQuery.value = newMessage.value
      return
    }
    const text = newMessage.value
    const lastSlashIndex = text.lastIndexOf('/')
    if (lastSlashIndex !== -1) {
      const beforeSlash = text.substring(0, lastSlashIndex)
      const isCommandStart =
        lastSlashIndex === 0 ||
        (beforeSlash.length > 0 && /[\s\n]/.test(beforeSlash[beforeSlash.length - 1] ?? ''))
      if (isCommandStart) {
        const query = text.substring(lastSlashIndex + 1)
        if (!query.includes(' ')) {
          commandMenuQuery.value = query
          showCommandMenu.value = true
          commandMenuFromPicker.value = false
          selectedCommandIndex.value = 0
          return
        }
      }
    }
    showCommandMenu.value = false
    commandMenuFromPicker.value = false
  }

  const navigateCommands = (direction: number) => {
    if (!showCommandMenu.value) return
    selectedCommandIndex.value = Math.max(
      0,
      Math.min(filteredCommands.value.length - 1, selectedCommandIndex.value + direction),
    )
  }

  const selectCommand = (cmd: CannedResponse) => {
    const text = newMessage.value
    const lastSlashIndex = text.lastIndexOf('/')
    newMessage.value = lastSlashIndex !== -1
      ? text.substring(0, lastSlashIndex) + (cmd.content || '')
      : cmd.content || ''
    closeCommandMenu()
    nextTick(() => { messageInput.value?.focus(); autoResizeTextarea() })
  }

  const closeCommandMenu = () => {
    showCommandMenu.value = false
    selectedCommandIndex.value = 0
    commandMenuQuery.value = ''
    commandMenuFromPicker.value = false
  }

  const isCannedPickerOpen = computed(
    () => showCommandMenu.value && commandMenuFromPicker.value,
  )

  const toggleCannedResponseMenu = () => {
    if (showCommandMenu.value && commandMenuFromPicker.value) {
      closeCommandMenu()
      return
    }
    commandMenuFromPicker.value = true
    commandMenuQuery.value = ''
    selectedCommandIndex.value = 0
    newMessage.value = ''
    showCommandMenu.value = true
    nextTick(() => {
      messageInput.value?.focus()
    })
  }

  const handleEnterKey = () => {
    if (showCommandMenu.value && filteredCommands.value.length > 0) {
      const selectedCmd = filteredCommands.value[selectedCommandIndex.value]
      if (selectedCmd) selectCommand(selectedCmd)
    } else {
      sendMessage()
    }
  }

  const updateStatus = async (newStatus: string) => {
    if (!selectedId.value) return
    try {
      await apiClient.patch(`/conversations/${selectedId.value}`, { status: newStatus })
      await loadConversations()
      await loadStats()
    } catch { /* ignore */ }
  }

  const filterByStatus = (status: string | null) => {
    activeFilter.value = status
    currentPage.value = 1
    loadConversations()
  }

  const filterByChannel = (channel: string | null) => {
    channelFilter.value = channel
    currentPage.value = 1
    loadConversations()
  }

  const goToPage = (page: number) => { currentPage.value = page; loadConversations() }

  const refresh = () => { loadConversations(); loadStats() }

  const scrollToBottom = (smooth = false) => {
    nextTick(() => {
      if (messagesInner.value) {
        const lastChild = messagesInner.value.lastElementChild
        if (lastChild) {
          lastChild.scrollIntoView({ behavior: smooth ? 'smooth' : 'auto', block: 'end' })
          return
        }
      }
      const scrollContainer = messagesContainer.value?.$el?.querySelector(
        '[data-radix-scroll-area-viewport]',
      )
      if (scrollContainer) {
        scrollContainer.scrollTop = scrollContainer.scrollHeight
        setTimeout(() => { scrollContainer.scrollTop = scrollContainer.scrollHeight }, 50)
      }
    })
  }

  onMounted(() => {
    loadConversations()
    loadStats()
    loadCannedResponses()

    addEventListener('ws:new_message', ((event: CustomEvent) => {
      const msg = event.detail as {
        conversation_id?: string
        message_id?: string
        id?: string
      }
      if (msg.conversation_id === selectedId.value && selectedId.value) {
        // Avoid reload if the message was already optimistically pushed by sendMessage
        const incomingId = msg.message_id || msg.id
        const alreadyPresent = incomingId && messages.value.some((m) => m.id === incomingId)
        if (!alreadyPresent) {
          void loadMessages(selectedId.value)
        }
      }
      loadConversations()
    }) as EventListener)

    addEventListener('ws:new_conversation', (() => {
      loadConversations(); loadStats()
    }) as EventListener)

    addEventListener('ws:status_change', (() => {
      loadConversations(); loadStats()
    }) as EventListener)
  })

  watch(
    () => messages.value.length,
    (newLen, oldLen) => { if (newLen > oldLen) scrollToBottom(true) },
  )

  watch(activeFilter, () => { currentPage.value = 1 })
  watch(channelFilter, () => { currentPage.value = 1 })

  watch(
    () => route.query.conversation,
    (q) => {
      const id = normalizeConversationQueryParam(q)
      if (!id) {
        if (selectedId.value) {
          selectedId.value = null
          messages.value = []
        }
        return
      }
      if (id === selectedId.value) return
      selectedId.value = id
      void loadMessages(id)
    },
    { immediate: true },
  )

  return {
    // state
    conversations, selectedId, messages, newMessage, searchQuery,
    loading, loadingMessages, sendingMessage,
    messagesContainer, messagesInner, messageInput, fileInput,
    attachedImages, cannedResponses, showCommandMenu, commandMenuQuery, selectedCommandIndex,
    imageViewerOpen, viewingImage, imageScale, imagePosition, isDragging, imageLoading,
    currentPage, totalPages, stats, activeFilter, channelFilter,
    // computed
    handoffCount, statusStats, selectedConversation, filteredConversations,
    hasRAGSources, filteredCommands, isCannedPickerOpen,
    // methods
    loadConversations, loadStats, loadMessages, selectConversation, clearConversationSelection,
    sendMessage, triggerFileInput, handleFileSelect, removeImage,
    openImageViewer, onImageLoad, closeImageViewer,
    zoomIn, zoomOut, resetZoom, handleWheel, startDrag, onDrag, endDrag,
    autoResizeTextarea, handleTextareaScroll,
    handleMessageInput, navigateCommands, selectCommand, closeCommandMenu, toggleCannedResponseMenu, handleEnterKey,
    updateStatus, filterByStatus, filterByChannel, goToPage, refresh, scrollToBottom,
  }
}
