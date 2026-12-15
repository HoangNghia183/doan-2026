import { ref } from 'vue';
import apiClient from '@/services/api';

export function useOrderSync() {
  const isSyncing = ref(false);
  const syncError = ref('');
  const syncMessage = ref('');

  async function triggerSync() {
    if (isSyncing.value) return false;
    isSyncing.value = true;
    syncError.value = '';
    syncMessage.value = '';

    try {
      const { data } = await apiClient.post<{ message: string; success: boolean; errors: number }>('/order-sync/sync');
      if (!data.success || data.errors > 0) {
        syncError.value = data.message || 'Không thể đồng bộ toàn bộ đơn hàng';
        return false;
      }
      syncMessage.value = data.message;
      return true;
    } catch (error: any) {
      syncError.value = error.response?.data?.detail || error.message || 'Lỗi đồng bộ đơn hàng';
      return false;
    } finally {
      isSyncing.value = false;
    }
  }

  return {
    isSyncing,
    syncError,
    syncMessage,
    triggerSync,
  };
}
