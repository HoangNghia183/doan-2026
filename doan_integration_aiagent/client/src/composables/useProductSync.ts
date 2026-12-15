import {
  type Ref,
  shallowRef,
} from 'vue';

import apiClient from '@/services/api';
import type { SyncResponse } from '@/types/productSync';

interface UseProductSyncReturn {
  // State
  isSyncing: Ref<boolean>;
  syncError: Ref<string>;
  syncSuccess: Ref<boolean>;
  syncMessage: Ref<string>;
  // Actions
  triggerSync: () => Promise<boolean>;
  resetSync: () => void;
}

export function useProductSync(): UseProductSyncReturn {
  // ============================================
  // STATE
  // ============================================
  const isSyncing = shallowRef(false);
  const syncError = shallowRef('');
  const syncSuccess = shallowRef(false);
  const syncMessage = shallowRef('');

  // ============================================
  // ACTIONS
  // ============================================

  async function triggerSync(): Promise<boolean> {
    isSyncing.value = true;
    syncError.value = '';
    syncSuccess.value = false;
    syncMessage.value = '';

    try {
      const { data } = await apiClient.post<SyncResponse>('/product-sync/sync');

      if (data.success) {
        syncSuccess.value = true;
        if (data.queued) {
          syncMessage.value =
            data.message ||
            'Đã xếp hàng đồng bộ. Kết quả sẽ hiện khi worker xử lý xong (hoặc qua thông báo realtime).';
        } else {
          syncMessage.value = data.message || 'Đồng bộ thành công';
        }
        return true;
      } else {
        syncError.value = data.message || data.error || 'Lỗi đồng bộ';
        return false;
      }
    } catch (error: unknown) {
      const err = error as {
        response?: { data?: { detail?: unknown } };
        message?: string;
      };
      const d = err.response?.data?.detail;
      if (d && typeof d === 'object' && d !== null && 'missing_requirements' in d) {
        const obj = d as { missing_requirements?: string[]; message?: string };
        const missing = obj.missing_requirements?.filter(Boolean).join(', ');
        syncError.value = obj.message || (missing ? `Thiếu: ${missing}` : 'Mapping chưa đủ điều kiện');
      } else if (typeof d === 'string') {
        syncError.value = d;
      } else {
        syncError.value = err.message || 'Lỗi đồng bộ';
      }
      return false;
    } finally {
      isSyncing.value = false;
    }
  }

  function resetSync(): void {
    syncError.value = '';
    syncSuccess.value = false;
    syncMessage.value = '';
  }

  return {
    // State
    isSyncing,
    syncError,
    syncSuccess,
    syncMessage,
    // Actions
    triggerSync,
    resetSync,
  };
}
