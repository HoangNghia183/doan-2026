<template>
  <SettingsLayout
    title="Thống kê nhân viên"
    subtitle="Theo dõi thời gian online và hiệu suất làm việc"
  >
    <div class="space-y-6">
      <!-- Stats Overview -->
      <div class="grid gap-4 md:grid-cols-3">
        <Card>
          <CardContent class="pt-6">
            <div class="flex items-center gap-4">
              <div class="p-3 rounded-full bg-green-100 dark:bg-green-900/30">
                <Users class="h-6 w-6 text-green-600 dark:text-green-400" />
              </div>
              <div>
                <p class="text-sm text-muted-foreground">Đang online</p>
                <p class="text-2xl font-bold">{{ stats.onlineCount }}</p>
              </div>
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardContent class="pt-6">
            <div class="flex items-center gap-4">
              <div class="p-3 rounded-full bg-blue-100 dark:bg-blue-900/30">
                <Clock class="h-6 w-6 text-blue-600 dark:text-blue-400" />
              </div>
              <div>
                <p class="text-sm text-muted-foreground">Tổng giờ online hôm nay</p>
                <p class="text-2xl font-bold">{{ stats.totalHoursToday }}h</p>
              </div>
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardContent class="pt-6">
            <div class="flex items-center gap-4">
              <div class="p-3 rounded-full bg-purple-100 dark:bg-purple-900/30">
                <MessageSquare class="h-6 w-6 text-purple-600 dark:text-purple-400" />
              </div>
              <div>
                <p class="text-sm text-muted-foreground">Hội thoại đang xử lý</p>
                <p class="text-2xl font-bold">{{ stats.activeConversations }}</p>
              </div>
            </div>
          </CardContent>
        </Card>
      </div>

      <!-- Staff List with Status -->
      <Card>
        <CardHeader>
          <div class="flex items-center justify-between">
            <div>
              <CardTitle class="text-lg">Nhân viên</CardTitle>
              <CardDescription>Trạng thái online và thống kê theo ngày</CardDescription>
            </div>
            <Button variant="outline" size="sm" @click="loadData" :disabled="loading">
              <RefreshCw class="mr-2 h-4 w-4" :class="{ 'animate-spin': loading }" />
              Làm mới
            </Button>
          </div>
        </CardHeader>
        <CardContent>
          <!-- Loading -->
          <div v-if="loading" class="py-8 text-center text-muted-foreground">
            <div
              class="animate-spin mx-auto h-8 w-8 border-4 border-primary border-t-transparent rounded-full mb-4"
            ></div>
            Đang tải...
          </div>

          <!-- Staff Table -->
          <div v-else class="overflow-x-auto">
            <table class="w-full text-sm">
              <thead>
                <tr class="border-b">
                  <th class="py-3 text-left font-medium">Nhân viên</th>
                  <th class="py-3 text-left font-medium">Trạng thái</th>
                  <th class="py-3 text-left font-medium">Online hôm nay</th>
                  <th class="py-3 text-left font-medium">Hội thoại</th>
                  <th class="py-3 text-left font-medium">Lần cuối online</th>
                </tr>
              </thead>
              <tbody>
                <tr
                  v-for="staff in staffList"
                  :key="staff.id"
                  class="border-b hover:bg-muted/50 transition-colors"
                >
                  <td class="py-3">
                    <div class="flex items-center gap-3">
                      <Avatar class="h-8 w-8">
                        <AvatarFallback
                          class="text-xs"
                          :class="
                            staff.is_online
                              ? 'bg-green-100 text-green-700 dark:bg-green-900 dark:text-green-300'
                              : 'bg-muted'
                          "
                        >
                          {{ getInitials(staff.full_name || staff.email) }}
                        </AvatarFallback>
                      </Avatar>
                      <div>
                        <p class="font-medium">{{ staff.full_name || 'Chưa có tên' }}</p>
                        <p class="text-xs text-muted-foreground">{{ staff.email }}</p>
                      </div>
                    </div>
                  </td>
                  <td class="py-3">
                    <Badge
                      :variant="staff.is_online ? 'default' : 'secondary'"
                      :class="staff.is_online ? 'bg-green-500 hover:bg-green-500' : ''"
                    >
                      <span
                        v-if="staff.is_online"
                        class="mr-1 h-2 w-2 rounded-full bg-card animate-pulse"
                      ></span>
                      {{ staff.is_online ? 'Online' : 'Offline' }}
                    </Badge>
                  </td>
                  <td class="py-3">
                    <div class="flex items-center gap-2">
                      <Timer class="h-4 w-4 text-muted-foreground" />
                      {{ staff.hours_today?.toFixed(1) || '0.0' }}h
                    </div>
                  </td>
                  <td class="py-3">
                    <Badge variant="outline">
                      {{ staff.active_conversations || 0 }} đang xử lý
                    </Badge>
                  </td>
                  <td class="py-3 text-sm text-muted-foreground">
                    {{ staff.last_online_at ? formatLastOnline(staff.last_online_at) : 'Chưa' }}
                  </td>
                </tr>
              </tbody>
            </table>
          </div>

          <!-- Empty State -->
          <div
            v-if="!loading && staffList.length === 0"
            class="py-12 text-center text-muted-foreground"
          >
            <Users class="mx-auto h-12 w-12 mb-4" />
            <p>Chưa có nhân viên nào</p>
          </div>
        </CardContent>
      </Card>
    </div>
  </SettingsLayout>
</template>

<script setup lang="ts">
import { onMounted, onUnmounted, ref } from 'vue';
import { toast } from 'vue-sonner';
import { Clock, MessageSquare, RefreshCw, Timer, Users } from 'lucide-vue-next';

import { Avatar, AvatarFallback } from '@/components/ui/avatar';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import SettingsLayout from '../SettingsLayout.vue';
import apiClient from '@/services/api';

interface StaffStats {
  id: string;
  email: string;
  full_name: string | null;
  is_online: boolean;
  last_online_at: string | null;
  hours_today: number;
  active_conversations: number;
}

const loading = ref(true);
const staffList = ref<StaffStats[]>([]);
const stats = ref({
  onlineCount: 0,
  totalHoursToday: 0,
  activeConversations: 0,
});

let refreshInterval: ReturnType<typeof setInterval> | null = null;

const getInitials = (name: string): string => {
  return name
    .split(' ')
    .map((n) => n[0])
    .join('')
    .toUpperCase()
    .slice(0, 2);
};

const formatLastOnline = (dateStr: string): string => {
  const date = new Date(dateStr);
  const now = new Date();
  const diffMs = now.getTime() - date.getTime();
  const diffMins = Math.floor(diffMs / 60000);

  if (diffMins < 1) return 'Vừa xong';
  if (diffMins < 60) return `${diffMins} phút trước`;

  const diffHours = Math.floor(diffMins / 60);
  if (diffHours < 24) return `${diffHours} giờ trước`;

  return date.toLocaleDateString('vi-VN', {
    day: '2-digit',
    month: '2-digit',
    hour: '2-digit',
    minute: '2-digit',
  });
};

const loadData = async () => {
  loading.value = true;
  try {
    // Load staff list with stats
    const response = await apiClient.get('/staff/');

    // For each staff, we could also fetch their online stats
    // For now, we use the basic data and enhance it
    staffList.value = response.data.map((staff: StaffStats) => ({
      ...staff,
      hours_today: staff.hours_today || 0,
      active_conversations: staff.active_conversations || 0,
    }));

    // Calculate summary stats
    stats.value = {
      onlineCount: staffList.value.filter((s) => s.is_online).length,
      totalHoursToday: staffList.value.reduce((sum, s) => sum + (s.hours_today || 0), 0),
      activeConversations: staffList.value.reduce(
        (sum, s) => sum + (s.active_conversations || 0),
        0
      ),
    };
  } catch (error) {
    console.error('Failed to load staff stats:', error);
    toast.error('Không thể tải thống kê nhân viên');
  } finally {
    loading.value = false;
  }
};

onMounted(() => {
  loadData();
  // Auto-refresh every 30 seconds
  refreshInterval = setInterval(loadData, 30000);
});

onUnmounted(() => {
  if (refreshInterval) {
    clearInterval(refreshInterval);
  }
});
</script>
