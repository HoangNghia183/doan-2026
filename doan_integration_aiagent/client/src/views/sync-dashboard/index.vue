<script setup lang="ts">
import {
  computed,
  onMounted,
  ref,
} from 'vue';

import {
  AlertTriangle,
  CheckCircle2,
  RefreshCw,
  XCircle,
} from 'lucide-vue-next';

import {
  Alert,
  AlertDescription,
} from '@/components/ui/alert';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from '@/components/ui/card';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select';
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from '@/components/ui/table';
import { useAuth } from '@/composables/useAuth';
import apiClient from '@/services/api';

const { isAdmin } = useAuth();

// ─── State ───────────────────────────────────────────────────────────────────

interface OrgSyncRow {
  org_id: string;
  org_name: string;
  org_slug: string;
  sync_configured: boolean;
  last_sync_at: string | null;
  last_sync_status: string | null;
  last_sync_result: { created: number; updated: number; errors: number } | null;
  consecutive_failures: number;
  sync_failed: boolean;
  schedule_enabled: boolean;
  total_syncs_in_window: number;
  errors_in_window: number;
  error_rate_pct: number;
}

const rows = ref<OrgSyncRow[]>([]);
const loading = ref(false);
const days = ref('7');

// ─── Computed ─────────────────────────────────────────────────────────────────

const failedOrgs = computed(() => rows.value.filter((r) => r.sync_failed));
const healthyOrgs = computed(() => rows.value.filter((r) => !r.sync_failed && r.sync_configured));
const unconfiguredOrgs = computed(() => rows.value.filter((r) => !r.sync_configured));

// ─── Actions ──────────────────────────────────────────────────────────────────

async function loadStats() {
  loading.value = true;
  try {
    const { data } = await apiClient.get('/product-sync/all-org-stats', {
      params: { days: days.value },
    });
    rows.value = data.organizations || [];
  } catch (e) {
    console.error('Failed to load all-org sync stats:', e);
  } finally {
    loading.value = false;
  }
}

async function resetFailure(orgId: string) {
  try {
    // Must set x-organization-id header for the endpoint
    await apiClient.post('/product-sync/reset-failure', {}, {
      headers: { 'x-organization-id': orgId },
    });
    await loadStats();
  } catch (e) {
    console.error('Failed to reset failure for org', orgId, e);
  }
}

function formatDate(iso: string | null) {
  if (!iso) return '—';
  try {
    return new Date(iso).toLocaleString('vi-VN', { dateStyle: 'short', timeStyle: 'short' });
  } catch {
    return iso;
  }
}

function timeAgo(iso: string | null): string {
  if (!iso) return ''
  const diff = Math.floor((Date.now() - new Date(iso).getTime()) / 1000)
  if (diff < 60) return `${diff}s trước`
  if (diff < 3600) return `${Math.floor(diff / 60)}m trước`
  if (diff < 86400) return `${Math.floor(diff / 3600)}h trước`
  return `${Math.floor(diff / 86400)}d trước`
}

onMounted(loadStats);
</script>

<template>
  <div class="h-full flex flex-col overflow-hidden bg-background font-manrope">
    <!-- Header -->
    <div class="shrink-0 border-b border-border bg-card px-6 py-5">
      <div class="flex items-center justify-between">
        <div>
          <h1 class="text-2xl font-bold text-foreground">Theo dõi đồng bộ</h1>
          <p class="mt-0.5 text-sm text-muted-foreground">Tổng quan trạng thái đồng bộ sản phẩm của tất cả tổ chức</p>
        </div>
        <div class="flex items-center gap-3">
          <Select v-model="days" @update:model-value="loadStats">
            <SelectTrigger class="w-32">
              <SelectValue />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value="3">3 ngày</SelectItem>
              <SelectItem value="7">7 ngày</SelectItem>
              <SelectItem value="14">14 ngày</SelectItem>
              <SelectItem value="30">30 ngày</SelectItem>
            </SelectContent>
          </Select>
          <Button variant="outline" size="sm" @click="loadStats" :disabled="loading">
            <RefreshCw class="h-4 w-4 mr-1.5" :class="loading && 'animate-spin'" />
            Làm mới
          </Button>
        </div>
      </div>
    </div>

    <!-- Not admin guard -->
    <div v-if="!isAdmin" class="p-6">
      <Alert variant="destructive">
        <AlertTriangle class="h-4 w-4" />
        <AlertDescription>Trang này chỉ dành cho quản trị viên.</AlertDescription>
      </Alert>
    </div>

    <div v-else class="flex-1 min-h-0 overflow-auto p-6 space-y-6 max-w-7xl mx-auto">
      <!-- Summary cards -->
      <div class="grid grid-cols-2 sm:grid-cols-4 gap-4">
        <Card>
          <CardContent class="pt-4">
            <p class="text-3xl font-bold">{{ rows.length }}</p>
            <p class="text-sm text-muted-foreground">Tổng tổ chức</p>
          </CardContent>
        </Card>
        <Card>
          <CardContent class="pt-4">
            <p class="text-3xl font-bold text-green-600">{{ healthyOrgs.length }}</p>
            <p class="text-sm text-muted-foreground">Bình thường</p>
          </CardContent>
        </Card>
        <Card>
          <CardContent class="pt-4">
            <p class="text-3xl font-bold text-red-600">{{ failedOrgs.length }}</p>
            <p class="text-sm text-muted-foreground">Đang lỗi</p>
          </CardContent>
        </Card>
        <Card>
          <CardContent class="pt-4">
            <p class="text-3xl font-bold text-muted-foreground">{{ unconfiguredOrgs.length }}</p>
            <p class="text-sm text-muted-foreground">Chưa cấu hình</p>
          </CardContent>
        </Card>
      </div>

      <!-- Failed orgs alert -->
      <Alert v-if="failedOrgs.length" variant="destructive">
        <AlertTriangle class="h-4 w-4" />
        <AlertDescription>
          <strong>{{ failedOrgs.length }}</strong> tổ chức đang ở trạng thái sync_failed:
          {{ failedOrgs.map((o) => o.org_name).join(', ') }}.
          Nhấn nút Reset trong bảng bên dưới để kích hoạt lại.
        </AlertDescription>
      </Alert>

      <!-- Main table -->
      <Card>
        <CardHeader>
          <CardTitle>Tất cả tổ chức</CardTitle>
          <CardDescription>Dữ liệu trong {{ days }} ngày gần nhất</CardDescription>
        </CardHeader>
        <CardContent>
          <div v-if="loading" class="flex justify-center py-10">
            <RefreshCw class="h-6 w-6 animate-spin text-muted-foreground" />
          </div>

          <div v-else class="overflow-auto max-h-[60vh]">
            <Table>
              <TableHeader class="sticky top-0 z-10 bg-card">
                <TableRow>
                  <TableHead>Tổ chức</TableHead>
                  <TableHead>Trạng thái</TableHead>
                  <TableHead>Đồng bộ cuối</TableHead>
                  <TableHead class="text-center">Lần DBS</TableHead>
                  <TableHead class="text-center">Lỗi</TableHead>
                  <TableHead class="text-center">Tỉ lệ lỗi</TableHead>
                  <TableHead>Hành động</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                <TableRow
                  v-for="row in rows"
                  :key="row.org_id"
                  :class="row.sync_failed ? 'bg-red-50/50 dark:bg-red-900/10' : ''"
                >
                  <TableCell>
                    <div class="font-medium">{{ row.org_name }}</div>
                    <div class="text-xs text-muted-foreground">{{ row.org_slug }}</div>
                  </TableCell>
                  <TableCell>
                    <div class="flex items-center gap-1.5">
                      <template v-if="!row.sync_configured">
                        <Badge variant="outline" class="text-xs">Chưa cấu hình</Badge>
                      </template>
                      <template v-else-if="row.sync_failed">
                        <XCircle class="h-4 w-4 text-red-500 shrink-0" />
                        <Badge variant="destructive" class="text-xs">
                          Lỗi ({{ row.consecutive_failures }}x)
                        </Badge>
                      </template>
                      <template v-else-if="row.last_sync_status === 'success'">
                        <CheckCircle2 class="h-4 w-4 text-green-500 shrink-0" />
                        <Badge variant="secondary" class="text-xs text-green-700">OK</Badge>
                      </template>
                      <template v-else-if="row.last_sync_status === 'error'">
                        <XCircle class="h-4 w-4 text-red-500 shrink-0" />
                        <Badge variant="destructive" class="text-xs">Lỗi</Badge>
                      </template>
                      <template v-else>
                        <Badge variant="outline" class="text-xs">Chưa chạy</Badge>
                      </template>
                      <Badge v-if="row.schedule_enabled" variant="secondary" class="text-xs">
                        ⏱ Tự động
                      </Badge>
                    </div>
                  </TableCell>
                  <TableCell class="text-muted-foreground whitespace-nowrap">
                    <div>{{ formatDate(row.last_sync_at) }}</div>
                    <div v-if="row.last_sync_at" class="text-xs text-muted-foreground/60">{{ timeAgo(row.last_sync_at) }}</div>
                    <div v-if="row.last_sync_result" class="flex gap-1 mt-0.5 flex-wrap">
                      <span class="text-xs text-green-600">+{{ row.last_sync_result.created }}</span>
                      <span class="text-xs text-blue-600">↑{{ row.last_sync_result.updated }}</span>
                      <span v-if="row.last_sync_result.errors > 0" class="text-xs text-red-600">
                        ✕{{ row.last_sync_result.errors }}
                      </span>
                    </div>
                  </TableCell>
                  <TableCell class="text-center">{{ row.total_syncs_in_window }}</TableCell>
                  <TableCell class="text-center">
                    <span :class="row.errors_in_window > 0 ? 'text-red-600 font-medium' : 'text-muted-foreground'">
                      {{ row.errors_in_window }}
                    </span>
                  </TableCell>
                  <TableCell class="min-w-[100px]">
                    <div class="flex items-center gap-2">
                      <div class="flex-1 h-2 rounded-full bg-muted overflow-hidden">
                        <div
                          class="h-full rounded-full transition-colors"
                          :class="row.error_rate_pct > 20 ? 'bg-red-500' : row.error_rate_pct > 5 ? 'bg-yellow-500' : 'bg-green-500'"
                          :style="{ width: `${Math.min(row.error_rate_pct, 100)}%` }"
                        />
                      </div>
                      <span class="text-xs min-w-[36px] text-right"
                        :class="row.error_rate_pct > 20 ? 'text-red-600 font-medium' : row.error_rate_pct > 5 ? 'text-yellow-600' : 'text-green-600'"
                      >
                        {{ row.error_rate_pct }}%
                      </span>
                    </div>
                  </TableCell>
                  <TableCell>
                    <Button
                      v-if="row.sync_failed"
                      size="sm"
                      variant="outline"
                      class="text-xs"
                      @click="resetFailure(row.org_id)"
                    >
                      Reset
                    </Button>
                  </TableCell>
                </TableRow>
                <TableRow v-if="rows.length === 0">
                  <TableCell colspan="7" class="py-10 text-center text-muted-foreground">
                    Không có dữ liệu
                  </TableCell>
                </TableRow>
              </TableBody>
            </Table>
          </div>
        </CardContent>
      </Card>
    </div>
  </div>
</template>
