/**
 * Product-related type definitions
 */

export interface Product {
  id: string;
  external_id: string;
  name: string;
  description: string | null;
  images: string[];
  is_active: boolean;
  synced_at: string | null;
  similarity?: number; // For RAG search results
  field_values?: FieldValue[]; // Dynamic field values
}

// ===== Field Type Enum =====
export type FieldType =
  | 'text'
  | 'textarea'
  | 'number'
  | 'boolean'
  | 'select'
  | 'multiselect'
  | 'url'
  | 'date';

// ===== Field Definition =====
export interface FieldDefinition {
  id: string;
  organization_id: string;
  field_key: string;
  field_label: string;
  field_type: FieldType;
  is_required: boolean;
  include_in_ai: boolean;
  display_order: number;
  validation_rules: ValidationRules;
  default_value: unknown;
  external_mapping_path: string | null;
  created_at: string;
  updated_at: string | null;
}

export interface ValidationRules {
  min?: number;
  max?: number;
  pattern?: string;
  maxLength?: number;
  options?: string[];
}

export interface FieldDefinitionCreate {
  field_key: string;
  field_label: string;
  field_type: FieldType;
  is_required?: boolean;
  include_in_ai?: boolean;
  display_order?: number;
  validation_rules?: ValidationRules;
  default_value?: unknown;
  external_mapping_path?: string;
}

export interface FieldDefinitionUpdate {
  field_label?: string;
  field_type?: FieldType;
  is_required?: boolean;
  include_in_ai?: boolean;
  display_order?: number;
  validation_rules?: ValidationRules;
  default_value?: unknown;
  external_mapping_path?: string;
}

// ===== Field Value =====
export interface FieldValue {
  id: string;
  product_id: string;
  field_definition_id: string;
  value: unknown;
  field_key?: string;
  field_label?: string;
  field_type?: FieldType;
  created_at: string;
  updated_at: string | null;
}

export interface FieldValueCreate {
  field_definition_id: string;
  value: unknown;
}

// ===== Product with Fields =====
export interface ProductWithFields extends Product {
  field_values: FieldValue[];
}

// ===== Seed Defaults =====
export interface SeedDefaultsRequest {
  include_optional: boolean;
}

export interface SeedDefaultsResponse {
  created_count: number;
  skipped_count: number;
  fields: FieldDefinition[];
}

// ===== Reorder =====
export interface FieldReorderItem {
  id: string;
  display_order: number;
}

// ===== AI Context =====
export interface ProductAIContext {
  product_id: string;
  product_name: string;
  ai_context: string;
  embedding_text: string;
}
