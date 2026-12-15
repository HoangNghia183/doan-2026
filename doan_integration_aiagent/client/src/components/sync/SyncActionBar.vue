<script setup lang="ts">
import { Save, RefreshCw, RotateCcw, Check } from 'lucide-vue-next';
import { AppButton } from '@/components/base';
import { computed } from 'vue';

const props = defineProps<{
  isSaving: boolean
  isSyncing: boolean
  apiUrl: string
  hasChanges?: boolean
}>();

const emit = defineEmits<{
  save: []
  sync: []
  discard: []
}>();

const canAct = computed(() => !!props.apiUrl);
</script>

<template>
  <div class="sticky bottom-0 z-40">
    <div class="bg-white/95 backdrop-blur-md border-t border-border px-6 py-3.5 -mx-6 -mb-6 flex items-center justify-between shadow-[0_-4px_24px_rgba(0,0,0,0.06)]">
      <!-- Left side: auto-saved indicator -->
      <div class="flex items-center gap-2 text-xs text-muted-foreground">
        <Check class="w-3.5 h-3.5 text-emerald-500" />
        <span>Đã tự động lưu vài giây trước</span>
      </div>

      <!-- Right side: action buttons -->
      <div class="flex items-center gap-2.5">
        <AppButton
          variant="ghost"
          size="sm"
          @click="emit('discard')"
        >
          <RotateCcw class="w-3.5 h-3.5" />
          Huỷ thay đổi
        </AppButton>

        <AppButton
          variant="secondary"
          size="sm"
          :loading="isSaving"
          :disabled="!canAct"
          @click="emit('save')"
        >
          <Save v-if="!isSaving" class="w-3.5 h-3.5" />
          Lưu cấu hình
        </AppButton>

        <AppButton
          variant="primary"
          size="sm"
          :loading="isSyncing"
          :disabled="!canAct"
          @click="emit('sync')"
        >
          <RefreshCw v-if="!isSyncing" class="w-3.5 h-3.5" />
          Đồng bộ ngay
        </AppButton>
      </div>
    </div>
  </div>
</template>
