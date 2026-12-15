/**
 * Conversation-related type definitions
 */

export interface CustomerInfo {
  id: string | null
  email: string | null
  name: string | null
  phone: string | null
  /** Public URL (e.g. Facebook Messenger profile pic) */
  avatar_url?: string | null
}

export interface Conversation {
  id: string
  status: string
  channel: string
  customer: CustomerInfo | null
  guest_id?: string
  assigned_staff_id: string | null
  assigned_staff_name: string | null
  assigned_staff_avatar_url?: string | null
  ai_messages_count: number
  staff_messages_count: number
  ai_confidence_avg: number | null
  last_message_preview: string | null
  created_at: string
  updated_at: string
  resolved_at: string | null
  last_message: string | null
  message_count: number
  // Handoff / CSAT / Language (Epic 10)
  needs_human_review: boolean
  handoff_reason: string | null
  handoff_at: string | null
  csat_score: number | null
  csat_comment: string | null
  csat_submitted_at: string | null
  detected_language: string | null
}

export interface RAGProductSource {
  id: string
  name: string
  similarity: number
}

export interface KBDocSource {
  id: string
  title: string
  similarity: number
  tags?: string[]
  source_url?: string | null
}

export interface Message {
  id: string
  sender: string
  content: string
  confidence: number | null
  model_used: string | null
  created_at: string
  images?: string[]
  extra_data?: {
    type?: string
    images?: string[]
    rag_products?: RAGProductSource[]
    kb_documents?: KBDocSource[]
    rewritten_query?: string | null
    detail?: boolean
    order_contact?: { order_id: string; recipient_name: string; phone: string; address: string }
    intent?: string
  }
}

export interface ConversationStats {
  total: number
  ai_handling: number
  staff_handling: number
  resolved: number
  avg_ai_confidence: number | null
}

export interface AttachedImage {
  file: File
  preview: string
  uploading?: boolean
  uploaded?: boolean
  url?: string // URL từ Cloudinary sau khi upload
  error?: string
}

export interface CannedResponse {
  id: string
  shortcut: string
  title: string
  content: string
  tags: string[]
  is_active?: boolean
  usage_count?: number
}

// Status filter stat item
export interface StatusStat {
  key: string | null
  label: string
  count: number
}

// Badge variant type
export type BadgeVariant = 'default' | 'secondary' | 'destructive' | 'outline'
