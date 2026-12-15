import { shallowRef, type Ref, type ShallowRef } from 'vue';
import apiClient from '@/services/api';
import type { AuthType, ExtractedPath, TestConnectionResponse } from '@/types/productSync';

interface ConnectionTestConfig {
  apiUrl: Ref<string>;
  authType: Ref<AuthType>;
  authHeader: Ref<string>;
  authValue: Ref<string>;
  productsPath: Ref<string>;
  detailEnabled?: Ref<boolean>;
  detailApiUrl?: Ref<string>;
  detailPath?: Ref<string>;
  detailIdPath?: Ref<string>;
}

interface UseConnectionTestReturn {
  // State
  sampleProduct: ShallowRef<Record<string, unknown> | null>;
  detailSample: ShallowRef<Record<string, unknown> | null>;
  mergedSample: ShallowRef<Record<string, unknown> | null>;
  extractedPaths: ShallowRef<ExtractedPath[]>;
  totalProducts: Ref<number>;
  // Status
  isTesting: Ref<boolean>;
  testError: Ref<string>;
  testSuccess: Ref<boolean>;
  // Actions
  testConnection: () => Promise<boolean>;
  resetTest: () => void;
}

export function useConnectionTest(config: ConnectionTestConfig): UseConnectionTestReturn {
  const { apiUrl, authType, authHeader, authValue, productsPath } = config;

  // ============================================
  // STATE
  // ============================================
  const sampleProduct = shallowRef<Record<string, unknown> | null>(null);
  const detailSample = shallowRef<Record<string, unknown> | null>(null);
  const mergedSample = shallowRef<Record<string, unknown> | null>(null);
  const extractedPaths = shallowRef<ExtractedPath[]>([]);
  const totalProducts = shallowRef(0);

  // Status
  const isTesting = shallowRef(false);
  const testError = shallowRef('');
  const testSuccess = shallowRef(false);

  // ============================================
  // ACTIONS
  // ============================================

  async function testConnection(): Promise<boolean> {
    isTesting.value = true;
    testError.value = '';
    testSuccess.value = false;
    sampleProduct.value = null;
    detailSample.value = null;
    mergedSample.value = null;
    extractedPaths.value = [];

    try {
      const payload: Record<string, unknown> = {
        api_url: apiUrl.value,
        auth_type: authType.value,
        auth_header: authHeader.value,
        auth_value: authValue.value,
        products_path: productsPath.value,
      };

      // Include detail params when enabled
      if (config.detailEnabled?.value && config.detailApiUrl?.value) {
        payload.detail_enabled = true;
        payload.detail_api_url = config.detailApiUrl.value;
        payload.detail_path = config.detailPath?.value || '';
        payload.detail_id_path = config.detailIdPath?.value || 'id';
      }

      const { data } = await apiClient.post<TestConnectionResponse>('/product-sync/test', payload);

      if (data.success) {
        testSuccess.value = true;
        sampleProduct.value = data.sample_product || null;
        detailSample.value = data.detail_sample || null;
        mergedSample.value = data.merged_sample || null;
        extractedPaths.value = data.extracted_paths || [];
        totalProducts.value = data.total_products || 0;
        return true;
      } else {
        testError.value = data.error || 'Không thể kết nối đến API';
        return false;
      }
    } catch (error: unknown) {
      const err = error as { response?: { data?: { detail?: string } }; message?: string };
      testError.value = err.response?.data?.detail || err.message || 'Lỗi kết nối';
      return false;
    } finally {
      isTesting.value = false;
    }
  }

  function resetTest(): void {
    sampleProduct.value = null;
    detailSample.value = null;
    mergedSample.value = null;
    extractedPaths.value = [];
    totalProducts.value = 0;
    testError.value = '';
    testSuccess.value = false;
  }

  return {
    // State
    sampleProduct,
    detailSample,
    mergedSample,
    extractedPaths,
    totalProducts,
    // Status
    isTesting,
    testError,
    testSuccess,
    // Actions
    testConnection,
    resetTest,
  };
}
