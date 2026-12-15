/**
 * Customer-related type definitions
 */

export interface Customer {
  id: string
  email: string | null
  name: string | null
  phone: string | null
  external_id: string | null
  metadata?: { customer_sync?: { updated_at?: string; addresses?: CustomerAddress[] }; storefront_account?: boolean }
  created_at: string
  order_count?: number | null
  orders?: CustomerOrder[]
  conversations?: CustomerConversation[]
  context?: string
}

export interface CustomerAddress {
  id: number
  name: string
  phone: string
  address: string
  is_default: boolean
}

export interface CustomerConversation {
  id: string
  status: string
  channel: string
  updated_at: string
}

export interface CustomerOrder {
  id: string
  external_order_id: string | null
  status: string | null
  total_amount?: number | null
  subtotal?: number | null
  discount_amount?: number | null
  shipping_fee?: number | null
  currency?: string | null
  metadata?: { coupon_code?: string | null }
  created_at: string
}

export interface CustomerForm {
  email: string
  name: string
  phone: string
  external_id: string
}
