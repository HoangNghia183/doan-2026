/**
 * Conversation utility functions
 */
import type { Component } from 'vue';

import {
  AlertTriangle,
  Bot,
  CheckCircle2,
  Headphones,
  MessageCircle,
  User,
} from 'lucide-vue-next';

import type {
  BadgeVariant,
  Message,
} from '@/types/conversation';

// Avatar background colors - professional palette
export const avatarColors: string[] = [
  'bg-indigo-500',
  'bg-emerald-500',
  'bg-amber-500',
  'bg-rose-500',
  'bg-cyan-500',
  'bg-violet-500',
  'bg-orange-500',
  'bg-teal-500',
]

/**
 * Get consistent avatar background color based on ID hash
 */
export const getAvatarBg = (id: string): string => {
  const defaultColor = 'bg-indigo-500'
  if (!id || avatarColors.length === 0) return defaultColor
  // Generate consistent color based on ID hash
  let hash = 0
  for (let i = 0; i < id.length; i++) {
    hash = id.charCodeAt(i) + ((hash << 5) - hash)
  }
  const index = Math.abs(hash) % avatarColors.length
  return avatarColors[index] || defaultColor
}

/**
 * Format timestamp to relative time in Vietnamese
 */
export const formatTime = (timestamp: string): string => {
  const date = new Date(timestamp)
  const now = new Date()
  const diff = now.getTime() - date.getTime()

  if (diff < 60000) return 'Vừa xong'
  if (diff < 3600000) return `${Math.floor(diff / 60000)} phút`
  if (diff < 86400000) return `${Math.floor(diff / 3600000)} giờ`

  return date.toLocaleDateString('vi-VN', { day: '2-digit', month: '2-digit' })
}

/**
 * Get badge variant based on conversation status
 */
export const getStatusVariant = (status: string): BadgeVariant => {
  switch (status) {
    case 'AI_HANDLING':
      return 'secondary'
    case 'STAFF_HANDLING':
      return 'default'
    case 'RESOLVED':
      return 'outline'
    default:
      return 'secondary'
  }
}

/**
 * Get Vietnamese label for conversation status
 */
export const getStatusLabel = (status: string): string => {
  switch (status) {
    case 'AI_HANDLING':
      return 'AI xử lý'
    case 'STAFF_HANDLING':
      return 'NV xử lý'
    case 'RESOLVED':
      return 'Đã xong'
    case 'CLOSED':
      return 'Đóng'
    default:
      return status
  }
}

/**
 * Get icon component for conversation status
 */
export const getStatusIcon = (status: string): Component => {
  switch (status) {
    case 'AI_HANDLING':
      return Bot
    case 'STAFF_HANDLING':
      return Headphones
    case 'RESOLVED':
    case 'CLOSED':
      return CheckCircle2
    default:
      return MessageCircle
  }
}

/** Icon for list pill when conversation needs handoff (Chưa xử lý). */
export const getStatusIconForPill = (status: string, needsHumanReview: boolean): Component => {
  if (needsHumanReview && status !== 'RESOLVED') return AlertTriangle
  return getStatusIcon(status)
}

export interface ChannelFilterOption {
  key: string | null
  label: string
  badgeLabel: string
}

/** Keys must match `Conversation.channel` values stored by the backend. */
export function getChannelFilterOptions(): ChannelFilterOption[] {
  return [
    { key: null, label: 'Tất cả', badgeLabel: '' },
    { key: 'facebook', label: 'Fanpage', badgeLabel: 'FANPAGE' },
    { key: 'widget', label: 'Widget', badgeLabel: 'WIDGET' },
  ]
}

export function getChannelLabel(channel: string | null | undefined): string {
  if (!channel) return 'Widget'
  const c = channel.toLowerCase()
  const map: Record<string, string> = {
    widget: 'Widget',
    facebook: 'Fanpage',
    zalo_oa: 'Zalo (lưu trữ)',
    api: 'API',
    n8n: 'n8n',
  }
  return map[c] ?? channel.replace(/_/g, ' ').replace(/\b\w/g, (ch) => ch.toUpperCase())
}

/** Short labels for the conversation list. */
export function getChannelBadgeLabel(channel: string | null | undefined): string {
  const raw = (channel || 'widget').toLowerCase()
  if (raw === 'facebook') return 'Fanpage'
  if (raw === 'zalo_oa') return 'Zalo (lưu trữ)'
  return getChannelLabel(channel)
}

export function getChannelPillClass(): string {
  return 'bg-muted text-muted-foreground border border-border'
}

/** Tailwind classes for status pill (mockup: green / amber / red). */
export function getStatusPillClass(status: string, needsHumanReview: boolean): string {
  if (needsHumanReview && status !== 'RESOLVED') {
    return 'bg-red-50 text-red-800 border border-red-200'
  }
  switch (status) {
    case 'AI_HANDLING':
      return 'bg-accent text-accent-foreground border border-border'
    case 'STAFF_HANDLING':
      return 'bg-amber-50 text-amber-950 border border-amber-200'
    case 'RESOLVED':
      return 'bg-muted text-muted-foreground border border-border'
    default:
      return 'bg-muted text-muted-foreground border border-border'
  }
}

export function getStatusPillLabel(status: string, needsHumanReview: boolean): string {
  if (needsHumanReview && status !== 'RESOLVED') return 'Chưa xử lý'
  switch (status) {
    case 'AI_HANDLING':
      return 'AI đang xử lý'
    case 'STAFF_HANDLING':
      return 'Nhân viên đang xử lý'
    case 'RESOLVED':
      return 'Đã xử lý'
    default:
      return getStatusLabel(status)
  }
}

/**
 * Check if message is from customer
 */
export const isCustomerMessage = (sender: string): boolean => {
  return sender.toLowerCase() === 'customer'
}

/**
 * Check if message is from AI
 */
export const isAiMessage = (sender: string): boolean => {
  return sender.toLowerCase() === 'ai'
}

/**
 * Get Vietnamese label for message sender
 */
export const getSenderLabel = (sender: string): string => {
  const s = sender.toLowerCase()
  switch (s) {
    case 'customer':
      return 'Khách hàng'
    case 'ai':
      return 'AI'
    case 'staff':
      return 'Nhân viên'
    case 'system':
      return 'Hệ thống'
    default:
      return sender
  }
}

/**
 * Get icon component for message sender
 */
export const getSenderIcon = (sender: string): Component => {
  const s = sender.toLowerCase()
  switch (s) {
    case 'customer':
      return User
    case 'ai':
      return Bot
    case 'staff':
      return Headphones
    default:
      return MessageCircle
  }
}

/** Trim trailing punctuation accidentally captured from chat lines */
function normalizeChatImageUrl(url: string): string {
  let u = url.trim()
  while (u.length > 8 && /[),.;:!?]$/.test(u)) u = u.slice(0, -1)
  return u
}

/** Facebook CDN / Cloudinary / common image paths (prefix may be [Ảnh] or [Anh] without diacritics) */
function looksLikeChatImageUrl(url: string): boolean {
  const s = url.toLowerCase()
  if (s.includes('fbcdn.net')) return true
  if (s.includes('cloudinary.com')) return true
  return /\.(jpg|jpeg|png|gif|webp|bmp)(\?|#|$)/i.test(url)
}

/**
 * Detect image URLs embedded in plain-text content (Facebook inbound `[Ảnh]` / `[Anh]` + URL, markdown, fbcdn).
 */
export function extractImageUrlsFromTextContent(content: string | null | undefined): string[] {
  if (!content?.trim()) return []
  const seen = new Set<string>()

  for (const line of content.split('\n')) {
    const t = line.trim()
    const labeled = t.match(/^\[[^\]]+\]\s+(https?:\/\/\S+)/i)
    if (labeled) {
      const u = normalizeChatImageUrl(labeled[1]!)
      if (looksLikeChatImageUrl(u)) seen.add(u)
      continue
    }
    if (/^https?:\/\/[^\s]*\.fbcdn\.net[^\s]*$/i.test(t)) {
      seen.add(normalizeChatImageUrl(t))
    }
  }

  const mdImg = /!\[[^\]]*\]\((https?:\/\/[^)]+)\)/g
  let m: RegExpExecArray | null
  while ((m = mdImg.exec(content)) !== null) {
    seen.add(normalizeChatImageUrl(m[1]!.trim()))
  }

  const fbcdn = /https?:\/\/[^\s]+\.fbcdn\.net[^\s]*/gi
  while ((m = fbcdn.exec(content)) !== null) {
    seen.add(normalizeChatImageUrl(m[0]!))
  }

  const cloud = /https?:\/\/res\.cloudinary\.com\/[^\s)]+/gi
  while ((m = cloud.exec(content)) !== null) {
    seen.add(normalizeChatImageUrl(m[0]!))
  }

  return [...seen]
}

/**
 * Remove inline/bare image URLs so we never show long links when images render separately.
 */
function stripEmbeddedImageLikeUrls(s: string): string {
  let out = s
  out = out.replace(/!\[[^\]]*\]\([^)]+\)/g, '')
  out = out.replace(/https?:\/\/[^\s]+\.fbcdn\.net[^\s]*/gi, '')
  out = out.replace(/https?:\/\/res\.cloudinary\.com\/[^\s)]+/gi, '')
  out = out.replace(
    /https?:\/\/[^\s]+\.(jpg|jpeg|png|gif|webp|bmp)(\?[^\s]*)?/gi,
    '',
  )
  return out.replace(/[ \t]{2,}/g, ' ').replace(/\n{3,}/g, '\n\n').trim()
}

/**
 * Text to show under images: remove lines that are only image URLs / `[Ảnh] URL` / markdown images.
 */
export function stripImagePartsFromMessageText(content: string | null | undefined): string {
  if (!content) return ''
  const lines = content.split('\n')
  const kept: string[] = []
  for (const line of lines) {
    const t = line.trim()
    const lab = t.match(/^\[[^\]]+\]\s+(https?:\/\/\S+)/i)
    if (lab && looksLikeChatImageUrl(normalizeChatImageUrl(lab[1]!))) continue
    if (/^https?:\/\/[^\s]*\.fbcdn\.net[^\s]*$/i.test(t)) continue
    kept.push(line)
  }
  let s = kept.join('\n').trim()
  s = s.replace(/!\[[^\]]*\]\([^)]+\)/g, '').trim()
  s = stripEmbeddedImageLikeUrls(s)
  return s
}

/**
 * Customer bubble: caption text only (images rendered separately via getMessageImages).
 */
export function getCustomerMessageDisplayText(msg: Message): string {
  return stripImagePartsFromMessageText(msg.content)
}

/** Sidebar / list: avoid showing raw fbcdn URLs */
export function formatMessagePreviewForSidebar(text: string | null | undefined): string {
  if (!text?.trim()) return 'Chưa có tin nhắn'
  const t = text.trim()
  const lab = t.match(/^\[[^\]]+\]\s+(https?:\/\/\S+)/i)
  if (lab && !t.includes('\n') && looksLikeChatImageUrl(normalizeChatImageUrl(lab[1]!))) return '[Ảnh]'
  if (/^\[Ảnh\]\s+https?:\/\//i.test(t) && !t.includes('\n')) return '[Ảnh]'
  if (/^https?:\/\/[^\s]*\.fbcdn\.net[^\s]*$/i.test(t)) return '[Ảnh]'
  if (t.length > 100 && /https?:\/\/\S{40,}/.test(t)) {
    return t.replace(/https?:\/\/[^\s]+/g, '[liên kết]')
  }
  return t.length > 160 ? `${t.slice(0, 157)}…` : t
}

/**
 * Extract image URLs from message
 */
export const getMessageImages = (msg: Message): string[] => {
  const fromMeta: string[] = []
  if (msg.images?.length) fromMeta.push(...msg.images)
  if (msg.extra_data?.images?.length) fromMeta.push(...msg.extra_data.images)
  // Chỉ parse plain-text ([Ảnh] URL, fbcdn) cho tin khách — tin AI dùng markdown riêng tránh trùng ảnh
  const fromText =
    msg.sender?.toLowerCase() === 'customer'
      ? extractImageUrlsFromTextContent(msg.content)
      : []
  return [...new Set([...fromMeta, ...fromText])]
}
