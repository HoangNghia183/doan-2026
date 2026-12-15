/**
 * Knowledge Base Document type definitions
 */

export interface KBDocument {
  id: string
  organization_id: string
  title: string
  content: string
  tags: string[]
  source_url?: string
  file_path?: string
  is_active: boolean
  created_at: string
  updated_at: string
}

export interface DocumentCreate {
  title: string
  content: string
  tags: string[]
  source_url?: string
}

export interface DocumentUpdate {
  title?: string
  content?: string
  tags?: string[]
  is_active?: boolean
}

export interface FAQCreate {
  question: string
  answer: string
  tags: string[]
}

export interface WebCrawlRequest {
  url: string
  tags: string[]
}

export interface TagsResponse {
  tags: string[]
  recent: string[]
}
