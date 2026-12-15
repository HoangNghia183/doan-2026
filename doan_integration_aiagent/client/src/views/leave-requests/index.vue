<template>
  <div class="flex flex-col h-full bg-background font-manrope">
    <!-- Header -->
    <div class="flex items-center justify-between px-6 py-5 border-b border-border bg-card">
      <div>
        <h1 class="text-2xl font-bold text-foreground">Quản lý đơn nghỉ phép</h1>
        <p class="text-sm text-muted-foreground mt-0.5">Xét duyệt đơn nghỉ phép của nhân viên</p>
      </div>
      <!-- Filter -->
      <Select v-model="statusFilter" @update:model-value="fetchRequests">
        <SelectTrigger class="w-40">
          <SelectValue placeholder="Tất cả" />
        </SelectTrigger>
        <SelectContent>
          <SelectItem value="all">Tất cả</SelectItem>
          <SelectItem value="pending">Đang chờ</SelectItem>
          <SelectItem value="approved">Đã duyệt</SelectItem>
          <SelectItem value="rejected">Bị từ chối</SelectItem>
        </SelectContent>
      </Select>
    </div>

    <!-- Content -->
    <div class="flex-1 overflow-auto p-4">
      <div v-if="loading" class="flex justify-center py-12">
        <div class="animate-spin rounded-full h-8 w-8 border-b-2 border-primary" />
      </div>

      <div v-else-if="requests.length === 0" class="flex flex-col items-center py-16 text-muted-foreground gap-2">
        <ClipboardList class="h-12 w-12 opacity-40" />
        <p>Không có đơn nào.</p>
      </div>

      <div v-else class="space-y-3">
        <div
          v-for="req in requests"
          :key="req.id"
          class="rounded-lg border bg-card p-4"
        >
          <div class="flex items-start gap-3">
            <div class="flex-1 min-w-0">
              <div class="flex items-center gap-2 flex-wrap">
                <span class="font-semibold">{{ req.user_name || 'Nhân viên' }}</span>
                <Badge :variant="statusVariant(req.status)">{{ statusLabel(req.status) }}</Badge>
                <span class="text-sm text-muted-foreground">{{ leaveTypeLabel(req.leave_type) }}</span>
              </div>
              <div class="text-sm text-muted-foreground mt-1">
                {{ formatDate(req.start_date) }} → {{ formatDate(req.end_date) }}
                <span class="ml-1 text-xs">({{ dayCount(req.start_date, req.end_date) }} ngày)</span>
              </div>
              <div v-if="req.reason" class="text-sm mt-1">{{ req.reason }}</div>
              <div v-if="req.review_note" class="text-xs text-muted-foreground mt-1 italic">
                Ghi chú: {{ req.review_note }}
              </div>
            </div>

            <!-- Actions for pending only -->
            <div v-if="req.status === 'pending'" class="flex gap-2 shrink-0">
              <Button size="sm" @click="openReview(req, 'approve')">Duyệt</Button>
              <Button size="sm" variant="destructive" @click="openReview(req, 'reject')">Từ chối</Button>
            </div>
          </div>
        </div>
      </div>
    </div>

    <!-- Review Dialog -->
    <Dialog v-model:open="showReviewDialog">
      <DialogContent class="max-w-sm">
        <DialogHeader>
          <DialogTitle>
            {{ reviewAction === 'approve' ? 'Duyệt đơn nghỉ phép' : 'Từ chối đơn nghỉ phép' }}
          </DialogTitle>
        </DialogHeader>

        <div class="space-y-3">
          <p class="text-sm text-muted-foreground">
            {{ reviewAction === 'approve' ? 'Xác nhận duyệt đơn của' : 'Xác nhận từ chối đơn của' }}
            <strong>{{ reviewTarget?.user_name }}</strong>?
          </p>
          <div class="space-y-1.5">
            <Label>Ghi chú <span class="text-muted-foreground">(tuỳ chọn)</span></Label>
            <Textarea v-model="reviewNote" placeholder="Thêm ghi chú cho nhân viên..." rows="2" />
          </div>
        </div>

        <DialogFooter class="gap-2">
          <Button variant="outline" @click="showReviewDialog = false">Huỷ</Button>
          <Button
            :variant="reviewAction === 'approve' ? 'default' : 'destructive'"
            :disabled="reviewing"
            @click="submitReview"
          >
            {{ reviewing ? 'Đang xử lý...' : reviewAction === 'approve' ? 'Duyệt' : 'Từ chối' }}
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  </div>
</template>

<script setup lang="ts">
import {
  onMounted,
  ref,
} from 'vue';

import { ClipboardList } from 'lucide-vue-next';

import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import {
  Dialog,
  DialogContent,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog';
import { Label } from '@/components/ui/label';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select';
import { Textarea } from '@/components/ui/textarea';

defineOptions({ name: 'LeaveRequestManagementView' });

const API = import.meta.env.VITE_API_URL || 'http://localhost:8000';
const token = () => localStorage.getItem('auth_token') || '';

interface LeaveRequest {
  id: string;
  user_name?: string;
  leave_type: string;
  start_date: string;
  end_date: string;
  reason?: string;
  status: string;
  review_note?: string;
}

const requests = ref<LeaveRequest[]>([]);
const loading = ref(false);
const statusFilter = ref('all');

const showReviewDialog = ref(false);
const reviewTarget = ref<LeaveRequest | null>(null);
const reviewAction = ref<'approve' | 'reject'>('approve');
const reviewNote = ref('');
const reviewing = ref(false);

async function fetchRequests() {
  loading.value = true;
  try {
    const params = statusFilter.value !== 'all' ? `?status_filter=${statusFilter.value}` : '';
    const res = await fetch(`${API}/api/v1/admin/leave-requests${params}`, {
      headers: { Authorization: `Bearer ${token()}` },
    });
    if (res.ok) requests.value = await res.json();
  } finally {
    loading.value = false;
  }
}

function openReview(req: LeaveRequest, action: 'approve' | 'reject') {
  reviewTarget.value = req;
  reviewAction.value = action;
  reviewNote.value = '';
  showReviewDialog.value = true;
}

async function submitReview() {
  if (!reviewTarget.value) return;
  reviewing.value = true;
  try {
    await fetch(`${API}/api/v1/admin/leave-requests/${reviewTarget.value.id}`, {
      method: 'PATCH',
      headers: {
        Authorization: `Bearer ${token()}`,
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({ action: reviewAction.value, review_note: reviewNote.value }),
    });
    showReviewDialog.value = false;
    await fetchRequests();
  } finally {
    reviewing.value = false;
  }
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

onMounted(fetchRequests);
</script>
