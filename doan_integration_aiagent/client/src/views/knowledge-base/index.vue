<script setup lang="ts">
import {
  type Component,
  onMounted,
  ref,
  watch,
} from 'vue';

import {
  BadgeInfo,
  Ban,
  BookOpenText,
  Check,
  File,
  FileText,
  Globe,
  HelpCircle,
  Loader2,
  MessageCircle,
  Plus,
  RefreshCw,
  Scale,
  Search,
  ShieldCheck,
  Sparkles,
  Upload,
  X,
} from 'lucide-vue-next';
import { toast } from 'vue-sonner';

import {
  AppButton,
  AppCard,
  AppInput,
  AppSectionHeader,
  AppTable,
  AppTableBody,
  AppTableCell,
  AppTableHeadCell,
  AppTableHeader,
  AppTableRow,
} from '@/components/base';
import RichTextEditor from '@/components/RichTextEditor.vue';
import TagInput from '@/components/TagInput.vue';
import { Badge } from '@/components/ui/badge';
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from '@/components/ui/table';
import { useDebounce } from '@/composables/useDebounce';
import { confirmDialog } from '@/lib/confirm-dialog';
import apiClient from '@/services/api';
import type { KBDocument } from '@/types/knowledge-base';
import { formatDate } from '@/utils/format';

import DocumentCard from './DocumentCard.vue';
import DocumentEditDialog from './DocumentEditDialog.vue';
import KBTabBar from './KBTabBar.vue';
import { formatTagLabel } from './tag-labels';

const activeTab = ref<'documents' | 'legal' | 'staff'>('documents')

// Documents tab
const documents = ref<KBDocument[]>([])
const availableTags = ref<string[]>([])
const selectedTags = ref<string[]>([])
const searchQuery = ref('')
const loading = ref(false)
const embeddingMissing = ref(false)
const saving = ref(false)
const uploading = ref(false)
const isDragging = ref(false)

// Legal tab
const legalLoading = ref(false)
const legalRunning = ref(false)
const legalDocuments = ref<any[]>([])
const pendingLegalDocuments = ref<any[]>([])
const legalReviewLoadingId = ref<string | null>(null)
const legalStatus = ref<{ status?: string; last_run?: string; total_documents: number; data?: any }>({
  total_documents: 0,
})

// Staff Documents tab
const staffDocuments = ref<KBDocument[]>([])
const staffDocsLoading = ref(false)
const showStaffDocDialog = ref(false)
const staffDocSaving = ref(false)
const staffDocPresetSelected = ref<{ label: string; tag: string; icon: Component; description: string } | null>(null)

const STAFF_TAGS = ['staff', 'onboarding', 'policy', 'operations']
const staffDocPresets = [
  { icon: BookOpenText, label: 'SOP', tag: 'operations', description: 'Quy trình vận hành chuẩn' },
  { icon: ShieldCheck, label: 'Policy', tag: 'policy', description: 'Chính sách nội bộ công ty' },
  { icon: Sparkles, label: 'Onboarding', tag: 'onboarding', description: 'Tài liệu nhân viên mới' },
  { icon: HelpCircle, label: 'FAQ nội bộ', tag: 'staff', description: 'Câu hỏi thường gặp' },
]
const staffDocForm = ref({ title: '', content: '', tags: [] as string[] })

const showDocumentDialog = ref(false)
const showFAQDialog = ref(false)
const showUploadDialog = ref(false)
const editingDoc = ref<KBDocument | null>(null)
const fileInput = ref<HTMLInputElement | null>(null)
const docForm = ref({ title: '', content: '', tags: [] as string[] })
const faqForm = ref({ question: '', answer: '', tags: ['faq'] as string[] })
const uploadForm = ref({ file: null as File | null, tags: ['document'] as string[] })

// API methods
const loadDocuments = async () => {
  loading.value = true
  try {
    const params = new URLSearchParams()
    selectedTags.value.forEach((tag) => params.append('tags', tag))
    if (searchQuery.value) params.append('search', searchQuery.value)
    const response = await apiClient.get(`/documents?${params.toString()}`)
    documents.value = response.data.items || []
    availableTags.value = response.data.tags || []
  } catch {
    toast.error('Không thể tải danh sách tài liệu')
  } finally {
    loading.value = false
  }
}

const embedMissingDocuments = async () => {
  embeddingMissing.value = true
  try {
    const response = await apiClient.post('/documents/embed-missing')
    const updated = response.data.documents_updated ?? 0
    const missingBefore = response.data.documents_missing_before ?? 0
    toast.success(
      updated > 0
        ? `Đã nhúng ${updated}/${missingBefore} tài liệu chưa có embedding`
        : 'Không có tài liệu nào cần nhúng thêm',
    )
    await loadDocuments()
  } catch {
    toast.error('Không thể nhúng embedding cho tài liệu thiếu')
  } finally {
    embeddingMissing.value = false
  }
}

const loadStaffDocuments = async () => {
  staffDocsLoading.value = true
  try {
    const params = new URLSearchParams()
    STAFF_TAGS.forEach((tag) => params.append('tags', tag))
    const { data } = await apiClient.get('/documents', { params })
    staffDocuments.value = data.items
  } catch {
    toast.error('Không thể tải tài liệu nội bộ')
  } finally {
    staffDocsLoading.value = false
  }
}

const loadLegalDocuments = async () => {
  legalLoading.value = true
  try {
    const res = await apiClient.get('/admin-chat/legal-ingestion/status')
    legalStatus.value = res.data
    legalDocuments.value = res.data.documents || []
    pendingLegalDocuments.value = res.data.pending_documents || []
  } catch {
    toast.error('Không thể tải danh sách văn bản pháp luật')
  } finally {
    legalLoading.value = false
  }
}

const approveLegalDocument = async (docId: string) => {
  legalReviewLoadingId.value = docId
  try {
    await apiClient.post(`/admin-chat/legal-ingestion/review/${docId}/approve`)
    toast.success('Đã duyệt tài liệu pháp lý')
    await loadLegalDocuments()
  } catch {
    toast.error('Không thể duyệt tài liệu')
  } finally {
    legalReviewLoadingId.value = null
  }
}

const rejectLegalDocument = async (docId: string) => {
  legalReviewLoadingId.value = docId
  try {
    await apiClient.post(`/admin-chat/legal-ingestion/review/${docId}/reject`)
    toast.success('Đã từ chối tài liệu pháp lý')
    await loadLegalDocuments()
  } catch {
    toast.error('Không thể từ chối tài liệu')
  } finally {
    legalReviewLoadingId.value = null
  }
}

const runLegalIngestion = async () => {
  legalRunning.value = true
  try {
    const res = await apiClient.post('/admin-chat/legal-ingestion/run')
    toast.success(`Thu thập hoàn thành: +${res.data.result?.total_ingested ?? 0} văn bản mới`)
    await loadLegalDocuments()
  } catch {
    toast.error('Thu thập văn bản pháp luật thất bại')
  } finally {
    legalRunning.value = false
  }
}

const shortenSource = (url?: string): string => {
  if (!url) return '—'
  try { return new URL(url).hostname.replace('www.', '') } catch { return url.slice(0, 20) }
}

const legalSourceLink = (source?: string): string | undefined => {
  if (!source) return undefined
  try {
    const url = new URL(source)
    if (url.protocol === 'https:' || url.protocol === 'http:') return url.href
  } catch { /* Keep the title visible when there is no valid source link. */ }
  return undefined
}

const toggleTag = (tag: string) => {
  const index = selectedTags.value.indexOf(tag)
  if (index > -1) selectedTags.value.splice(index, 1)
  else selectedTags.value.push(tag)
}

const openAddDialog = (type: 'document' | 'faq' | 'upload') => {
  if (type === 'document') {
    editingDoc.value = null; docForm.value = { title: '', content: '', tags: [] }; showDocumentDialog.value = true
  } else if (type === 'faq') {
    faqForm.value = { question: '', answer: '', tags: ['faq'] }; showFAQDialog.value = true
  } else if (type === 'upload') {
    uploadForm.value = { file: null, tags: ['document'] }; showUploadDialog.value = true
  }
}

const editDocument = (doc: KBDocument) => {
  editingDoc.value = doc
  docForm.value = { title: doc.title, content: doc.content, tags: [...doc.tags] }
  showDocumentDialog.value = true
}

const saveDocument = async () => {
  saving.value = true
  try {
    if (editingDoc.value) {
      await apiClient.put(`/documents/${editingDoc.value.id}`, docForm.value)
      toast.success('Đã cập nhật tài liệu')
    } else {
      await apiClient.post('/documents', docForm.value)
      toast.success('Đã tạo tài liệu mới')
    }
    showDocumentDialog.value = false; await loadDocuments()
  } catch { toast.error('Không thể lưu tài liệu') } finally { saving.value = false }
}

const saveFAQ = async () => {
  saving.value = true
  try {
    await apiClient.post('/documents/faq', faqForm.value)
    toast.success('Đã thêm FAQ'); showFAQDialog.value = false; await loadDocuments()
  } catch { toast.error('Không thể thêm FAQ') } finally { saving.value = false }
}

const deleteDocument = async (id: string) => {
  const confirmed = await confirmDialog({
    title: 'Xóa tài liệu',
    message: 'Bạn có chắc muốn xóa tài liệu này?',
    confirmText: 'Xóa',
    destructive: true,
  })
  if (!confirmed) return
  try {
    await apiClient.delete(`/documents/${id}`); toast.success('Đã xóa tài liệu'); await loadDocuments()
  } catch { toast.error('Không thể xóa tài liệu') }
}

const handleFileSelect = (event: Event) => {
  const target = event.target as HTMLInputElement
  if (target.files?.[0]) uploadForm.value.file = target.files[0]
}

const handleDrop = (event: DragEvent) => {
  isDragging.value = false
  if (event.dataTransfer?.files?.[0]) uploadForm.value.file = event.dataTransfer.files[0]
}

const uploadFile = async () => {
  if (!uploadForm.value.file) return
  uploading.value = true
  try {
    const formData = new FormData()
    formData.append('file', uploadForm.value.file)
    formData.append('tags', uploadForm.value.tags.join(','))
    await apiClient.post('/documents/upload', formData, { headers: { 'Content-Type': 'multipart/form-data' } })
    toast.success('Đã tải lên tài liệu thành công'); showUploadDialog.value = false; await loadDocuments()
  } catch { toast.error('Không thể tải lên file') } finally { uploading.value = false }
}

const openStaffDocDialog = (preset: typeof staffDocPresets[0]) => {
  staffDocPresetSelected.value = preset
  staffDocForm.value = { title: '', content: '', tags: ['staff', preset.tag].filter((v, i, a) => a.indexOf(v) === i) }
  showStaffDocDialog.value = true
}

const saveStaffDoc = async () => {
  staffDocSaving.value = true
  try {
    await apiClient.post('/documents', staffDocForm.value)
    showStaffDocDialog.value = false
    await loadStaffDocuments()
  } catch {
    toast.error('Không thể lưu tài liệu nội bộ')
  } finally {
    staffDocSaving.value = false
  }
}

const switchToLegal = async (tab: 'documents' | 'legal' | 'staff') => {
  activeTab.value = tab
  if (tab === 'legal' && legalDocuments.value.length === 0) await loadLegalDocuments()
}

const debouncedLoadDocuments = useDebounce(() => loadDocuments(), 300)
watch(searchQuery, debouncedLoadDocuments)
watch(selectedTags, () => loadDocuments())
watch(activeTab, (tab) => {
  if (tab === 'staff' && staffDocuments.value.length === 0) loadStaffDocuments()
})

onMounted(() => loadDocuments())
</script>

<template>
  <div class="h-full flex flex-col overflow-hidden bg-background font-manrope">
    <!-- Page header -->
    <div class="shrink-0 border-b border-border bg-card px-4 py-4 sm:px-6">
      <div class="flex flex-wrap items-start justify-between gap-3">
        <div>
          <h1 class="text-2xl font-bold text-foreground">Cơ sở tri thức</h1>
        </div>
        <div class="flex flex-wrap items-center gap-2">
          <template v-if="activeTab === 'documents'">
            <AppButton variant="secondary" aria-label="Nhúng tài liệu thiếu" :disabled="embeddingMissing" :loading="embeddingMissing" @click="embedMissingDocuments">
              <RefreshCw class="h-4 w-4 shrink-0" :class="{ 'animate-spin': embeddingMissing }" />
              <span class="hidden sm:inline">Nhúng tài liệu thiếu</span>
            </AppButton>
            <AppButton variant="secondary" aria-label="Thêm FAQ" @click="openAddDialog('faq')">
              <HelpCircle class="h-4 w-4 shrink-0" />
              <span class="hidden sm:inline">Thêm FAQ</span>
            </AppButton>
            <AppButton variant="secondary" aria-label="Tải lên tài liệu" @click="openAddDialog('upload')">
              <Upload class="h-4 w-4 shrink-0" />
              <span class="hidden sm:inline">Tải lên</span>
            </AppButton>
            <AppButton variant="primary" @click="openAddDialog('document')">
              <Plus class="h-4 w-4 shrink-0" />
              <span>Thêm tài liệu</span>
            </AppButton>
          </template>
          <template v-if="activeTab === 'legal'">
            <AppButton variant="primary" :disabled="legalRunning" :loading="legalRunning" @click="runLegalIngestion">
              <RefreshCw class="h-4 w-4 shrink-0" :class="{ 'animate-spin': legalRunning }" />
              {{ legalRunning ? 'Đang chạy...' : 'Chạy thu thập' }}
            </AppButton>
          </template>
        </div>
      </div>
    </div>

    <!-- Tabs -->
    <KBTabBar :active-tab="activeTab" :legal-count="legalStatus.total_documents" @update:active-tab="switchToLegal" />

    <!-- Tab content -->
    <div class="flex-1 overflow-auto">
      <!-- Documents tab -->
      <div v-if="activeTab === 'documents'" class="p-6 space-y-5">
        <!-- Search + filters -->
        <AppCard>
          <div class="relative">
            <Search class="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-muted-foreground shrink-0" />
            <Input
              v-model="searchQuery"
              type="text"
              placeholder="Tìm kiếm tài liệu..."
              class="w-full pl-9 pr-10"
              @keydown.enter="loadDocuments"
            />
            <button
              v-if="searchQuery"
              class="absolute right-3 top-1/2 -translate-y-1/2 text-muted-foreground hover:text-muted-foreground transition-colors"
              @click="searchQuery = ''; loadDocuments()"
            >
              <X class="h-4 w-4 shrink-0" />
            </button>
          </div>

          <div v-if="availableTags.length > 0" class="flex flex-wrap gap-2 mt-4 pt-4 border-t border-border">
            <button
              v-for="tag in availableTags"
              :key="tag"
              :class="[
                'text-xs px-3 py-1 rounded-full border transition-colors duration-150 font-medium',
                selectedTags.includes(tag)
                  ? 'bg-primary text-primary-foreground border-primary'
                  : 'bg-card border-border text-muted-foreground hover:border-[#0D47A1]/40',
              ]"
              @click="toggleTag(tag)"
            >
              {{ formatTagLabel(tag) }}
            </button>
          </div>
        </AppCard>

        <!-- Loading -->
        <div v-if="loading" class="flex flex-col items-center justify-center py-16 text-muted-foreground">
          <div class="h-8 w-8 rounded-full border-2 border-border border-t-[#0D47A1] animate-spin mb-3" />
          <p class="text-sm">Đang tải tài liệu...</p>
        </div>

        <!-- Empty -->
        <div v-else-if="documents.length === 0" class="flex flex-col items-center justify-center py-16 text-muted-foreground">
          <div class="w-16 h-16 bg-muted rounded-full flex items-center justify-center mb-4">
            <FileText class="h-8 w-8 opacity-50 shrink-0" />
          </div>
          <h3 class="text-base font-medium text-muted-foreground mb-1">Chưa có tài liệu nào</h3>
          <p class="text-sm text-muted-foreground mb-4">Bắt đầu thêm tài liệu để AI có thể học và trả lời câu hỏi</p>
          <div class="flex gap-2">
            <AppButton variant="primary" @click="openAddDialog('document')">
              <Plus class="h-4 w-4 shrink-0" /> Thêm tài liệu đầu tiên
            </AppButton>
            <AppButton variant="secondary" @click="openAddDialog('upload')">
              <Upload class="h-4 w-4 shrink-0" /> Tải lên file
            </AppButton>
          </div>
        </div>

        <!-- Grid -->
        <div v-else class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-4">
          <DocumentCard
            v-for="doc in documents"
            :key="doc.id"
            :doc="doc"
            @edit="editDocument"
            @delete="deleteDocument"
          />
        </div>
      </div>

      <!-- Legal tab -->
      <div v-if="activeTab === 'legal'" class="p-6">
        <AppCard class="mb-5">
          <div class="flex flex-wrap items-center gap-3 text-sm">
            <span class="text-muted-foreground">Chờ duyệt:</span>
            <span class="font-semibold text-amber-700">{{ pendingLegalDocuments.length }} tài liệu</span>
            <span class="text-muted-foreground">|</span>
            <span class="text-muted-foreground">Đã duyệt:</span>
            <span class="font-semibold text-emerald-700">{{ legalDocuments.length }} tài liệu</span>
          </div>
        </AppCard>

        <AppCard v-if="pendingLegalDocuments.length > 0" class="mb-5" :padding="false">
          <div class="px-4 py-3 border-b border-border bg-amber-50/70">
            <p class="text-sm font-semibold text-amber-800">Tài liệu chờ review trước khi thêm vào KB</p>
          </div>
          <AppTable>
            <AppTableHeader>
              <tr>
                <AppTableHeadCell>Tiêu đề</AppTableHeadCell>
                <AppTableHeadCell>Nguồn</AppTableHeadCell>
                <AppTableHeadCell>Tags</AppTableHeadCell>
                <AppTableHeadCell>Hành động</AppTableHeadCell>
              </tr>
            </AppTableHeader>
            <AppTableBody>
              <AppTableRow v-for="doc in pendingLegalDocuments" :key="doc.id">
                <AppTableCell>
                  <a v-if="legalSourceLink(doc.source_url)" :href="legalSourceLink(doc.source_url)" target="_blank" rel="noopener" class="text-primary hover:underline text-sm font-medium">
                    {{ doc.title }}
                  </a>
                  <span v-else class="text-sm font-medium text-secondary-foreground">{{ doc.title }}</span>
                </AppTableCell>
                <AppTableCell>
                  <span class="text-xs font-mono px-2 py-0.5 rounded border border-border text-muted-foreground bg-background">{{ shortenSource(doc.rss_source) }}</span>
                </AppTableCell>
                <AppTableCell>
                  <div class="flex flex-wrap gap-1">
                    <span v-for="tag in doc.tags.slice(0, 3)" :key="tag" class="text-[10px] px-2 py-0.5 rounded-full bg-muted text-muted-foreground">
                      {{ formatTagLabel(tag) }}
                    </span>
                  </div>
                </AppTableCell>
                <AppTableCell>
                  <div class="flex items-center gap-2">
                    <AppButton
                      size="sm"
                      variant="primary"
                      :disabled="legalReviewLoadingId === doc.id"
                      @click="approveLegalDocument(doc.id)"
                    >
                      <Check class="h-3.5 w-3.5" />
                      Duyệt
                    </AppButton>
                    <AppButton
                      size="sm"
                      variant="secondary"
                      :disabled="legalReviewLoadingId === doc.id"
                      @click="rejectLegalDocument(doc.id)"
                    >
                      <Ban class="h-3.5 w-3.5" />
                      Từ chối
                    </AppButton>
                  </div>
                </AppTableCell>
              </AppTableRow>
            </AppTableBody>
          </AppTable>
        </AppCard>

        <!-- Status bar -->
        <AppCard class="mb-5">
          <div class="flex flex-wrap items-center gap-4 text-sm">
            <div class="flex items-center gap-2">
              <span class="text-muted-foreground">Lần chạy cuối:</span>
              <span class="text-secondary-foreground font-medium">{{ legalStatus.last_run ? formatDate(legalStatus.last_run) : 'Chưa chạy' }}</span>
              <span v-if="legalStatus.status" :class="['px-2 py-0.5 text-xs rounded-full font-medium', legalStatus.status === 'success' ? 'bg-emerald-100 text-emerald-700' : 'bg-muted text-muted-foreground']">
                {{ legalStatus.status === 'success' ? 'Thành công' : legalStatus.status }}
              </span>
            </div>
            <div v-if="legalStatus.data?.total_ingested !== undefined" class="flex items-center gap-2 text-muted-foreground">
              <span>Lần chạy gần nhất:</span>
              <span class="font-medium text-secondary-foreground">+{{ legalStatus.data.total_ingested }} văn bản mới (chờ duyệt)</span>
            </div>
          </div>
        </AppCard>

        <div v-if="legalLoading" class="flex flex-col items-center justify-center py-16 text-muted-foreground">
          <Loader2 class="h-8 w-8 animate-spin mb-3 shrink-0" />
          <p class="text-sm">Đang tải danh sách văn bản pháp luật...</p>
        </div>

        <div v-else-if="legalDocuments.length === 0" class="flex flex-col items-center justify-center py-16 text-muted-foreground">
          <div class="w-16 h-16 bg-muted rounded-full flex items-center justify-center mb-4">
            <Scale class="h-8 w-8 opacity-50 shrink-0" />
          </div>
          <h3 class="text-base font-medium text-muted-foreground mb-1">Chưa có văn bản pháp luật nào</h3>
          <p class="text-sm text-muted-foreground mb-4">Nhấn "Chạy thu thập" để tải văn bản từ các nguồn RSS pháp luật Việt Nam</p>
          <AppButton variant="primary" :disabled="legalRunning" :loading="legalRunning" @click="runLegalIngestion">
            <RefreshCw class="h-4 w-4 shrink-0" :class="{ 'animate-spin': legalRunning }" />
            {{ legalRunning ? 'Đang chạy...' : 'Chạy thu thập ngay' }}
          </AppButton>
        </div>

        <AppCard v-else :padding="false">
          <AppTable>
            <AppTableHeader>
              <tr>
                <AppTableHeadCell>Tiêu đề văn bản</AppTableHeadCell>
                <AppTableHeadCell>Nguồn</AppTableHeadCell>
                <AppTableHeadCell>Tags</AppTableHeadCell>
                <AppTableHeadCell>Ngày ban hành</AppTableHeadCell>
                <AppTableHeadCell>Ngày nhập</AppTableHeadCell>
              </tr>
            </AppTableHeader>
            <AppTableBody>
              <AppTableRow v-for="doc in legalDocuments" :key="doc.id">
                <AppTableCell>
                  <a v-if="legalSourceLink(doc.source_url)" :href="legalSourceLink(doc.source_url)" target="_blank" rel="noopener" class="text-primary hover:underline text-sm font-medium">
                    {{ doc.title }}
                  </a>
                  <span v-else class="text-sm font-medium text-secondary-foreground">{{ doc.title }}</span>
                </AppTableCell>
                <AppTableCell>
                  <span class="text-xs font-mono px-2 py-0.5 rounded border border-border text-muted-foreground bg-background">{{ shortenSource(doc.rss_source) }}</span>
                </AppTableCell>
                <AppTableCell>
                  <div class="flex flex-wrap gap-1">
                    <span v-for="tag in doc.tags.slice(0, 3)" :key="tag" class="text-[10px] px-2 py-0.5 rounded-full bg-muted text-muted-foreground">{{ formatTagLabel(tag) }}</span>
                  </div>
                </AppTableCell>
                <AppTableCell class="text-muted-foreground whitespace-nowrap text-xs">{{ doc.published_date ? doc.published_date.slice(0, 16) : '—' }}</AppTableCell>
                <AppTableCell class="text-muted-foreground whitespace-nowrap text-xs">{{ doc.ingested_at ? formatDate(doc.ingested_at) : '—' }}</AppTableCell>
              </AppTableRow>
            </AppTableBody>
          </AppTable>
          <p class="px-4 py-3 text-xs text-muted-foreground border-t border-border bg-slate-50/50">
            Hiển thị {{ legalDocuments.length }} văn bản đã nhập vào KB.
          </p>
        </AppCard>
      </div>

      <!-- Staff tab -->
      <div v-if="activeTab === 'staff'" class="p-6 space-y-6">
        <!-- Info banner -->
        <div class="rounded-xl border border-blue-200 bg-blue-50 p-4 flex gap-3">
          <div class="text-blue-500 shrink-0 mt-0.5 text-lg">
            <BadgeInfo class="h-5 w-5" />
          </div>
          <p class="text-sm text-blue-700">
            Thêm tài liệu nội bộ tại đây để <strong>AI Staff Assistant</strong> có thể trả lời chính xác hơn về quy trình, chính sách và hướng dẫn cho nhân viên.
          </p>
        </div>

        <!-- Quick-add presets -->
        <div>
          <h3 class="text-sm font-semibold text-secondary-foreground mb-3 uppercase tracking-wide">Thêm nhanh theo loại tài liệu</h3>
          <div class="grid grid-cols-2 md:grid-cols-4 gap-3">
            <button
              v-for="preset in staffDocPresets"
              :key="preset.tag"
              class="flex flex-col items-center gap-2 rounded-xl border border-border bg-card p-4 hover:border-[#0D47A1]/40 hover:shadow-sm transition-colors cursor-pointer text-center"
              @click="openStaffDocDialog(preset)"
            >
              <span class="text-primary bg-[#0D47A1]/10 rounded-lg p-2">
                <component :is="preset.icon" class="h-5 w-5" />
              </span>
              <span class="text-sm font-semibold text-secondary-foreground">{{ preset.label }}</span>
              <span class="text-xs text-muted-foreground">{{ preset.description }}</span>
            </button>
          </div>
        </div>

        <!-- Existing staff docs -->
        <div>
          <h3 class="text-sm font-semibold text-secondary-foreground mb-3 uppercase tracking-wide">Tài liệu nhân viên hiện có</h3>
          <div v-if="staffDocsLoading" class="flex justify-center py-8">
            <Loader2 class="h-6 w-6 animate-spin text-muted-foreground shrink-0" />
          </div>
          <div v-else-if="staffDocuments.length === 0" class="text-center text-muted-foreground py-8 rounded-xl border border-dashed border-slate-300 text-sm">
            Chưa có tài liệu nhân viên nào. Hãy thêm qua các nút nhanh ở trên.
          </div>
          <div v-else class="space-y-2">
            <div
              v-for="doc in staffDocuments"
              :key="doc.id"
              class="rounded-xl border border-border bg-card px-4 py-3 flex items-center gap-3"
            >
              <div class="flex-1 min-w-0">
                <div class="font-medium text-sm text-foreground truncate">{{ doc.title }}</div>
                <div class="flex gap-1 mt-1">
                  <span v-for="tag in doc.tags" :key="tag" class="text-[10px] px-1.5 py-0.5 rounded-full bg-muted text-muted-foreground">{{ formatTagLabel(tag) }}</span>
                </div>
              </div>
              <span class="text-xs text-muted-foreground shrink-0">{{ formatDate(doc.updated_at) }}</span>
            </div>
          </div>
        </div>

        <!-- Staff doc dialog -->
        <Dialog v-model:open="showStaffDocDialog">
          <DialogContent class="max-w-2xl font-manrope">
            <DialogHeader>
              <DialogTitle class="text-foreground">{{ staffDocPresetSelected?.label || 'Thêm tài liệu nhân viên' }}</DialogTitle>
              <DialogDescription class="text-muted-foreground">Tài liệu sẽ được tag tự động và dùng bởi AI Staff Assistant.</DialogDescription>
            </DialogHeader>
            <form class="space-y-4 py-2" @submit.prevent="saveStaffDoc">
              <div class="space-y-1.5">
                <label class="text-sm font-medium text-secondary-foreground">Tiêu đề *</label>
                <AppInput v-model="staffDocForm.title" placeholder="Tên tài liệu..." />
              </div>
              <div class="space-y-1.5">
                <label class="text-sm font-medium text-secondary-foreground">Nội dung *</label>
                <RichTextEditor v-model="staffDocForm.content" placeholder="Nhập nội dung..." />
              </div>
              <div class="space-y-1.5">
                <label class="text-sm font-medium text-secondary-foreground">Tags</label>
                <TagInput v-model="staffDocForm.tags" placeholder="Nhập tags..." />
              </div>
              <DialogFooter class="gap-2 pt-2">
                <AppButton variant="secondary" type="button" @click="showStaffDocDialog = false">Huỷ</AppButton>
                <AppButton variant="primary" type="submit" :disabled="!staffDocForm.title || !staffDocForm.content || staffDocSaving" :loading="staffDocSaving">Lưu tài liệu</AppButton>
              </DialogFooter>
            </form>
          </DialogContent>
        </Dialog>
      </div>
    </div>

    <!-- Document Edit Dialog -->
    <DocumentEditDialog
      :open="showDocumentDialog"
      :editing="!!editingDoc"
      :form="docForm"
      :saving="saving"
      @update:open="showDocumentDialog = $event"
      @update:form="docForm = $event"
      @save="saveDocument"
    />

    <!-- FAQ Dialog -->
    <Dialog v-model:open="showFAQDialog">
      <DialogContent class="max-w-lg font-manrope">
        <DialogHeader>
          <DialogTitle class="text-foreground">Thêm FAQ</DialogTitle>
        </DialogHeader>
        <form class="space-y-4 py-2" @submit.prevent="saveFAQ">
          <div class="space-y-1.5">
            <label class="text-sm font-medium text-secondary-foreground">Câu hỏi *</label>
            <AppInput v-model="faqForm.question" placeholder="VD: Chính sách đổi trả như thế nào?" />
          </div>
          <div class="space-y-1.5">
            <label class="text-sm font-medium text-secondary-foreground">Câu trả lời *</label>
            <textarea
              v-model="faqForm.answer"
              rows="4"
              placeholder="Nhập câu trả lời..."
              class="w-full px-3 py-2 bg-card border border-border rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-[#0D47A1]/20 focus:border-primary transition-colors resize-none font-manrope"
            />
          </div>
          <div class="space-y-1.5">
            <label class="text-sm font-medium text-secondary-foreground">Tags</label>
            <TagInput v-model="faqForm.tags" placeholder="Nhập tags" />
          </div>
          <DialogFooter class="gap-2 pt-2">
            <AppButton variant="secondary" type="button" @click="showFAQDialog = false">Hủy</AppButton>
            <AppButton variant="primary" type="submit" :disabled="!faqForm.question || !faqForm.answer || saving" :loading="saving">Thêm FAQ</AppButton>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>

    <!-- Upload Dialog -->
    <Dialog v-model:open="showUploadDialog">
      <DialogContent class="max-w-lg font-manrope">
        <DialogHeader>
          <DialogTitle class="text-foreground">Tải lên tài liệu</DialogTitle>
        </DialogHeader>
        <form class="space-y-4 py-2" @submit.prevent="uploadFile">
          <div
            :class="['rounded-xl border-2 border-dashed p-8 text-center cursor-pointer transition-colors', isDragging ? 'border-primary bg-blue-50' : 'border-border hover:border-[#0D47A1]/40']"
            @dragover.prevent="isDragging = true"
            @dragleave="isDragging = false"
            @drop.prevent="handleDrop"
            @click="fileInput?.click()"
          >
            <input ref="fileInput" type="file" accept=".txt,.pdf,.doc,.docx,.md" class="hidden" @change="handleFileSelect" />
            <Upload class="h-8 w-8 text-slate-300 mx-auto mb-2 shrink-0" />
            <p class="text-sm text-muted-foreground"><strong>Kéo thả file vào đây</strong> hoặc click để chọn</p>
            <p class="text-xs text-muted-foreground mt-1">Hỗ trợ: TXT, PDF, DOC, DOCX, MD</p>
          </div>

          <div v-if="uploadForm.file" class="flex items-center gap-3 p-3 rounded-lg border border-border bg-background">
            <FileText class="h-4 w-4 text-muted-foreground shrink-0" />
            <span class="text-sm text-secondary-foreground flex-1 truncate">{{ uploadForm.file.name }}</span>
            <button type="button" class="text-muted-foreground hover:text-muted-foreground transition-colors" @click="uploadForm.file = null">
              <X class="h-4 w-4 shrink-0" />
            </button>
          </div>

          <div class="space-y-1.5">
            <label class="text-sm font-medium text-secondary-foreground">Tags</label>
            <TagInput v-model="uploadForm.tags" placeholder="Nhập tags cho file" />
          </div>

          <DialogFooter class="gap-2 pt-2">
            <AppButton variant="secondary" type="button" @click="showUploadDialog = false">Hủy</AppButton>
            <AppButton variant="primary" type="submit" :disabled="!uploadForm.file || uploading" :loading="uploading">Tải lên</AppButton>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  </div>
</template>
