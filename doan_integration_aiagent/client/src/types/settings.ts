/**
 * Settings-related type definitions
 */

export interface BusinessHours {
  id: string
  day_of_week: number
  start_time: string
  end_time: string
  is_active: boolean
}

export interface AutoReply {
  id: string
  type: string
  message: string
  is_active: boolean
}

export interface Staff {
  id: string
  email: string
  username: string | null
  full_name: string | null
  role: string
  is_active: boolean
  phone: string | null
  address: string | null
  facebook_url: string | null
  avatar_url: string | null
}

export interface StaffForm {
  email: string
  username: string
  full_name: string
  password: string
  is_active: boolean
  phone: string
  address: string
  facebook_url: string
  avatar_url: string
}

export interface AIModel {
  name: string
  provider: string
  input_cost_per_1k: number
  output_cost_per_1k: number
  max_tokens: number
  context_window: number
}

export interface ApiKey {
  id: string
  provider: string
  display_name: string
  is_active: boolean
  is_primary: boolean
  created_at: string
}

export interface ApiUsage {
  total_cost_usd: number
  total_tokens: number
  total_requests: number
  by_model: Record<string, ModelUsage>
}

export interface ModelUsage {
  count: number
  cost_usd: number
  tokens: number
}

export interface Webhook {
  id: string
  url: string
  events: string[]
  secret?: string
  active: boolean
}

export interface PromptTemplate {
  id: string
  name: string
  type: string
  template: string
  variables: string[]
  is_default: boolean
  is_active: boolean
  created_at: string
  updated_at: string
}

export interface PromptForm {
  name: string
  type: string
  template: string
  is_default: boolean
}

export interface HoursForm {
  day_of_week: number | null
  start_time: string
  end_time: string
}

export interface CannedResponseForm {
  shortcut: string
  title: string
  content: string
  tagsInput: string
}

export type SettingsTab =
  | 'business-hours'
  | 'auto-replies'
  | 'canned-responses'
  | 'ai-models'
  | 'prompts'
  | 'webhooks'
  | 'staff'
