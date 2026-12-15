<template>
  <Transition name="csat-slide">
    <div
      v-if="visible"
      class="fixed bottom-24 right-6 z-50 w-[320px] bg-card border border-border rounded-2xl shadow-2xl overflow-hidden"
    >
      <!-- Header -->
      <div class="flex items-center justify-between px-4 py-3 border-b border-border bg-muted/40">
        <div class="flex items-center gap-2">
          <Star class="h-4 w-4 text-amber-500" />
          <span class="text-sm font-semibold text-foreground">Đánh giá dịch vụ</span>
        </div>
        <Button variant="ghost" size="icon" class="h-7 w-7" @click="dismiss">
          <X class="h-4 w-4" />
        </Button>
      </div>

      <!-- Body -->
      <div class="p-4 space-y-4">
        <p class="text-sm text-muted-foreground">
          Bạn có hài lòng với cuộc hội thoại này không?
        </p>

        <!-- Star rating -->
        <div class="flex items-center gap-2 justify-center">
          <button
            v-for="star in 5"
            :key="star"
            @click="selectedScore = star"
            @mouseenter="hoveredScore = star"
            @mouseleave="hoveredScore = 0"
            class="transition-transform hover:scale-110"
          >
            <Star
              :class="[
                'h-8 w-8 transition-colors',
                star <= (hoveredScore || selectedScore)
                  ? 'text-amber-400 fill-amber-400'
                  : 'text-muted-foreground',
              ]"
            />
          </button>
        </div>

        <!-- Score label -->
        <p v-if="selectedScore" class="text-center text-xs font-medium text-foreground">
          {{ scoreLabel }}
        </p>

        <!-- Comment (shown after score selected) -->
        <Transition name="fade">
          <div v-if="selectedScore" class="space-y-2">
            <textarea
              v-model="comment"
              placeholder="Nhận xét thêm (tùy chọn)..."
              rows="2"
              class="w-full rounded-lg border border-input bg-background px-3 py-2 text-sm resize-none focus:outline-none focus:ring-2 focus:ring-ring placeholder:text-muted-foreground"
            />
          </div>
        </Transition>

        <!-- Actions -->
        <div class="flex gap-2">
          <Button variant="ghost" size="sm" class="flex-1 h-9 text-xs" @click="dismiss">
            Bỏ qua
          </Button>
          <Button
            size="sm"
            class="flex-1 h-9 text-xs"
            :disabled="!selectedScore || submitting"
            @click="submit"
          >
            <Loader2 v-if="submitting" class="h-3.5 w-3.5 mr-1.5 animate-spin" />
            <Send v-else class="h-3.5 w-3.5 mr-1.5" />
            Gửi đánh giá
          </Button>
        </div>
      </div>
    </div>
  </Transition>
</template>

<script setup lang="ts">
import {
  computed,
  ref,
  watch,
} from 'vue';

import {
  Loader2,
  Send,
  Star,
  X,
} from 'lucide-vue-next';

import { Button } from '@/components/ui/button';
import apiClient from '@/services/api';

const props = defineProps<{
  conversationId: string | null
  modelValue?: boolean
}>()

const emit = defineEmits<{
  (e: 'update:modelValue', value: boolean): void
  (e: 'submitted', score: number): void
}>()

const visible = computed({
  get: () => props.modelValue ?? false,
  set: (v) => emit('update:modelValue', v),
})

const selectedScore = ref(0)
const hoveredScore = ref(0)
const comment = ref('')
const submitting = ref(false)

const SCORE_LABELS: Record<number, string> = {
  1: 'Rất không hài lòng',
  2: 'Không hài lòng',
  3: 'Bình thường',
  4: 'Hài lòng',
  5: 'Rất hài lòng',
}

const scoreLabel = computed(() => SCORE_LABELS[selectedScore.value] || '')

const reset = () => {
  selectedScore.value = 0
  hoveredScore.value = 0
  comment.value = ''
}

const dismiss = () => {
  visible.value = false
  reset()
}

const submit = async () => {
  if (!selectedScore.value || !props.conversationId) return
  submitting.value = true
  try {
    await apiClient.post(`/conversations/${props.conversationId}/csat`, {
      score: selectedScore.value,
      comment: comment.value || null,
    })
    emit('submitted', selectedScore.value)
    visible.value = false
    reset()
  } catch (error) {
    console.error('Failed to submit CSAT:', error)
  } finally {
    submitting.value = false
  }
}

// Auto-reset when conversationId changes
watch(() => props.conversationId, reset)
</script>

<style scoped>
.csat-slide-enter-active,
.csat-slide-leave-active {
  transition: all 0.3s ease;
}
.csat-slide-enter-from,
.csat-slide-leave-to {
  opacity: 0;
  transform: translateY(16px) scale(0.96);
}

.fade-enter-active,
.fade-leave-active {
  transition: opacity 0.2s ease;
}
.fade-enter-from,
.fade-leave-to {
  opacity: 0;
}
</style>
