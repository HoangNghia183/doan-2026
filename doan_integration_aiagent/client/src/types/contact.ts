export interface ContactInfo {
  id: string
  conversation_id: string
  name?: string
  email?: string
  phone?: string
  address?: string
  channel?: string
  is_verified: boolean
  verified_by?: string
  verified_by_name?: string
  source: string
  created_at: string
}
