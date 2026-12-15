<template>
  <div class="flex flex-col h-full bg-background font-manrope">
    <!-- Header -->
    <div class="flex items-center justify-between px-6 py-5 border-b border-border bg-card">
      <div>
        <h1 class="text-2xl font-bold text-foreground">Chấm công</h1>
        <p class="text-sm text-muted-foreground mt-0.5">Ghi nhận giờ làm việc hàng ngày</p>
      </div>
    </div>

    <div class="flex-1 overflow-auto p-4 space-y-6">
      <!-- Check-in / Check-out Widget -->
      <Card class="flex flex-col items-center gap-6 p-6">
        <!-- Current status -->
        <div class="text-center">
          <div
            class="h-24 w-24 rounded-full flex items-center justify-center mx-auto mb-3 transition-colors"
            :class="isCheckedIn ? 'bg-green-100 dark:bg-green-950' : 'bg-muted'"
          >
            <Clock
              class="h-10 w-10 transition-colors"
              :class="isCheckedIn ? 'text-green-600' : 'text-muted-foreground'"
            />
          </div>
          <div class="text-xl font-bold">
            {{ isCheckedIn ? 'Đang làm việc' : 'Chưa chấm công' }}
          </div>
          <div v-if="currentLog" class="text-sm text-muted-foreground mt-1">
            Vào lúc {{ formatTime(currentLog.check_in_at) }}
            <span v-if="currentLog.shift_name"> · {{ currentLog.shift_name }}</span>
          </div>
          <div v-if="isCheckedIn" class="text-lg font-mono tabular-nums mt-1 text-green-600">
            {{ elapsedTime }}
          </div>
        </div>

        <!-- Action button -->
        <div class="w-full max-w-xs space-y-3">
          <div v-if="!isCheckedIn" class="space-y-1.5">
            <Label>Ghi chú check-in <span class="text-muted-foreground">(tuỳ chọn)</span></Label>
            <Input v-model="note" placeholder="VD: Đến sớm hơn lịch..." />
          </div>
          <Button
            class="w-full h-12 text-base font-semibold"
            :variant="isCheckedIn ? 'destructive' : 'default'"
            :disabled="actionLoading"
            @click="isCheckedIn ? checkOut() : checkIn()"
          >
            <LogIn v-if="!isCheckedIn" class="h-5 w-5 mr-2" />
            <LogOut v-else class="h-5 w-5 mr-2" />
            {{ actionLoading ? 'Đang xử lý...' : isCheckedIn ? 'Chấm công ra' : 'Chấm công vào' }}
          </Button>
        </div>
      </Card>

      <!-- History -->
      <Card>
        <CardHeader>
          <CardTitle class="text-base">Lịch sử chấm công</CardTitle>
        </CardHeader>
        <CardContent>
          <div v-if="historyLoading" class="flex justify-center py-8">
            <div class="animate-spin rounded-full h-7 w-7 border-b-2 border-primary" />
          </div>

          <div v-else-if="history.length === 0" class="text-center text-muted-foreground py-8 text-sm">
            Chưa có lịch sử chấm công.
          </div>

          <div v-else class="space-y-2">
            <div
              v-for="log in history"
              :key="log.id"
              class="rounded-lg border px-4 py-3 flex items-center gap-3"
            >
              <div class="text-sm font-medium w-28 shrink-0">
                {{ formatDateShort(log.check_in_at) }}
              </div>
              <div class="flex-1 text-sm">
                <span class="text-green-600">{{ formatTime(log.check_in_at) }}</span>
                <span class="mx-1 text-muted-foreground">→</span>
                <span v-if="log.check_out_at" class="text-destructive">{{ formatTime(log.check_out_at) }}</span>
                <span v-else>
                  <Badge variant="outline" class="text-xs text-amber-600">chưa ra</Badge>
                </span>
              </div>
              <div v-if="log.shift_name" class="shrink-0">
                <Badge variant="secondary" class="text-xs">{{ log.shift_name }}</Badge>
              </div>
              <div v-if="log.check_out_at" class="text-xs font-mono tabular-nums text-muted-foreground shrink-0">
                {{ calcDuration(log.check_in_at, log.check_out_at) }}
              </div>
            </div>
          </div>
        </CardContent>
      </Card>
    </div>
  </div>
</template>

<script setup lang="ts">
import {
  computed,
  onMounted,
  onUnmounted,
  ref,
} from 'vue';

import {
  Clock,
  LogIn,
  LogOut,
} from 'lucide-vue-next';

import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import {
  Card,
  CardContent,
  CardHeader,
  CardTitle,
} from '@/components/ui/card';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { toast } from 'vue-sonner';

defineOptions({ name: 'AttendanceView' });

const API = import.meta.env.VITE_API_URL || 'http://localhost:8000';
const token = () => localStorage.getItem('auth_token') || '';

interface AttendanceLog {
  id: string;
  check_in_at: string;
  check_out_at?: string;
  shift_name?: string;
  method: string;
  note?: string;
}

const isCheckedIn = ref(false);
const currentLog = ref<AttendanceLog | null>(null);
const history = ref<AttendanceLog[]>([]);
const historyLoading = ref(false);
const actionLoading = ref(false);
const note = ref('');
const now = ref(new Date());

let ticker: ReturnType<typeof setInterval> | null = null;

const elapsedTime = computed(() => {
  if (!currentLog.value?.check_in_at) return '';
  const diff = now.value.getTime() - new Date(currentLog.value.check_in_at).getTime();
  const h = Math.floor(diff / 3600000);
  const m = Math.floor((diff % 3600000) / 60000);
  const s = Math.floor((diff % 60000) / 1000);
  return `${String(h).padStart(2, '0')}:${String(m).padStart(2, '0')}:${String(s).padStart(2, '0')}`;
});

async function fetchStatus() {
  const res = await fetch(`${API}/api/v1/staff/attendance/status`, {
    headers: { Authorization: `Bearer ${token()}` },
  });
  if (res.ok) {
    const data = await res.json();
    isCheckedIn.value = data.is_checked_in;
    if (data.is_checked_in) {
      currentLog.value = {
        id: data.log_id,
        check_in_at: data.check_in_at,
        shift_name: data.shift_name,
        method: 'manual',
      };
    } else {
      currentLog.value = null;
    }
  }
}

async function fetchHistory() {
  historyLoading.value = true;
  try {
    const res = await fetch(`${API}/api/v1/staff/attendance`, {
      headers: { Authorization: `Bearer ${token()}` },
    });
    if (res.ok) history.value = await res.json();
  } finally {
    historyLoading.value = false;
  }
}

async function checkIn() {
  actionLoading.value = true;
  try {
    const res = await fetch(`${API}/api/v1/staff/attendance/check-in`, {
      method: 'POST',
      headers: {
        Authorization: `Bearer ${token()}`,
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({ note: note.value || null }),
    });
    if (res.ok) {
      note.value = '';
      await fetchStatus();
      await fetchHistory();
    } else {
      const err = await res.json();
      toast.error(err.detail || 'Lỗi chấm công vào')
    }
  } finally {
    actionLoading.value = false;
  }
}

async function checkOut() {
  actionLoading.value = true;
  try {
    const res = await fetch(`${API}/api/v1/staff/attendance/check-out`, {
      method: 'POST',
      headers: {
        Authorization: `Bearer ${token()}`,
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({ note: null }),
    });
    if (res.ok) {
      await fetchStatus();
      await fetchHistory();
    } else {
      const err = await res.json();
      toast.error(err.detail || 'Lỗi chấm công ra')
    }
  } finally {
    actionLoading.value = false;
  }
}

// Formatting
function formatTime(iso: string) {
  return new Date(iso).toLocaleTimeString('vi-VN', { hour: '2-digit', minute: '2-digit' });
}

function formatDateShort(iso: string) {
  return new Date(iso).toLocaleDateString('vi-VN', {
    weekday: 'short',
    day: '2-digit',
    month: '2-digit',
  });
}

function calcDuration(inAt: string, outAt: string) {
  const diff = new Date(outAt).getTime() - new Date(inAt).getTime();
  const h = Math.floor(diff / 3600000);
  const m = Math.floor((diff % 3600000) / 60000);
  return `${h}h${m > 0 ? m + 'm' : ''}`;
}

onMounted(async () => {
  await fetchStatus();
  await fetchHistory();
  ticker = setInterval(() => { now.value = new Date(); }, 1000);
});

onUnmounted(() => {
  if (ticker) clearInterval(ticker);
});
</script>
