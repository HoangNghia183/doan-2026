<template>
  <div class="flex flex-col h-full bg-background">
    <!-- Header -->
    <div class="flex items-center justify-between p-4 border-b">
      <div>
        <h1 class="text-2xl font-bold">Đơn nghỉ phép</h1>
        <p class="text-muted-foreground text-sm">Nộp và theo dõi đơn xin nghỉ phép của bạn</p>
      </div>
      <Button @click="showNewDialog = true">
        <Plus class="h-4 w-4 mr-2" />
        Nộp đơn mới
      </Button>
    </div>

    <!-- Content -->
    <div class="flex-1 overflow-auto p-4 space-y-4">
      <!-- Stats row -->
      <div class="grid grid-cols-2 md:grid-cols-4 gap-3">
        <div
          v-for="stat in stats"
          :key="stat.label"
          class="rounded-lg border bg-card p-3 text-center"
        >
          <div class="text-2xl font-bold" :class="stat.color">{{ stat.count }}</div>
          <div class="text-xs text-muted-foreground mt-1">{{ stat.label }}</div>
        </div>
      </div>

      <!-- Loading -->
      <div v-if="loading" class="flex justify-center py-12">
        <div class="animate-spin rounded-full h-8 w-8 border-b-2 border-primary" />
      </div>

      <!-- Empty -->
      <div v-else-if="requests.length === 0" class="flex flex-col items-center py-16 text-muted-foreground gap-3">
        <CalendarOff class="h-12 w-12 opacity-40" />
        <p>Bạn chưa có đơn nghỉ phép nào.</p>
        <Button variant="outline" @click="showNewDialog = true">Nộp đơn đầu tiên</Button>
      </div>

      <!-- Request list -->
      <div v-else class="space-y-3">
        <div
          v-for="req in requests"
          :key="req.id"
          class="rounded-lg border bg-card p-4 flex items-start gap-4"
        >
          <div
            class="mt-0.5 h-3 w-3 rounded-full shrink-0"
            :class="statusColor(req.status)"
          />
          <div class="flex-1 min-w-0">
            <div class="flex items-center gap-2 flex-wrap">
              <span class="font-medium">{{ leaveTypeLabel(req.leave_type) }}</span>
              <Badge :variant="statusVariant(req.status)">{{ statusLabel(req.status) }}</Badge>
            </div>
            <div class="text-sm text-muted-foreground mt-1">
              {{ formatDate(req.start_date) }} → {{ formatDate(req.end_date) }}
              <span class="ml-2 text-xs">({{ dayCount(req.start_date, req.end_date) }} ngày)</span>
            </div>
            <div v-if="req.reason" class="text-sm mt-1 line-clamp-2">{{ req.reason }}</div>
            <div v-if="req.review_note" class="text-xs text-muted-foreground mt-1 italic">
              Ghi chú: {{ req.review_note }}
            </div>
          </div>
          <Button
            v-if="req.status === 'pending'"
            variant="ghost"
            size="sm"
            class="text-destructive hover:text-destructive shrink-0"
            @click="cancelRequest(req.id)"
          >
            Huỷ
          </Button>
        </div>
      </div>
    </div>

    <!-- New Request Dialog -->
    <Dialog v-model:open="showNewDialog">
      <DialogContent class="max-w-md">
        <DialogHeader>
          <DialogTitle>Nộp đơn nghỉ phép</DialogTitle>
          <DialogDescription>Điền thông tin và gửi đơn để admin xét duyệt.</DialogDescription>
        </DialogHeader>

        <form @submit.prevent="submitRequest" class="space-y-4">
          <div class="space-y-1.5">
            <Label>Loại nghỉ phép</Label>
            <Select v-model="form.leave_type">
              <SelectTrigger>
                <SelectValue placeholder="Chọn loại nghỉ" />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="annual">Nghỉ phép năm</SelectItem>
                <SelectItem value="sick">Nghỉ ốm</SelectItem>
                <SelectItem value="personal">Việc cá nhân</SelectItem>
                <SelectItem value="unpaid">Nghỉ không lương</SelectItem>
              </SelectContent>
            </Select>
          </div>

          <div class="grid grid-cols-2 gap-3">
            <div class="space-y-1.5">
              <Label>Ngày bắt đầu</Label>
              <Input type="date" v-model="form.start_date" :min="today" required />
            </div>
            <div class="space-y-1.5">
              <Label>Ngày kết thúc</Label>
              <Input type="date" v-model="form.end_date" :min="form.start_date || today" required />
            </div>
          </div>

          <div class="space-y-1.5">
            <Label>Lý do <span class="text-muted-foreground">(tuỳ chọn)</span></Label>
            <Textarea v-model="form.reason" placeholder="Mô tả lý do nghỉ..." rows="3" />
          </div>

          <div v-if="formError" class="text-sm text-destructive">{{ formError }}</div>

          <DialogFooter>
            <Button type="button" variant="outline" @click="showNewDialog = false">Huỷ</Button>
            <Button type="submit" :disabled="submitting">
              <span v-if="submitting">Đang gửi...</span>
              <span v-else>Gửi đơn</span>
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
  reactive,
  ref,
} from 'vue';

import {
  CalendarOff,
  Plus,
} from 'lucide-vue-next';

import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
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
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select';
import { Textarea } from '@/components/ui/textarea';
import { confirmDialog } from '@/lib/confirm-dialog';

defineOptions({ name: 'LeaveRequestView' });

const API = import.meta.env.VITE_API_URL || 'http://localhost:8000';
const token = () => localStorage.getItem('auth_token') || '';

interface LeaveRequest {
  id: string;
  leave_type: string;
  start_date: string;
  end_date: string;
  reason?: string;
  status: string;
  review_note?: string;
  created_at: string;
}

const requests = ref<LeaveRequest[]>([]);
const loading = ref(false);
const showNewDialog = ref(false);
const submitting = ref(false);
const formError = ref('');

const today = new Date().toISOString().split('T')[0];

const form = reactive({
  leave_type: 'annual',
  start_date: '',
  end_date: '',
  reason: '',
});

const stats = computed(() => [
  {
    label: 'Đang chờ',
    count: requests.value.filter((r) => r.status === 'pending').length,
    color: 'text-amber-500',
  },
  {
    label: 'Được duyệt',
    count: requests.value.filter((r) => r.status === 'approved').length,
    color: 'text-green-500',
  },
  {
    label: 'Bị từ chối',
    count: requests.value.filter((r) => r.status === 'rejected').length,
    color: 'text-destructive',
  },
  {
    label: 'Tổng cộng',
    count: requests.value.length,
    color: 'text-foreground',
  },
]);

async function fetchRequests() {
  loading.value = true;
  try {
    const res = await fetch(`${API}/api/v1/staff/leave-requests`, {
      headers: { Authorization: `Bearer ${token()}` },
    });
    if (res.ok) requests.value = await res.json();
  } finally {
    loading.value = false;
  }
}

async function submitRequest() {
  formError.value = '';
  if (!form.start_date || !form.end_date) {
    formError.value = 'Vui lòng chọn ngày bắt đầu và kết thúc.';
    return;
  }
  submitting.value = true;
  try {
    const res = await fetch(`${API}/api/v1/staff/leave-requests`, {
      method: 'POST',
      headers: {
        Authorization: `Bearer ${token()}`,
        'Content-Type': 'application/json',
      },
      body: JSON.stringify(form),
    });
    if (!res.ok) {
      const err = await res.json();
      formError.value = err.detail || 'Có lỗi xảy ra.';
      return;
    }
    showNewDialog.value = false;
    Object.assign(form, { leave_type: 'annual', start_date: '', end_date: '', reason: '' });
    await fetchRequests();
  } finally {
    submitting.value = false;
  }
}

async function cancelRequest(id: string) {
  const confirmed = await confirmDialog({
    title: 'Hủy đơn nghỉ phép',
    message: 'Bạn có chắc muốn huỷ đơn này không?',
    confirmText: 'Hủy đơn',
    destructive: true,
  })
  if (!confirmed) return;
  await fetch(`${API}/api/v1/staff/leave-requests/${id}`, {
    method: 'DELETE',
    headers: { Authorization: `Bearer ${token()}` },
  });
  await fetchRequests();
}

// Helpers
function formatDate(d: string) {
  return new Date(d).toLocaleDateString('vi-VN');
}

function dayCount(start: string, end: string) {
  const s = new Date(start);
  const e = new Date(end);
  return Math.round((e.getTime() - s.getTime()) / 86400000) + 1;
}

function leaveTypeLabel(t: string) {
  const map: Record<string, string> = {
    annual: 'Phép năm',
    sick: 'Nghỉ ốm',
    personal: 'Việc cá nhân',
    unpaid: 'Không lương',
  };
  return map[t] || t;
}

function statusLabel(s: string) {
  const map: Record<string, string> = {
    pending: 'Đang chờ',
    approved: 'Đã duyệt',
    rejected: 'Bị từ chối',
    cancelled: 'Đã huỷ',
  };
  return map[s] || s;
}

function statusVariant(s: string): 'default' | 'secondary' | 'destructive' | 'outline' {
  if (s === 'approved') return 'default';
  if (s === 'rejected') return 'destructive';
  if (s === 'pending') return 'secondary';
  return 'outline';
}

function statusColor(s: string) {
  if (s === 'approved') return 'bg-green-500';
  if (s === 'rejected') return 'bg-destructive';
  if (s === 'pending') return 'bg-amber-500';
  return 'bg-muted';
}

onMounted(fetchRequests);
</script>
