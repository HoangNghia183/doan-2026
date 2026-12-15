<template>
  <div class="mx-auto max-w-5xl p-6 space-y-5 font-manrope">
    <!-- Header -->
    <div class="flex items-start justify-between flex-wrap gap-4">
      <div>
        <h1 class="text-2xl font-bold text-foreground">Lịch Thuế</h1>
        <p class="mt-0.5 text-sm text-muted-foreground">
          Nhắc hạn nộp thuế / BHXH / báo cáo trong cửa hàng — chỉ là lịch nội bộ, không kết nối cơ quan thuế.
        </p>
      </div>
      <button
        class="flex items-center gap-2 bg-primary text-primary-foreground px-4 py-2 rounded-lg font-semibold text-sm hover:bg-blue-800 active:scale-95 transition-colors duration-150 shadow-sm"
        @click="openCreateDialog"
      >
        <Plus class="h-4 w-4 shrink-0" />        Thêm sự kiện
      </button>
    </div>

    <!-- Mục đích & luồng dùng (trực quan) -->
    <div
      class="rounded-2xl border border-border bg-card p-4 shadow-sm sm:p-5"
    >
      <div class="flex flex-wrap items-start gap-3">
        <div
          class="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-[#0D47A1]/10 text-primary"
        >
          <Info class="h-5 w-5" />
        </div>
        <div class="min-w-0 flex-1 space-y-3">
          <div>
            <p class="font-semibold text-foreground">Màn hình này làm gì?</p>
            <p class="mt-1 text-sm leading-relaxed text-muted-foreground">
              Bạn (admin) ghi lại
              <strong class="font-medium text-foreground">ngày phải làm việc với thuế / BHXH / báo cáo</strong>
              của shop. Hệ thống chỉ
              <strong class="font-medium text-foreground">lưu + hiển thị + nhắc trong dashboard</strong>
              (và có thể tra qua Trợ lý Admin). Đây
              <strong class="font-medium text-foreground">không phải</strong>
              phần mềm kê khai thuế và
              <strong class="font-medium text-foreground">không thay</strong>
              tư vấn kế toán.
            </p>
          </div>
          <div class="grid gap-3 sm:grid-cols-3">
            <div class="rounded-xl border border-white/80 bg-white/90 p-3 shadow-sm">
              <p class="text-xs font-bold uppercase tracking-wide text-muted-foreground">Bước 1</p>
              <p class="mt-1 text-sm font-medium text-foreground">Thêm hạn</p>
              <p class="mt-0.5 text-xs text-muted-foreground">Nút &quot;Thêm sự kiện&quot; — tiêu đề, ngày, loại (GTGT, TNDN…).</p>
            </div>
            <div class="rounded-xl border border-white/80 bg-white/90 p-3 shadow-sm">
              <p class="text-xs font-bold uppercase tracking-wide text-muted-foreground">Bước 2</p>
              <p class="mt-1 text-sm font-medium text-foreground">Theo dõi</p>
              <p class="mt-0.5 text-xs text-muted-foreground">Ô màu + danh sách quá hạn / sắp tới. Đánh dấu xong khi đã nộp.</p>
            </div>
            <div class="rounded-xl border border-white/80 bg-white/90 p-3 shadow-sm">
              <p class="text-xs font-bold uppercase tracking-wide text-muted-foreground">Bước 3</p>
              <p class="mt-1 text-sm font-medium text-foreground">Hỏi AI (tuỳ chọn)</p>
              <p class="mt-0.5 text-xs text-muted-foreground">
                Ở
                <RouterLink
                  to="/dashboard/admin-assistant"
                  class="font-medium text-primary underline-offset-2 hover:underline"
                >
                  Trợ lý Admin
                </RouterLink>
                có thể hỏi deadline sắp tới — bot đọc đúng dữ liệu bạn đã lưu ở đây.
              </p>
            </div>
          </div>
        </div>
      </div>
    </div>

    <!-- Summary chips -->
    <div class="flex flex-wrap gap-3">
      <div class="flex items-center gap-1.5 rounded-lg bg-red-500/10 text-red-600 px-3 py-2 text-sm font-medium">
        <AlertTriangle class="h-3.5 w-3.5" />
        <span>{{ overdueEvents.length }} quá hạn</span>
      </div>
      <div class="flex items-center gap-1.5 rounded-lg bg-amber-500/15 text-amber-700 px-3 py-2 text-sm font-medium">
        <Clock class="h-3.5 w-3.5" />
        <span>{{ soonEvents.length }} trong 7 ngày</span>
      </div>
      <div class="flex items-center gap-1.5 rounded-lg bg-blue-500/10 text-blue-600 px-3 py-2 text-sm font-medium">
        <CalendarDays class="h-3.5 w-3.5" />
        <span>{{ upcomingEvents.length }} trong 30 ngày</span>
      </div>
      <div class="flex items-center gap-1.5 rounded-lg bg-green-500/10 text-green-700 px-3 py-2 text-sm font-medium">
        <CheckCircle2 class="h-3.5 w-3.5" />
        <span>{{ events.length }} tổng sự kiện</span>
      </div>
    </div>

    <!-- Filter row -->
    <div class="flex items-center justify-between flex-wrap gap-3">
      <div class="flex gap-1 bg-muted p-1 rounded-lg">
        <Button
          v-for="f in filters"
          :key="f.key"
          :variant="activeFilter === f.key ? 'secondary' : 'ghost'"
          size="sm"
          @click="activeFilter = f.key"
        >
          {{ f.label }}
        </Button>
      </div>
      <div class="flex items-center gap-2">
        <Checkbox id="show-completed" v-model:checked="showCompleted" @update:checked="loadEvents" />
        <Label for="show-completed" class="cursor-pointer text-sm text-muted-foreground">Hiện đã hoàn thành</Label>
      </div>
    </div>

    <!-- Loading -->
    <div v-if="loading" class="flex flex-col items-center py-16 gap-3 text-muted-foreground">
      <div class="h-10 w-10 rounded-full border-4 border-border border-t-primary animate-spin" />
      <p class="text-sm">Đang tải lịch thuế...</p>
    </div>

    <!-- Empty -->
    <div
      v-else-if="filteredEvents.length === 0"
      class="flex flex-col items-center rounded-2xl border border-dashed border-border bg-slate-50/50 py-14 px-4 text-center"
    >
      <div class="h-20 w-20 rounded-full bg-muted flex items-center justify-center">
        <CalendarDays class="h-10 w-10 text-muted-foreground" />
      </div>
      <h3 class="mt-4 text-lg font-semibold text-foreground">Chưa có sự kiện để hiển thị</h3>
      <p v-if="activeFilter !== 'all'" class="mt-1 max-w-md text-sm text-muted-foreground">
        Thử chọn &quot;Tất cả&quot; hoặc bỏ lọc — có thể không có mục thuộc danh mục này.
      </p>
      <template v-else>
        <p class="mt-2 max-w-lg text-sm leading-relaxed text-muted-foreground">
          Danh sách đang trống: hoặc tổ chức mới chưa có dữ liệu mẫu, hoặc bạn chưa thêm hạn. Bấm bên dưới để tạo ví dụ
          &quot;Kê khai GTGT tháng&quot;, &quot;BHXH&quot;… theo đúng lịch shop của bạn.
        </p>
        <ul class="mt-4 max-w-md text-left text-sm text-muted-foreground space-y-2">
          <li class="flex gap-2">
            <span class="font-bold text-primary">1.</span>
            <span><strong class="text-foreground">Thêm sự kiện</strong> — ghi ngày phải nộp / làm việc.</span>
          </li>
          <li class="flex gap-2">
            <span class="font-bold text-primary">2.</span>
            <span>Sau khi có dữ liệu, các ô đếm phía trên và danh sách bên dưới sẽ <strong class="text-foreground">tự cập nhật</strong>.</span>
          </li>
          <li class="flex gap-2">
            <span class="font-bold text-primary">3.</span>
            <span>Có thể hỏi <strong class="text-foreground">Trợ lý Admin</strong> về deadline sắp tới (đọc từ lịch này).</span>
          </li>
        </ul>
      </template>
      <Button class="mt-6" @click="openCreateDialog">
        <Plus class="mr-2 h-4 w-4" />
        Thêm sự kiện đầu tiên
      </Button>
    </div>

    <!-- Events List -->
    <div v-else class="space-y-6">
      <!-- Overdue section -->
      <div v-if="overdueInFilter.length > 0" class="space-y-2">
        <div class="flex items-center gap-1.5 text-sm font-semibold text-red-600 border-b border-border pb-1">
          <AlertTriangle class="h-4 w-4" />
          Quá hạn ({{ overdueInFilter.length }})
        </div>
        <div
          v-for="event in overdueInFilter"
          :key="event.id"
          class="flex items-start gap-4 p-4 rounded-xl border border-red-200/70 bg-red-500/3 hover:shadow-sm transition-shadow"
        >
          <div class="flex flex-col items-center justify-center w-14 h-14 rounded-lg bg-red-500/15 text-red-600 shrink-0">
            <span class="text-xl font-bold leading-none">{{ event.due_date.slice(8, 10) }}</span>
            <span class="text-[11px] font-semibold uppercase">{{ monthName(event.due_date) }}</span>
          </div>
          <div class="flex-1 min-w-0">
            <p class="text-sm font-semibold text-foreground mb-1">{{ event.title }}</p>
            <div class="flex flex-wrap gap-1.5 items-center">
              <Badge v-if="event.category" variant="outline" class="text-[11px]">{{ categoryLabel(event.category) }}</Badge>
              <Badge variant="destructive" class="text-[11px]">{{ Math.abs(event.days_until) }} ngày quá hạn</Badge>
              <span v-if="event.is_recurring" class="text-xs text-muted-foreground">↺ Định kỳ</span>
            </div>
            <p v-if="event.description" class="text-xs text-muted-foreground mt-1">{{ event.description }}</p>
          </div>
          <div class="flex gap-1 shrink-0">
            <Button variant="ghost" size="icon" class="h-8 w-8 hover:text-green-600" @click="completeEvent(event.id)" title="Hoàn thành">
              <CheckCircle2 class="h-4 w-4" />
            </Button>
            <Button variant="ghost" size="icon" class="h-8 w-8 hover:text-blue-600" @click="openEditDialog(event)" title="Sửa">
              <Pencil class="h-4 w-4" />
            </Button>
            <Button variant="ghost" size="icon" class="h-8 w-8 hover:text-destructive" @click="deleteEvent(event.id)" title="Xóa">
              <Trash2 class="h-4 w-4" />
            </Button>
          </div>
        </div>
      </div>

      <!-- Upcoming section -->
      <div v-if="upcomingInFilter.length > 0" class="space-y-2">
        <div class="flex items-center gap-1.5 text-sm font-semibold text-blue-600 border-b border-border pb-1">
          <CalendarDays class="h-4 w-4" />
          Sắp đến hạn ({{ upcomingInFilter.length }})
        </div>
        <div
          v-for="event in upcomingInFilter"
          :key="event.id"
          class="flex items-start gap-4 p-4 rounded-xl border hover:shadow-sm transition-shadow"
          :class="event.days_until <= 7 ? 'border-amber-200/70 bg-amber-500/3' : 'border-border bg-card'"
        >
          <div
            class="flex flex-col items-center justify-center w-14 h-14 rounded-lg shrink-0"
            :class="event.days_until <= 7 ? 'bg-amber-500/15 text-amber-700' : 'bg-blue-500/10 text-blue-600'"
          >
            <span class="text-xl font-bold leading-none">{{ event.due_date.slice(8, 10) }}</span>
            <span class="text-[11px] font-semibold uppercase">{{ monthName(event.due_date) }}</span>
          </div>
          <div class="flex-1 min-w-0">
            <p class="text-sm font-semibold text-foreground mb-1">{{ event.title }}</p>
            <div class="flex flex-wrap gap-1.5 items-center">
              <Badge v-if="event.category" variant="outline" class="text-[11px]">{{ categoryLabel(event.category) }}</Badge>
              <Badge
                variant="secondary"
                class="text-[11px]"
                :class="event.days_until <= 7 ? 'bg-amber-100 text-amber-700' : ''"
              >
                {{ event.days_until === 0 ? 'Hôm nay' : `Còn ${event.days_until} ngày` }}
              </Badge>
              <span v-if="event.is_recurring" class="text-xs text-muted-foreground">↺ Định kỳ</span>
            </div>
            <p v-if="event.description" class="text-xs text-muted-foreground mt-1">{{ event.description }}</p>
          </div>
          <div class="flex gap-1 shrink-0">
            <Button variant="ghost" size="icon" class="h-8 w-8 hover:text-green-600" @click="completeEvent(event.id)" title="Hoàn thành">
              <CheckCircle2 class="h-4 w-4" />
            </Button>
            <Button variant="ghost" size="icon" class="h-8 w-8 hover:text-blue-600" @click="openEditDialog(event)" title="Sửa">
              <Pencil class="h-4 w-4" />
            </Button>
            <Button variant="ghost" size="icon" class="h-8 w-8 hover:text-destructive" @click="deleteEvent(event.id)" title="Xóa">
              <Trash2 class="h-4 w-4" />
            </Button>
          </div>
        </div>
      </div>

      <!-- Completed section -->
      <div v-if="completedInFilter.length > 0" class="space-y-2">
        <div class="flex items-center gap-1.5 text-sm font-semibold text-muted-foreground border-b border-border pb-1">
          <CheckCircle2 class="h-4 w-4" />
          Đã hoàn thành ({{ completedInFilter.length }})
        </div>
        <div
          v-for="event in completedInFilter"
          :key="event.id"
          class="flex items-start gap-4 p-4 rounded-xl border border-border bg-card opacity-60 hover:opacity-80 transition-opacity"
        >
          <div class="flex flex-col items-center justify-center w-14 h-14 rounded-lg bg-muted text-muted-foreground shrink-0">
            <span class="text-xl font-bold leading-none">{{ event.due_date.slice(8, 10) }}</span>
            <span class="text-[11px] font-semibold uppercase">{{ monthName(event.due_date) }}</span>
          </div>
          <div class="flex-1 min-w-0">
            <p class="text-sm font-semibold text-muted-foreground line-through mb-1">{{ event.title }}</p>
            <div class="flex flex-wrap gap-1.5 items-center">
              <Badge v-if="event.category" variant="outline" class="text-[11px]">{{ categoryLabel(event.category) }}</Badge>
              <span class="text-xs text-green-700 font-medium">✓ Hoàn thành</span>
            </div>
          </div>
          <Button variant="ghost" size="icon" class="h-8 w-8 hover:text-destructive shrink-0" @click="deleteEvent(event.id)" title="Xóa">
            <Trash2 class="h-4 w-4" />
          </Button>
        </div>
      </div>
    </div>

    <!-- Create / Edit Dialog -->
    <Dialog v-model:open="showDialog">
      <DialogContent class="max-w-md">
        <DialogHeader>
          <DialogTitle>{{ editingEvent ? 'Chỉnh sửa sự kiện' : 'Thêm sự kiện thuế' }}</DialogTitle>
          <p class="text-sm text-muted-foreground pt-1">
            Ghi một mốc bạn cần nhớ (ví dụ hạn nộp tờ khai). Chỉ lưu trong hệ thống — không gửi lên cơ quan thuế.
          </p>
        </DialogHeader>
        <form @submit.prevent="saveEvent" class="space-y-4 py-2">
          <div class="space-y-1.5">
            <Label for="title">Tiêu đề *</Label>
            <Input id="title" v-model="form.title" placeholder="VD: Khai thuế GTGT tháng 3" required />
          </div>
          <div class="space-y-1.5">
            <Label for="due_date">Ngày đến hạn *</Label>
            <Input id="due_date" v-model="form.due_date" type="date" required />
          </div>
          <div class="form-group">
            <Label for="category">Loại</Label>
            <Select v-model="form.category">
              <SelectTrigger id="category">
                <SelectValue placeholder="-- Chọn loại --" />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="">-- Chọn loại --</SelectItem>
                <SelectItem value="vat">Thuế GTGT</SelectItem>
                <SelectItem value="cit">Thuế TNDN</SelectItem>
                <SelectItem value="social_insurance">BHXH</SelectItem>
                <SelectItem value="annual">Báo cáo năm</SelectItem>
                <SelectItem value="other">Khác</SelectItem>
              </SelectContent>
            </Select>
          </div>
          <div class="space-y-1.5">
            <Label for="description">Ghi chú</Label>
            <Textarea id="description" v-model="form.description" :rows="3" placeholder="Mô tả thêm..." />
          </div>
          <div class="flex items-center gap-2">
            <Checkbox id="is-recurring" v-model:checked="form.is_recurring" />
            <Label for="is-recurring" class="cursor-pointer">Lặp lại định kỳ</Label>
          </div>
          <div v-if="form.is_recurring" class="space-y-1.5">
            <Label for="recurrence_rule">Quy tắc lặp</Label>
            <Input id="recurrence_rule" v-model="form.recurrence_rule" placeholder="VD: monthly:20 hoặc yearly:03-31" />
          </div>
          <DialogFooter>
            <Button type="button" variant="outline" @click="showDialog = false">Hủy</Button>
            <Button type="submit" :disabled="!form.title || !form.due_date || saving">
              {{ saving ? 'Đang lưu...' : editingEvent ? 'Cập nhật' : 'Tạo mới' }}
            </Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  </div>
</template>

<script setup lang="ts">
import {
  computed,
  onMounted,
  ref,
} from 'vue';

import {
  AlertTriangle,
  CalendarDays,
  CheckCircle2,
  Clock,
  Info,
  Pencil,
  Plus,
  Trash2,
} from 'lucide-vue-next';
import { RouterLink } from 'vue-router';
import { toast } from 'vue-sonner';

import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Checkbox } from '@/components/ui/checkbox';
import {
  Dialog,
  DialogContent,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select';
import { Textarea } from '@/components/ui/textarea';
import { confirmDialog } from '@/lib/confirm-dialog';
import apiClient from '@/services/api';

interface TaxEvent {
  id: string;
  title: string;
  description?: string;
  due_date: string;
  is_recurring: boolean;
  recurrence_rule?: string;
  is_completed: boolean;
  category?: string;
  days_until: number;
  created_at: string;
}

// ── State ──────────────────────────────────────────────────────────────────────
const events = ref<TaxEvent[]>([]);
const loading = ref(false);
const saving = ref(false);
const showCompleted = ref(false);
const activeFilter = ref<'all' | 'vat' | 'cit' | 'social_insurance' | 'annual'>('all');
const showDialog = ref(false);
const editingEvent = ref<TaxEvent | null>(null);

const filters: { key: typeof activeFilter.value; label: string }[] = [
  { key: 'all', label: 'Tất cả' },
  { key: 'vat', label: 'Thuế GTGT' },
  { key: 'cit', label: 'Thuế TNDN' },
  { key: 'social_insurance', label: 'BHXH' },
  { key: 'annual', label: 'Báo cáo năm' },
];

const form = ref({
  title: '',
  description: '',
  due_date: '',
  category: '',
  is_recurring: false,
  recurrence_rule: '',
});

// ── Computed ───────────────────────────────────────────────────────────────────
const filteredEvents = computed(() => {
  let list = events.value;
  if (activeFilter.value !== 'all') {
    list = list.filter((e) => e.category === activeFilter.value);
  }
  return list;
});

const overdueInFilter = computed(() =>
  filteredEvents.value.filter((e) => !e.is_completed && e.days_until < 0),
);
const upcomingInFilter = computed(() =>
  filteredEvents.value.filter((e) => !e.is_completed && e.days_until >= 0),
);
const completedInFilter = computed(() =>
  filteredEvents.value.filter((e) => e.is_completed),
);

const overdueEvents = computed(() => events.value.filter((e) => !e.is_completed && e.days_until < 0));
const soonEvents = computed(() =>
  events.value.filter((e) => !e.is_completed && e.days_until >= 0 && e.days_until <= 7),
);
const upcomingEvents = computed(() =>
  events.value.filter((e) => !e.is_completed && e.days_until >= 0 && e.days_until <= 30),
);

// ── API ────────────────────────────────────────────────────────────────────────
const loadEvents = async () => {
  loading.value = true;
  try {
    const params = new URLSearchParams();
    params.append('include_completed', showCompleted.value ? 'true' : 'false');
    const res = await apiClient.get(`/admin/tax-calendar?${params}`);
    events.value = res.data.events || [];
  } catch {
    toast.error('Không thể tải lịch thuế');
  } finally {
    loading.value = false;
  }
};

const openCreateDialog = () => {
  editingEvent.value = null;
  form.value = {
    title: '',
    description: '',
    due_date: '',
    category: '',
    is_recurring: false,
    recurrence_rule: '',
  };
  showDialog.value = true;
};

const openEditDialog = (event: TaxEvent) => {
  editingEvent.value = event;
  form.value = {
    title: event.title,
    description: event.description || '',
    due_date: event.due_date,
    category: event.category || '',
    is_recurring: event.is_recurring,
    recurrence_rule: event.recurrence_rule || '',
  };
  showDialog.value = true;
};

const saveEvent = async () => {
  saving.value = true;
  try {
    const payload = {
      title: form.value.title,
      description: form.value.description || null,
      due_date: form.value.due_date,
      category: form.value.category || null,
      is_recurring: form.value.is_recurring,
      recurrence_rule: form.value.is_recurring ? form.value.recurrence_rule || null : null,
    };
    if (editingEvent.value) {
      await apiClient.patch(`/admin/tax-calendar/${editingEvent.value.id}`, payload);
      toast.success('Đã cập nhật sự kiện thuế');
    } else {
      await apiClient.post('/admin/tax-calendar', payload);
      toast.success('Đã thêm sự kiện thuế mới');
    }
    showDialog.value = false;
    await loadEvents();
  } catch {
    toast.error('Không thể lưu sự kiện');
  } finally {
    saving.value = false;
  }
};

const completeEvent = async (id: string) => {
  try {
    await apiClient.post(`/admin/tax-calendar/${id}/complete`);
    toast.success('Đã đánh dấu hoàn thành');
    await loadEvents();
  } catch {
    toast.error('Không thể cập nhật trạng thái');
  }
};

const deleteEvent = async (id: string) => {
  const confirmed = await confirmDialog({
    title: 'Xóa sự kiện thuế',
    message: 'Bạn có chắc muốn xóa sự kiện này?',
    confirmText: 'Xóa',
    destructive: true,
  })
  if (!confirmed) return;
  try {
    await apiClient.delete(`/admin/tax-calendar/${id}`);
    toast.success('Đã xóa sự kiện');
    await loadEvents();
  } catch {
    toast.error('Không thể xóa sự kiện');
  }
};

const MONTH_NAMES = ['T1','T2','T3','T4','T5','T6','T7','T8','T9','T10','T11','T12'];
const monthName = (dateStr: string): string => {
  const m = parseInt(dateStr.slice(5, 7), 10);
  return MONTH_NAMES[m - 1] || '';
};

const CATEGORY_LABELS: Record<string, string> = {
  vat: 'GTGT',
  cit: 'TNDN',
  social_insurance: 'BHXH',
  annual: 'Báo cáo',
  other: 'Khác',
};
const categoryLabel = (cat?: string): string => (cat ? CATEGORY_LABELS[cat] ?? cat : '');

onMounted(() => loadEvents());
</script>

