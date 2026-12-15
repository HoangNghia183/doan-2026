<template>
  <div class="mx-auto max-w-6xl p-6 space-y-6 font-manrope">
    <!-- Header -->
    <div class="flex items-start justify-between flex-wrap gap-4">
      <div>
        <h1 class="text-2xl font-bold text-foreground">Phân tích đa tổ chức</h1>
        <p class="mt-0.5 text-sm text-muted-foreground">So sánh hiệu suất giữa các tổ chức (Admin only)</p>
      </div>
      <div class="flex gap-1 bg-muted p-1 rounded-lg">
        <Button
          v-for="p in periods"
          :key="p.value"
          :variant="selectedPeriod === p.value ? 'secondary' : 'ghost'"
          size="sm"
          @click="selectPeriod(p.value)"
        >
          {{ p.label }}
        </Button>
      </div>
    </div>

    <!-- Access denied -->
    <div v-if="accessDenied" class="flex flex-col items-center py-20 text-center">
      <ShieldOff class="h-12 w-12 text-muted-foreground mb-4" />
      <h3 class="text-xl font-semibold text-foreground mb-2">Không có quyền truy cập</h3>
      <p class="text-muted-foreground">Tính năng này chỉ dành cho Admin.</p>
    </div>

    <!-- Loading -->
    <div v-else-if="loading" class="flex flex-col items-center py-16 gap-3 text-muted-foreground">
      <div class="h-10 w-10 rounded-full border-4 border-border border-t-primary animate-spin" />
      <p class="text-sm">Đang tải dữ liệu phân tích...</p>
    </div>

    <!-- Content -->
    <template v-else-if="data">
      <!-- KPI Grid -->
      <div class="grid grid-cols-2 md:grid-cols-4 gap-4">
        <Card>
          <CardContent class="pt-6">
            <p class="text-xs font-medium text-muted-foreground uppercase tracking-wide">Tổng tổ chức</p>
            <p class="text-3xl font-bold text-foreground mt-1">{{ data.total_orgs }}</p>
          </CardContent>
        </Card>
        <Card>
          <CardContent class="pt-6">
            <p class="text-xs font-medium text-muted-foreground uppercase tracking-wide">Tổng đơn hàng</p>
            <p class="text-3xl font-bold text-foreground mt-1">{{ totalOrders.toLocaleString() }}</p>
          </CardContent>
        </Card>
        <Card>
          <CardContent class="pt-6">
            <p class="text-xs font-medium text-muted-foreground uppercase tracking-wide">Tổng doanh thu</p>
            <p class="text-3xl font-bold text-foreground mt-1">{{ formatRevenue(totalRevenue) }}</p>
            <p class="mt-1 text-xs text-muted-foreground">Đơn đã xác nhận và đã thanh toán</p>
          </CardContent>
        </Card>
        <Card>
          <CardContent class="pt-6">
            <p class="text-xs font-medium text-muted-foreground uppercase tracking-wide">Tổng hội thoại</p>
            <p class="text-3xl font-bold text-foreground mt-1">{{ totalConversations.toLocaleString() }}</p>
          </CardContent>
        </Card>
      </div>

      <!-- Bar Chart -->
      <Card>
        <CardHeader>
          <CardTitle>Doanh thu theo tổ chức ({{ periodLabel }})</CardTitle>
        </CardHeader>
        <CardContent class="space-y-3">
          <div
            v-for="org in sortedOrgs"
            :key="org.org_id || org.org_name"
            class="grid items-center gap-3"
            style="grid-template-columns: 10rem 1fr 6rem"
          >
            <p
              class="text-sm font-medium text-right text-foreground truncate"
              :title="org.org_name"
            >
              {{ truncate(org.org_name, 20) }}
            </p>
            <div class="bg-muted rounded-full h-5 overflow-hidden">
              <div
                class="h-full rounded-full bg-primary transition-colors duration-300"
                :style="{ width: barWidth(org.total_revenue) + '%', opacity: 0.85 }"
                :title="formatRevenue(org.total_revenue)"
              />
            </div>
            <p class="text-sm font-semibold text-primary">{{ formatRevenue(org.total_revenue) }}</p>
          </div>
        </CardContent>
      </Card>

      <!-- Comparison Table -->
      <Card>
        <CardHeader>
          <CardTitle>Bảng so sánh chi tiết</CardTitle>
        </CardHeader>
        <CardContent class="p-0">
          <div class="overflow-x-auto">
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead class="w-12 text-center">#</TableHead>
                  <TableHead>Tổ chức</TableHead>
                  <TableHead class="text-right">Đơn hàng</TableHead>
                  <TableHead class="text-right">Doanh thu</TableHead>
                  <TableHead class="text-right">Sản phẩm</TableHead>
                  <TableHead class="text-right">Nhân viên</TableHead>
                  <TableHead class="text-right">Hội thoại</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                <TableRow
                  v-for="(org, idx) in sortedOrgs"
                  :key="org.org_id || org.org_name"
                  :class="idx === 0 ? 'bg-primary/5 font-semibold' : ''"
                >
                  <TableCell class="text-center">
                    <span
                      class="inline-flex items-center justify-center w-6 h-6 rounded-full text-xs font-bold"
                      :class="rankClass(idx)"
                    >
                      {{ idx + 1 }}
                    </span>
                  </TableCell>
                  <TableCell class="font-medium">{{ org.org_name }}</TableCell>
                  <TableCell class="text-right">{{ org.total_orders.toLocaleString() }}</TableCell>
                  <TableCell class="text-right text-primary font-semibold">
                    {{ formatRevenue(org.total_revenue) }}
                  </TableCell>
                  <TableCell class="text-right">{{ org.total_products.toLocaleString() }}</TableCell>
                  <TableCell class="text-right">{{ org.total_staff.toLocaleString() }}</TableCell>
                  <TableCell class="text-right">{{ org.total_conversations.toLocaleString() }}</TableCell>
                </TableRow>
              </TableBody>
            </Table>
          </div>
          <div class="border-t px-4 py-3 text-right text-xs text-muted-foreground bg-muted/50">
            Kỳ: {{ data.period_start }} → {{ data.period_end }}
          </div>
        </CardContent>
      </Card>
    </template>
  </div>
</template>

<script setup lang="ts">
import {
  computed,
  onMounted,
  ref,
} from 'vue';

import { ShieldOff } from 'lucide-vue-next';
import { toast } from 'vue-sonner';

import { Button } from '@/components/ui/button';
import {
  Card,
  CardContent,
  CardHeader,
  CardTitle,
} from '@/components/ui/card';
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from '@/components/ui/table';
import apiClient from '@/services/api';

interface OrgKPI {
  org_id?: string;
  org_name: string;
  total_orders: number;
  total_revenue: number;
  total_products: number;
  total_staff: number;
  total_conversations: number;
}

interface AnalyticsData {
  period: string;
  period_start: string;
  period_end: string;
  organizations: OrgKPI[];
  total_orgs: number;
}

const loading = ref(false);
const accessDenied = ref(false);
const data = ref<AnalyticsData | null>(null);
const selectedPeriod = ref<'7d' | '30d' | '90d'>('30d');

const periods = [
  { value: '7d', label: '7 ngày' },
  { value: '30d', label: '30 ngày' },
  { value: '90d', label: '90 ngày' },
];

const periodLabel = computed(() => periods.find((p) => p.value === selectedPeriod.value)?.label ?? '');
const sortedOrgs = computed(() => data.value?.organizations ?? []);
const totalOrders = computed(() => sortedOrgs.value.reduce((s, o) => s + o.total_orders, 0));
const totalRevenue = computed(() => sortedOrgs.value.reduce((s, o) => s + o.total_revenue, 0));
const totalConversations = computed(() => sortedOrgs.value.reduce((s, o) => s + o.total_conversations, 0));
const maxRevenue = computed(() => Math.max(...sortedOrgs.value.map((o) => o.total_revenue), 1));

const barWidth = (rev: number): number => Math.max(2, Math.round((rev / maxRevenue.value) * 100));

const rankClass = (idx: number): string => {
  if (idx === 0) return 'bg-amber-100 text-amber-700';
  if (idx === 1) return 'bg-slate-100 text-slate-600';
  if (idx === 2) return 'bg-orange-100 text-orange-600';
  return 'bg-muted text-muted-foreground';
};

const formatRevenue = (n: number): string => {
  if (n >= 1_000_000_000) return `${(n / 1_000_000_000).toFixed(1)}B`;
  if (n >= 1_000_000) return `${(n / 1_000_000).toFixed(1)}M`;
  if (n >= 1_000) return `${(n / 1_000).toFixed(0)}K`;
  return n.toLocaleString();
};

const truncate = (s: string, n: number): string => (s.length > n ? s.slice(0, n) + '…' : s);

const loadData = async () => {
  loading.value = true;
  accessDenied.value = false;
  try {
    const res = await apiClient.get(`/superadmin/analytics/orgs?period=${selectedPeriod.value}`);
    data.value = res.data;
  } catch (err: any) {
    if (err?.response?.status === 403) {
      accessDenied.value = true;
    } else {
      toast.error('Không thể tải dữ liệu phân tích multi-org');
    }
  } finally {
    loading.value = false;
  }
};

const selectPeriod = (p: string) => {
  selectedPeriod.value = p as '7d' | '30d' | '90d';
  loadData();
};

onMounted(() => loadData());
</script>
