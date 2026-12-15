/**
 * AI Configuration Types
 */

export type AIProviderName = 'openai' | 'gemini' | 'deepseek';

export interface AIProviderConfig {
  provider: AIProviderName;
  base_url: string | null;
  default_url: string | null;
  is_enabled: boolean;
  has_api_key: boolean;
  api_key_masked: string;
  is_primary: boolean; // Primary for chat
  is_primary_embedding: boolean; // Primary for embedding
}

export interface AIConfig {
  providers: AIProviderConfig[];
  primary_chat_provider: AIProviderName | null;
  primary_embedding_provider: AIProviderName | null;
  fallback_order: AIProviderName[];
}

export interface AIProviderUpdate {
  provider: AIProviderName;
  api_key?: string;
  base_url?: string | null;
  is_enabled: boolean;
  is_primary: boolean;
  is_primary_embedding: boolean;
}

export interface ProviderTestResult {
  success: boolean;
  message: string;
  provider: string;
}
