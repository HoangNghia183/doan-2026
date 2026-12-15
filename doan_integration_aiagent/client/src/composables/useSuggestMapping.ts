import { ref } from 'vue';

import apiClient from '@/services/api';

interface SuggestMappingResult {
  success: boolean;
  sample?: Record<string, any>;
  default_mappings?: Record<string, any>;
  ai_suggested?: Record<string, any>;
  error?: string;
}

export function useSuggestMapping() {
  const isLoading = ref(false);
  const sample = ref<Record<string, any> | null>(null);
  const defaultMappings = ref<Record<string, any>>({});
  const aiSuggested = ref<Record<string, any> | null>(null);
  const error = ref('');

  async function suggestMapping(params: {
    apiUrl: string;
    authType: string;
    authHeader: string;
    authValue: string;
    productsPath: string;
    detailEnabled?: boolean;
    detailApiUrl?: string;
    detailPath?: string;
    detailIdPath?: string;
  }) {
    isLoading.value = true;
    error.value = '';
    try {
      const body: Record<string, unknown> = {
        api_url: params.apiUrl,
        auth_type: params.authType,
        auth_header: params.authHeader,
        auth_value: params.authValue,
        products_path: params.productsPath,
      };
      if (params.detailEnabled && (params.detailApiUrl || '').trim()) {
        body.detail_enabled = true;
        body.detail_api_url = params.detailApiUrl;
        body.detail_path = params.detailPath || '';
        body.detail_id_path = params.detailIdPath || undefined;
      }
      const { data } = await apiClient.post<SuggestMappingResult>('/product-sync/suggest-mapping', body);
      if (data.success) {
        sample.value = data.sample || null;
        defaultMappings.value = data.default_mappings || {};
        aiSuggested.value = data.ai_suggested || null;
      } else {
        error.value = data.error || 'Không thể gợi ý mapping';
      }
      return data;
    } catch (err: any) {
      error.value = err.response?.data?.detail || err.message || 'Lỗi gợi ý mapping';
      return { success: false, error: error.value };
    } finally {
      isLoading.value = false;
    }
  }

  function applyMapping(suggested: Record<string, any>) {
    const result = { ...suggested };

    // Convert AI's extended_context_fields → custom_fields for the UI
    if (Array.isArray(result.extended_context_fields) && result.extended_context_fields.length > 0) {
      const existing = Array.isArray(result.custom_fields) ? [...result.custom_fields] : [];
      const existingPaths = new Set(existing.map((f: any) => f.field));

      for (const ext of result.extended_context_fields) {
        const field = ext.path || '';
        if (field && !existingPaths.has(field)) {
          existing.push({
            caption: ext.suggested_context_key || ext.path,
            field,
          });
          existingPaths.add(field);
        }
      }
      result.custom_fields = existing;
      delete result.extended_context_fields;
    }

    return result;
  }

  return {
    isLoading,
    sample,
    defaultMappings,
    aiSuggested,
    error,
    suggestMapping,
    applyMapping,
  };
}
