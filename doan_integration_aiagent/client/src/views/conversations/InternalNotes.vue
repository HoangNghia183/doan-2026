<script setup lang="ts">
import { ref } from 'vue'
import api from '@/services/api'
import { formatDateTime } from '@/utils/format'
import { AppButton } from '@/components/base'
import { NotebookPen } from 'lucide-vue-next'
import '@/assets/tenant-tasks.css'

const props = defineProps<{ conversationId: string }>()
const dialog = ref<HTMLDialogElement>()
const notes = ref<{ id: string; author: string; content: string; created_at: string }[]>([])
const content = ref('')
const error = ref('')
const busy = ref(false)

async function load(save = false) {
  error.value = ''
  busy.value = true
  const endpoint = `/conversations/${props.conversationId}/notes`
  try {
    if (save) {
      await api.post(endpoint, { content: content.value })
      content.value = ''
    }
    notes.value = (await api.get(endpoint)).data
  } catch {
    error.value = 'Không tải hoặc lưu được ghi chú. Hãy kiểm tra quyền của bạn và thử lại.'
  } finally { busy.value = false }
}
</script>

<template>
  <AppButton variant="secondary" size="sm" class="task-touch" @click="dialog?.showModal(); load()"><NotebookPen class="size-4" />Ghi chú nội bộ</AppButton>
  <dialog ref="dialog" class="task-dialog [--task-width:32rem]" aria-labelledby="internal-notes-title">
    <header class="task-dialog-heading">
      <h2 id="internal-notes-title" class="text-lg font-semibold">Ghi chú bàn giao</h2>
      <p class="mt-1 text-sm text-muted-foreground">Chỉ hiển thị cho người có quyền trong tenant.</p>
    </header>
    <form @submit.prevent="load(true)">
      <div class="task-dialog-body">
        <label class="task-field">Nội dung ghi chú <textarea v-model="content" maxlength="2000" rows="3" required /></label>
        <p v-if="error" class="text-sm text-destructive" role="alert">{{ error }}</p>
        <ul v-if="notes.length" class="divide-y border-t">
          <li v-for="note in notes" :key="note.id" class="min-w-0 py-3 text-sm">
            <p class="flex flex-wrap gap-x-2 font-medium break-words">{{ note.author }} <time :datetime="note.created_at" class="text-xs font-normal leading-5 text-muted-foreground">{{ formatDateTime(note.created_at) }}</time></p>
            <p class="mt-1 whitespace-pre-wrap break-words">{{ note.content }}</p>
          </li>
        </ul>
        <p v-else-if="!busy && !error" class="text-sm text-muted-foreground">Chưa có ghi chú bàn giao.</p>
      </div>
      <div class="task-dialog-actions">
        <AppButton variant="secondary" @click="dialog?.close()">Đóng</AppButton>
        <AppButton type="submit" :loading="busy" :disabled="!content.trim()">Lưu ghi chú</AppButton>
      </div>
    </form>
  </dialog>
</template>
