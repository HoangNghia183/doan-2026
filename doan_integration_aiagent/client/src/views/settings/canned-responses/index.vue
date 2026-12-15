<template>
  <SettingsLayout title="Câu trả lời mẫu" wide>
    <section class="tenant-records-panel overflow-hidden" aria-label="Danh sách câu trả lời mẫu" :aria-busy="loading">
      <div class="tenant-records-tools justify-between">
        <label class="tenant-records-field flex-[1_1_16rem] sm:max-w-md">
          Tìm câu trả lời mẫu
          <span class="relative block">
            <SearchIcon class="pointer-events-none absolute left-3 top-3.5 size-4 text-muted-foreground" aria-hidden="true" />
            <input v-model="searchQuery" type="search" class="tenant-records-control pl-9" placeholder="Mã gõ tắt, tiêu đề hoặc nội dung" @input="onSearchInput" />
          </span>
        </label>
        <AppButton variant="primary" @click="openModal()">
          <PlusIcon class="size-4" aria-hidden="true" /> Thêm mẫu
        </AppButton>
      </div>

      <div v-if="loading" class="px-4 py-10 text-center text-sm text-muted-foreground" role="status">Đang tải câu trả lời mẫu</div>
      <div v-else-if="loadError" class="px-4 py-10 text-center text-sm" role="alert">
        <p class="text-destructive">{{ loadError }}</p>
        <AppButton variant="secondary" class="mt-3" @click="loadResponses">Thử lại</AppButton>
      </div>
      <div v-else-if="responses.length === 0" class="px-4 py-10 text-center">
        <p class="text-sm font-medium">{{ searchQuery.trim() ? 'Không tìm thấy câu trả lời mẫu' : 'Chưa có câu trả lời mẫu' }}</p>
      </div>

      <template v-else>
        <div class="hidden grid-cols-[minmax(0,1fr)_minmax(0,1.6fr)_minmax(7rem,0.65fr)_auto] gap-4 border-b border-border bg-muted px-4 py-2 text-xs font-medium text-muted-foreground xl:grid" aria-hidden="true">
          <span>Mẫu</span><span>Nội dung</span><span>Trạng thái</span><span class="w-20 text-right">Thao tác</span>
        </div>
        <ul class="divide-y divide-border">
          <li v-for="response in responses" :key="response.id"
            class="grid gap-3 px-4 py-4 sm:grid-cols-[minmax(0,1fr)_auto] xl:grid-cols-[minmax(0,1fr)_minmax(0,1.6fr)_minmax(7rem,0.65fr)_auto] xl:gap-4">
            <div class="min-w-0">
              <h2 class="break-words text-sm font-semibold">{{ response.title }}</h2>
              <code class="mt-1 inline-block max-w-full break-all rounded bg-muted px-1.5 py-0.5 text-xs text-muted-foreground">/{{ response.shortcut.replace(/^\/+/, '') }}</code>
            </div>
            <div class="min-w-0 sm:col-span-2 sm:row-start-2 xl:col-span-1 xl:row-start-auto">
              <p class="line-clamp-3 whitespace-pre-line break-words text-sm text-foreground">{{ response.content }}</p>
              <p v-if="response.tags?.length" class="mt-1 break-words text-xs text-muted-foreground">{{ response.tags.join(' · ') }}</p>
            </div>
            <div class="flex flex-wrap items-center gap-x-3 gap-y-1 sm:col-start-2 sm:row-start-1 sm:justify-end xl:col-start-auto xl:row-start-auto xl:items-start xl:justify-start">
              <span class="tenant-records-state" :data-tone="response.is_active ? 'success' : undefined">
                {{ response.is_active ? 'Đang bật' : 'Đang tắt' }}
              </span>
              <span class="text-xs text-muted-foreground tabular-nums">{{ response.usage_count ?? 0 }} lượt dùng</span>
            </div>
            <div class="flex items-start gap-1 sm:col-start-2 sm:row-start-3 sm:justify-end xl:col-start-auto xl:row-start-auto">
              <Button type="button" variant="ghost" size="icon" class="size-10" aria-label="Sửa mẫu" title="Sửa mẫu" @click="editResponse(response)">
                <PencilIcon class="size-4" aria-hidden="true" />
              </Button>
              <Button type="button" variant="ghost" size="icon" class="size-10 text-muted-foreground hover:text-destructive" aria-label="Xóa mẫu" title="Xóa mẫu" @click="deleteResponse(response.id)">
                <TrashIcon class="size-4" aria-hidden="true" />
              </Button>
            </div>
          </li>
        </ul>
        <div class="flex flex-wrap items-center justify-between gap-2 border-t border-border px-4 py-3">
          <p class="text-sm text-muted-foreground tabular-nums">{{ totalResponses }} mẫu</p>
          <nav v-if="totalPages > 1" class="flex items-center gap-2" aria-label="Phân trang câu trả lời mẫu">
            <AppButton variant="secondary" size="sm" :disabled="currentPage <= 1" @click="goToPage(currentPage - 1)">Trước</AppButton>
            <span class="text-xs text-muted-foreground tabular-nums">{{ currentPage }} / {{ totalPages }}</span>
            <AppButton variant="secondary" size="sm" :disabled="currentPage >= totalPages" @click="goToPage(currentPage + 1)">Sau</AppButton>
          </nav>
        </div>
      </template>
    </section>

    <Dialog v-model:open="showModal">
      <DialogContent class="max-h-[calc(100dvh-2rem)] flex flex-col gap-0 overflow-hidden rounded-xl p-0 sm:max-w-xl">
        <DialogHeader class="shrink-0 border-b border-border px-4 py-4 pr-12 sm:px-6 sm:pr-14">
          <DialogTitle>{{ editingId ? 'Sửa câu trả lời mẫu' : 'Thêm câu trả lời mẫu' }}</DialogTitle>
          <DialogDescription class="sr-only">Biểu mẫu câu trả lời dùng trong Hội thoại</DialogDescription>
        </DialogHeader>
        <form class="flex min-h-0 flex-1 flex-col" @submit.prevent="saveResponse">
          <div class="grid min-h-0 gap-4 overflow-y-auto overscroll-contain px-4 py-4 sm:px-6">
            <div class="grid min-w-0 gap-3 sm:grid-cols-[minmax(0,1fr)_minmax(0,2fr)]">
              <label class="tenant-records-field">
                Mã gõ tắt
                <span class="flex min-w-0 items-center">
                  <span class="grid h-11 place-items-center rounded-l-lg border border-r-0 border-border bg-muted px-3 text-muted-foreground" aria-hidden="true">/</span>
                  <input v-model="form.shortcut" required class="tenant-records-control !rounded-l-none" placeholder="xin-chao" />
                </span>
              </label>
              <label class="tenant-records-field">
                Tiêu đề
                <input v-model="form.title" required class="tenant-records-control" placeholder="Lời chào" />
              </label>
            </div>
            <div class="grid gap-1">
              <label for="canned-content" class="text-sm font-medium">Nội dung</label>
              <textarea id="canned-content" v-model="form.content" rows="5" required class="tenant-records-control resize-y" aria-describedby="canned-variable" />
              <p id="canned-variable" class="text-xs text-muted-foreground">Dùng <code>{customer_name}</code> để chèn tên khách</p>
            </div>
            <label class="tenant-records-field">
              Thẻ
              <input v-model="tagsInput" class="tenant-records-control" placeholder="Cách nhau bằng dấu phẩy" />
            </label>
            <label class="flex min-h-10 items-center gap-2 text-sm">
              <input v-model="form.is_active" type="checkbox" class="size-4 accent-primary" />
              Bật câu trả lời mẫu
            </label>
            <p v-if="saveError" role="alert" class="break-words text-sm text-destructive">{{ saveError }}</p>
          </div>
          <DialogFooter class="shrink-0 border-t border-border bg-card px-4 py-3 sm:px-6">
            <AppButton type="button" variant="secondary" :disabled="saving" @click="showModal = false">Hủy</AppButton>
            <AppButton type="submit" variant="primary" :disabled="saving" :loading="saving">{{ editingId ? 'Lưu thay đổi' : 'Thêm mẫu' }}</AppButton>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  </SettingsLayout>
</template>

<script setup lang="ts">
import {
  computed,
  onMounted,
  ref,
} from 'vue';

import {
  PencilIcon,
  PlusIcon,
  SearchIcon,
  TrashIcon,
} from 'lucide-vue-next';
import { toast } from 'vue-sonner';

import { AppButton } from '@/components/base';
import { Button } from '@/components/ui/button';
import '@/assets/tenant-records.css';
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog';
import { useDebounce } from '@/composables/useDebounce';
import { confirmDialog } from '@/lib/confirm-dialog';
import apiClient from '@/services/api';

import SettingsLayout from '../SettingsLayout.vue';

interface CannedResponse {
  id: string;
  shortcut: string;
  title: string;
  content: string;
  tags: string[];
  is_active: boolean;
  usage_count: number;
}

const loading = ref(true);
const loadError = ref('');
const saving = ref(false);
const saveError = ref('');
const responses = ref<CannedResponse[]>([]);
const totalResponses = ref(0);
const currentPage = ref(1);
const pageSize = ref(10);
const showModal = ref(false);
const editingId = ref<string | null>(null);
const searchQuery = ref('');
const tagsInput = ref('');

const totalPages = computed(() => Math.max(1, Math.ceil(totalResponses.value / pageSize.value)));

const debouncedLoadResponses = useDebounce(async () => {
  await loadResponses();
}, 300);

const form = ref({
  shortcut: '',
  title: '',
  content: '',
  is_active: true,
});

function onSearchInput() {
  currentPage.value = 1;
  debouncedLoadResponses();
}

const loadResponses = async () => {
  loading.value = true;
  loadError.value = '';
  try {
    const params: Record<string, string | number> = {};
    if (searchQuery.value) params.search = searchQuery.value;
    params.skip = (currentPage.value - 1) * pageSize.value;
    params.limit = pageSize.value;

    const response = await apiClient.get('/canned-responses', { params });
    responses.value = response.data;
    totalResponses.value = Number(response.headers?.['x-total-count'] || response.data.length || 0);

    if (currentPage.value > totalPages.value) {
      currentPage.value = totalPages.value;
      await loadResponses();
      return;
    }
  } catch (error) {
    loadError.value = 'Không tải được câu trả lời mẫu';
  } finally {
    loading.value = false;
  }
};

async function goToPage(page: number) {
  if (page < 1 || page > totalPages.value || page === currentPage.value) return;
  currentPage.value = page;
  await loadResponses();
}

const openModal = () => {
  saveError.value = '';
  editingId.value = null;
  form.value = { shortcut: '', title: '', content: '', is_active: true };
  tagsInput.value = '';
  showModal.value = true;
};

const editResponse = (response: CannedResponse) => {
  saveError.value = '';
  editingId.value = response.id;
  form.value = {
    shortcut: response.shortcut.replace(/^\/+/, ''),
    title: response.title,
    content: response.content,
    is_active: response.is_active,
  };
  tagsInput.value = response.tags?.join(', ') || '';
  showModal.value = true;
};

const saveResponse = async () => {
  if (saving.value) return;
  saving.value = true;
  saveError.value = '';
  try {
    const data = {
      ...form.value,
      tags: tagsInput.value
        .split(',')
        .map((t) => t.trim())
        .filter(Boolean),
    };

    if (editingId.value) {
      await apiClient.put(`/canned-responses/${editingId.value}`, data);
    } else {
      await apiClient.post('/canned-responses', data);
    }
    showModal.value = false;
    await loadResponses();
    toast.success(editingId.value ? 'Đã lưu thay đổi' : 'Đã thêm câu trả lời mẫu');
  } catch (error: any) {
    const detail = error.response?.data?.detail;
    saveError.value = typeof detail === 'string' ? detail : 'Không lưu được câu trả lời mẫu';
  } finally {
    saving.value = false;
  }
};

const deleteResponse = async (id: string) => {
  const confirmed = await confirmDialog({
    title: 'Xóa câu trả lời mẫu?',
    message: 'Mẫu này sẽ bị gỡ khỏi danh sách trong Hội thoại.',
    confirmText: 'Xóa mẫu',
    destructive: true,
  })
  if (!confirmed) return;
  try {
    await apiClient.delete(`/canned-responses/${id}`);
    await loadResponses();
    toast.success('Đã xóa câu trả lời mẫu');
  } catch {
    toast.error('Không xóa được câu trả lời mẫu');
  }
};

onMounted(() => {
  loadResponses();
});
</script>
