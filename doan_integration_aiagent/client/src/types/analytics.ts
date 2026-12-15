/**
 * Analytics-related type definitions
 */

export interface OverviewStats {
  total_conversations: number
  active_conversations: number
  resolved_conversations: number
  chatbot_orders: number
  completed_chatbot_orders: number
  total_messages: number
  ai_messages: number
  staff_messages: number
  customer_messages: number
  system_messages: number
  unattributed_staff_messages: number
  total_customers: number
  new_customers_today: number
  new_customers_in_period: number
  avg_ai_confidence: number | null
  escalation_rate: number | null
  avg_ai_response_ms: number | null
  ai_response_samples: number
  csat_avg: number | null
  csat_submissions: number
}

export interface AIPerformance {
  total_ai_responses: number
  avg_confidence: number | null
  high_confidence_count: number
  medium_confidence_count: number
  low_confidence_count: number
  escalations: number
  auto_resolved: number
}

export interface CostAnalytics {
  total_cost_usd: number
  total_tokens: number
  total_requests: number
  cost_by_model: Record<string, ModelCost>
  avg_cost_per_conversation: number | null
  has_recorded_cost: boolean
}

export interface ModelCost {
  count: number
  cost_usd: number
  tokens: number
}

export interface ConversationTrend {
  date: string
  total: number
  ai_handled: number
  staff_handled: number
  resolved: number
}

export interface ChannelStats {
  channel: string
  conversations: number
  messages: number
  avg_response_time_seconds: number | null
}

export interface StaffPerformance {
  staff_id: string
  staff_name: string
  conversations_handled: number
  messages_sent: number
  avg_response_time_seconds: number | null
  satisfaction_score: number | null
}

export type ConfidenceLevel = 'high' | 'medium' | 'low'

export interface ScopeTiming {
  samples: number
  p50_ms: number | null
  p95_ms: number | null
}

export interface QualityResult {
  metric: string
  source: 'scenario' | 'review' | 'conversation'
  numerator: number
  samples: number
}

export type QualityWindow = 'period' | 'release'

export interface DashboardResponse {
  overview: OverviewStats
  ai_performance: AIPerformance
  scope_timing: ScopeTiming
  previous_scope_timing: ScopeTiming
  quality: QualityResult[]
  previous_quality: QualityResult[]
  quality_reply_count: number
  previous_quality_reply_count: number
  quality_release_at?: string | null
  quality_from?: string | null
  cost_analytics: CostAnalytics
  trends: ConversationTrend[]
  channels: ChannelStats[]
  top_staff: StaffPerformance[]
  timezone: string
}
