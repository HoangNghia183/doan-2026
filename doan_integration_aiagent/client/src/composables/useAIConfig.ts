/**
 * Composable for AI Configuration Management
 */
import { ref } from 'vue';
import type {
  AIConfig,
  AIProviderUpdate,
  ProviderTestResult,
  AIProviderName,
} from '@/types/ai-config';
import apiClient from '@/services/api';

export function useAIConfig() {
  const config = ref<AIConfig | null>(null);
  const isLoading = ref(false);
  const isSaving = ref(false);
  const isTesting = ref<string | null>(null); // Provider being tested
  const error = ref<string | null>(null);

  /**
   * Load AI configuration
   */
  async function loadConfig(): Promise<void> {
    isLoading.value = true;
    error.value = null;

    try {
      const response = await apiClient.get<AIConfig>('/ai-config');
      config.value = response.data;
    } catch (e: unknown) {
      error.value = e instanceof Error ? e.message : 'Failed to load AI configuration';
      console.error(e);
      // throw e; // Don't throw to avoid breaking UI, just show error state
    } finally {
      isLoading.value = false;
    }
  }

  /**
   * Update a provider's configuration
   */
  async function updateProvider(data: AIProviderUpdate): Promise<void> {
    isSaving.value = true;
    error.value = null;

    try {
      await apiClient.put('/ai-config/provider', data);
      // Reload config after update
      await loadConfig();
    } catch (e: unknown) {
      error.value = e instanceof Error ? e.message : 'Failed to update provider';
      throw e;
    } finally {
      isSaving.value = false;
    }
  }

  /**
   * Test provider connection
   */
  async function testProvider(
    provider: AIProviderName,
    apiKey?: string,
    baseUrl?: string
  ): Promise<ProviderTestResult> {
    isTesting.value = provider;
    error.value = null;

    try {
      const response = await apiClient.post<ProviderTestResult>('/ai-config/test', {
        provider,
        api_key: apiKey,
        base_url: baseUrl,
      });
      return response.data;
    } catch (e: unknown) {
      // Axios error handling could be better here
      const message =
        (e as any).response?.data?.detail || (e instanceof Error ? e.message : 'Test failed');
      return {
        success: false,
        message,
        provider,
      };
    } finally {
      isTesting.value = null;
    }
  }

  /**
   * Update fallback order
   */
  async function updateFallbackOrder(order: AIProviderName[]): Promise<void> {
    isSaving.value = true;
    error.value = null;

    try {
      await apiClient.put('/ai-config/fallback-order', order);
      await loadConfig();
    } catch (e: unknown) {
      error.value = e instanceof Error ? e.message : 'Failed to update fallback order';
      throw e;
    } finally {
      isSaving.value = false;
    }
  }

  /**
   * Get provider display info
   */
  function getProviderInfo(provider: AIProviderName) {
    const info: Record<AIProviderName, { name: string; icon: string; color: string }> = {
      openai: { name: 'OpenAI', icon: '🤖', color: 'bg-green-100 text-green-800' },
      gemini: { name: 'Google Gemini', icon: '✨', color: 'bg-blue-100 text-blue-800' },
      deepseek: { name: 'DeepSeek', icon: '🔍', color: 'bg-purple-100 text-purple-800' },
    };
    return info[provider] || { name: provider, icon: '🔧', color: 'bg-gray-100 text-gray-800' };
  }

  return {
    config,
    isLoading,
    isSaving,
    isTesting,
    error,
    loadConfig,
    updateProvider,
    testProvider,
    updateFallbackOrder,
    getProviderInfo,
  };
}
