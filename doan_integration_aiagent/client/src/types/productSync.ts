/**
 * Product Sync Types
 * Centralized TypeScript definitions for product synchronization
 */

// Field type options
export type FieldType =
  | 'TEXT'
  | 'TEXTAREA'
  | 'NUMBER'
  | 'BOOLEAN'
  | 'SELECT'
  | 'MULTISELECT'
  | 'URL'
  | 'DATE'
  | 'JSON';

// Auth type options
export type AuthType = 'none' | 'api_key' | 'bearer';
export type ImageExtractMode = 'auto' | 'array' | 'string';

// Value types from JSON extraction
export type ValueType = 'string' | 'number' | 'boolean' | 'null' | 'array' | 'object';

// Extracted path from JSON structure
export interface ExtractedPath {
  path: string;
  value: unknown;
  value_type: ValueType;
  sample_value: string;
}

// Field definition from database
export interface FieldDefinition {
  id: string;
  field_key: string;
  field_label: string;
  field_type: FieldType;
}

// Field mapping configuration
export interface FieldMapping {
  json_path: string;
  field_definition_id?: string;
  create_new_field?: boolean;
  new_field_label?: string;
  new_field_type?: FieldType;
  sample_value?: string;
  value_type?: string;
}

// Schedule configuration for automatic sync
export type ScheduleType = 'interval' | 'cron';

export interface ScheduleIntervalParams {
  hours?: number;
  minutes?: number;
}

export interface ScheduleCronParams {
  hour?: number;
  minute?: number;
  day_of_week?: string;
}

export interface ScheduleConfig {
  enabled: boolean;
  type: ScheduleType;
  params: ScheduleIntervalParams | ScheduleCronParams;
}

// Last sync metadata (stored inside product_sync_config)
export interface LastSyncResult {
  created: number;
  updated: number;
  errors: number;
  triggered_by: 'manual' | 'scheduled';
}

// Product sync configuration
export interface ProductSyncConfig {
  api_url: string;
  auth?: {
    type: AuthType;
    header?: string;
    value?: string;
  };
  products_path: string;
  product_id_path: string;
  product_name_path: string;
  product_description_path: string;
  product_images_path?: string;
  image_url_extract_mode?: ImageExtractMode;
  image_url_delimiters?: string;
  image_object_url_path?: string;
  image_array_item_url_path?: string;
  field_mappings?: FieldMapping[];
  // 7-group canonical mappings (new)
  mappings?: Record<string, any>;
  schedule?: ScheduleConfig;
  // Inbound webhook security
  webhook_secret?: string;
  use_hmac?: boolean;
  // Resilience / observability
  alert_webhook_url?: string;
  supports_delta?: boolean;
  // Populated after each sync run
  last_sync_at?: string;
  last_sync_status?: 'success' | 'error' | 'warning';
  last_sync_result?: LastSyncResult;
  // Failure tracking
  consecutive_failures?: number;
  sync_failed?: boolean;
  /** Detail-by-id enrichment (optional) */
  detail_api_url?: string;
  detail_path?: string;
  detail_enabled?: boolean;
  detail_id_path?: string;
  detail_timeout_sec?: number;
  detail_rate_limit_rps?: number;
  detail_concurrency?: number;
  detail_retry_max?: number;
  mappings_detail?: Record<string, unknown>;
  mapping_ready?: boolean;
  mapping_validation?: MappingValidationSnapshot;
}

/** Response from POST /product-sync/validate-mapping */
export interface MappingValidationSnapshot {
  mapping_ready: boolean;
  missing_requirements: string[];
  warnings: string[];
  mapping_resolution_preview?: Record<string, unknown>;
}

// API response types
export interface TestConnectionResponse {
  success: boolean;
  error?: string;
  sample_product?: Record<string, unknown>;
  detail_sample?: Record<string, unknown>;
  merged_sample?: Record<string, unknown>;
  extracted_paths?: ExtractedPath[];
  total_products?: number;
}

export interface SaveConfigResponse {
  success: boolean;
  created_fields?: FieldDefinition[];
  error?: string;
  config?: ProductSyncConfig;
}

export interface SyncResponse {
  success: boolean;
  message?: string;
  created?: number;
  updated?: number;
  errors?: number;
  deactivated?: number;
  dry_run?: boolean;
  synced_count?: number;
  error?: string;
  queued?: boolean;
  job_id?: string | null;
}

// One day in the 7-day trend
export interface SyncTrendDay {
  date: string;
  total_syncs: number;
  errors: number;
  created: number;
  updated: number;
  deactivated: number;
}

export interface SyncStats {
  days: number;
  trend: SyncTrendDay[];
  summary: {
    total_syncs: number;
    total_errors: number;
    error_rate_pct: number;
    avg_products_per_run: number;
    consecutive_failures: number;
    sync_failed: boolean;
  };
}

// One row from GET /product-sync/history
export interface SyncHistoryItem {
  id: string;
  level: 'info' | 'success' | 'warning' | 'error';
  message: string;
  created_at: string;
  created: number;
  updated: number;
  deactivated?: number;
  errors: number;
  triggered_by: 'manual' | 'scheduled' | 'webhook';
}

export interface SyncHistoryResponse {
  items: SyncHistoryItem[];
  total: number;
}

// Field type option for UI
export interface FieldTypeOption {
  value: FieldType;
  label: string;
}
