<script setup lang="ts">
import {
  AppButton,
  AppInput,
} from '@/components/base';
import RichTextEditor from '@/components/RichTextEditor.vue';
import TagInput from '@/components/TagInput.vue';
import {
  Dialog,
  DialogContent,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog';
import { Label } from '@/components/ui/label';
import { formatTagLabel } from './tag-labels';

const props = defineProps<{
  open: boolean
  editing: boolean
  form: { title: string; content: string; tags: string[] }
  saving: boolean
}>()

const emit = defineEmits<{
  'update:open': [value: boolean]
  'update:form': [value: { title: string; content: string; tags: string[] }]
  'save': []
}>()

const PRESET_TAGS = ['customer', 'faq', 'shipping', 'policy', 'staff'] as const

const updateField = (field: keyof typeof props.form, value: any) => {
  emit('update:form', { ...props.form, [field]: value })
}

function togglePresetTag(tag: string) {
  const set = new Set(props.form.tags)
  if (set.has(tag)) {
    set.delete(tag)
  } else {
    set.add(tag)
  }
  emit('update:form', { ...props.form, tags: Array.from(set) })
}
</script>

<template>
  <Dialog :open="open" @update:open="emit('update:open', $event)">
    <DialogContent class="max-w-2xl font-manrope">
      <DialogHeader>
        <DialogTitle class="text-foreground">{{ editing ? 'Chỉnh sửa tài liệu' : 'Thêm tài liệu mới' }}</DialogTitle>
        <p class="text-sm text-muted-foreground">
          Nội dung sẽ được dùng để AI tra cứu và trả lời. Hãy đặt tiêu đề rõ nghĩa, gắn tag đúng ngữ cảnh.
        </p>
      </DialogHeader>

      <form class="space-y-4 py-2" @submit.prevent="emit('save')">
        <div class="space-y-1.5">
          <label class="text-sm font-medium text-secondary-foreground">Tiêu đề <span class="text-red-500">*</span></label>
          <AppInput
            :model-value="form.title"
            placeholder="VD: Chính sách đổi trả"
            @update:model-value="updateField('title', $event)"
          />
        </div>
        <div class="space-y-1.5">
          <label class="text-sm font-medium text-secondary-foreground">Tags</label>
          <p class="text-xs text-muted-foreground">
            Gợi ý: <code class="rounded bg-muted px-1">customer</code> cho nội dung khách;
            <code class="rounded bg-muted px-1">staff</code> / <code class="rounded bg-muted px-1">policy</code> cho nội bộ.
          </p>
          <div class="flex flex-wrap gap-2">
            <button
              v-for="t in PRESET_TAGS"
              :key="t"
              type="button"
              class="rounded-full border px-2.5 py-1 text-xs font-medium transition-colors"
              :class="
                form.tags.includes(t)
                  ? 'border-primary bg-[#0D47A1]/10 text-primary'
                  : 'border-border bg-card text-muted-foreground hover:border-slate-300'
              "
              @click="togglePresetTag(t)"
            >
              {{ formatTagLabel(t) }}
            </button>
          </div>
          <TagInput
            :model-value="form.tags"
            placeholder="Nhập tags (Enter hoặc dấu phẩy để thêm)"
            @update:model-value="updateField('tags', $event)"
          />
        </div>
        <div class="space-y-1.5">
          <label class="text-sm font-medium text-secondary-foreground">Nội dung <span class="text-red-500">*</span></label>
          <RichTextEditor
            :model-value="form.content"
            placeholder="Nhập nội dung tài liệu..."
            @update:model-value="updateField('content', $event)"
          />
        </div>

        <DialogFooter class="gap-2 pt-2">
          <AppButton variant="secondary" type="button" @click="emit('update:open', false)">Hủy bỏ</AppButton>
          <AppButton variant="primary" type="submit" :disabled="!form.title || !form.content || saving" :loading="saving">
            {{ editing ? 'Cập nhật' : 'Tạo mới' }}
          </AppButton>
        </DialogFooter>
      </form>
    </DialogContent>
  </Dialog>
</template>
