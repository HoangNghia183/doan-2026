<template>
  <SettingsLayout title="Ngày lễ">
    <div class="space-y-6">
      <!-- Header Card -->
      <Card>
        <CardHeader class="pb-4">
          <div class="flex items-center justify-between">
            <div>
              <CardTitle class="text-lg">Danh sách ngày lễ</CardTitle>
              <CardDescription>Nhân viên sẽ không được phân công vào các ngày này</CardDescription>
            </div>
            <div class="flex gap-2">
              <Button variant="outline" @click="syncHolidays" :disabled="syncing">
                <RefreshCw class="mr-2 h-4 w-4" :class="{ 'animate-spin': syncing }" />
                Đồng bộ Việt Nam
              </Button>
              <Button @click="openHolidayModal()">
                <Plus class="mr-2 h-4 w-4" />
                Thêm ngày lễ
              </Button>
            </div>
          </div>
        </CardHeader>
        <CardContent>
          <!-- Loading State -->
          <div v-if="loading" class="py-8 text-center text-muted-foreground">
            <div
              class="animate-spin mx-auto h-8 w-8 border-4 border-primary border-t-transparent rounded-full mb-4"
            ></div>
            Đang tải...
          </div>

          <!-- Empty State -->
          <div
            v-else-if="holidays.length === 0"
            class="rounded-lg border-2 border-dashed border-muted py-12 text-center"
          >
            <CalendarOff class="mx-auto h-12 w-12 text-muted-foreground" />
            <p class="mt-4 text-muted-foreground">Chưa có ngày lễ nào</p>
            <div class="mt-4 flex justify-center gap-2">
              <Button variant="outline" @click="syncHolidays" :disabled="syncing">
                Đồng bộ từ Nager.Date
              </Button>
              <Button variant="link" @click="openHolidayModal()"> Thêm thủ công </Button>
            </div>
          </div>

          <!-- Holiday List -->
          <div v-else class="space-y-3">
            <!-- Year Filter -->
            <div class="flex items-center gap-4 pb-4">
              <Label>Năm:</Label>
              <Select v-model="selectedYear" @update:modelValue="loadHolidays">
                <SelectTrigger class="w-32">
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem v-for="year in years" :key="year" :value="String(year)">
                    {{ year }}
                  </SelectItem>
                </SelectContent>
              </Select>
            </div>

            <!-- Holiday Table -->
            <div class="overflow-x-auto">
              <table class="w-full text-sm">
                <thead>
                  <tr class="border-b">
                    <th class="py-3 text-left font-medium">Ngày</th>
                    <th class="py-3 text-left font-medium">Tên ngày lễ</th>
                    <th class="py-3 text-left font-medium">Nguồn</th>
                    <th class="py-3 text-left font-medium">Trạng thái</th>
                    <th class="py-3 text-right font-medium">Thao tác</th>
                  </tr>
                </thead>
                <tbody>
                  <tr
                    v-for="holiday in holidays"
                    :key="holiday.id"
                    class="border-b hover:bg-muted/50 transition-colors"
                  >
                    <td class="py-3">
                      <CalendarDays class="inline h-4 w-4 mr-2 text-muted-foreground" />
                      {{ formatDate(holiday.date) }}
                    </td>
                    <td class="py-3 font-medium">{{ holiday.name }}</td>
                    <td class="py-3">
                      <Badge :variant="holiday.source === 'manual' ? 'default' : 'secondary'">
                        {{ holiday.source === 'manual' ? 'Thủ công' : 'Nager.Date' }}
                      </Badge>
                    </td>
                    <td class="py-3">
                      <Badge :variant="holiday.is_active ? 'default' : 'outline'">
                        {{ holiday.is_active ? 'Áp dụng' : 'Tắt' }}
                      </Badge>
                    </td>
                    <td class="py-3 text-right">
                      <Button variant="ghost" size="icon" @click="editHoliday(holiday)">
                        <Pencil class="h-4 w-4" />
                      </Button>
                      <Button
                        variant="ghost"
                        size="icon"
                        class="text-destructive hover:text-destructive"
                        @click="deleteHoliday(holiday.id)"
                      >
                        <Trash2 class="h-4 w-4" />
                      </Button>
                    </td>
                  </tr>
                </tbody>
              </table>
            </div>
          </div>
        </CardContent>
      </Card>
    </div>

    <!-- Add/Edit Holiday Dialog -->
    <Dialog v-model:open="showModal">
      <DialogContent class="sm:max-w-md">
        <DialogHeader>
          <DialogTitle>{{ editingId ? 'Chỉnh sửa ngày lễ' : 'Thêm ngày lễ' }}</DialogTitle>
          <DialogDescription>
            {{ editingId ? 'Cập nhật thông tin ngày lễ' : 'Thêm ngày nghỉ lễ mới' }}
          </DialogDescription>
        </DialogHeader>

        <form @submit.prevent="saveHoliday" class="space-y-4">
          <!-- Date -->
          <div class="space-y-2">
            <Label for="date">Ngày</Label>
            <Input
              id="date"
              v-model="holidayForm.date"
              type="date"
              :disabled="!!editingId"
              required
            />
          </div>

          <!-- Name -->
          <div class="space-y-2">
            <Label for="name">Tên ngày lễ</Label>
            <Input id="name" v-model="holidayForm.name" placeholder="VD: Tết Nguyên đán" required />
          </div>

          <!-- Active (only for edit) -->
          <div v-if="editingId" class="flex items-center space-x-2">
            <Checkbox id="is_active" v-model:checked="holidayForm.is_active" />
            <Label for="is_active" class="text-sm font-normal cursor-pointer">
              Áp dụng ngày lễ này
            </Label>
          </div>

          <DialogFooter class="gap-2 sm:gap-0">
            <Button type="button" variant="outline" @click="showModal = false"> Hủy bỏ </Button>
            <Button type="submit" :disabled="saving">
              <span
                v-if="saving"
                class="mr-2 h-4 w-4 animate-spin border-2 border-current border-t-transparent rounded-full"
              ></span>
              {{ editingId ? 'Cập nhật' : 'Thêm mới' }}
            </Button>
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
  CalendarDays,
  CalendarOff,
  Pencil,
  Plus,
  RefreshCw,
  Trash2,
} from 'lucide-vue-next';
import { toast } from 'vue-sonner';

import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/button';
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from '@/components/ui/card';
import { Checkbox } from '@/components/ui/checkbox';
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
import { confirmDialog } from '@/lib/confirm-dialog';
import apiClient from '@/services/api';

import SettingsLayout from '../SettingsLayout.vue';

interface Holiday {
  id: string;
  date: string;
  name: string;
  source: 'manual' | 'nager_api';
  is_active: boolean;
}

const currentYear = new Date().getFullYear();
const years = computed(() => [currentYear - 1, currentYear, currentYear + 1]);

const loading = ref(true);
const saving = ref(false);
const syncing = ref(false);
const holidays = ref<Holiday[]>([]);
const showModal = ref(false);
const editingId = ref<string | null>(null);
const selectedYear = ref(String(currentYear));

const holidayForm = ref({
  date: '',
  name: '',
  is_active: true,
});

const formatDate = (dateStr: string): string => {
  const date = new Date(dateStr);
  return date.toLocaleDateString('vi-VN', {
    weekday: 'short',
    day: '2-digit',
    month: '2-digit',
    year: 'numeric',
  });
};

const loadHolidays = async () => {
  loading.value = true;
  try {
    const response = await apiClient.get('/holidays/', {
      params: { year: parseInt(selectedYear.value) },
    });
    holidays.value = response.data;
  } catch (error) {
    console.error('Failed to load holidays:', error);
    toast.error('Không thể tải danh sách ngày lễ');
  } finally {
    loading.value = false;
  }
};

const syncHolidays = async () => {
  syncing.value = true;
  try {
    const response = await apiClient.post('/holidays/sync', {
      country_code: 'VN',
      year: parseInt(selectedYear.value),
    });
    toast.success(response.data.message);
    await loadHolidays();
  } catch (error: unknown) {
    const err = error as { response?: { data?: { detail?: string } } };
    toast.error(err.response?.data?.detail || 'Lỗi khi đồng bộ ngày lễ');
  } finally {
    syncing.value = false;
  }
};

const openHolidayModal = () => {
  editingId.value = null;
  holidayForm.value = {
    date: '',
    name: '',
    is_active: true,
  };
  showModal.value = true;
};

const editHoliday = (holiday: Holiday) => {
  editingId.value = holiday.id;
  holidayForm.value = {
    date: holiday.date,
    name: holiday.name,
    is_active: holiday.is_active,
  };
  showModal.value = true;
};

const saveHoliday = async () => {
  saving.value = true;
  try {
    if (editingId.value) {
      await apiClient.put(`/holidays/${editingId.value}`, {
        name: holidayForm.value.name,
        is_active: holidayForm.value.is_active,
      });
      toast.success('Đã cập nhật ngày lễ');
    } else {
      await apiClient.post('/holidays/', {
        date: holidayForm.value.date,
        name: holidayForm.value.name,
      });
      toast.success('Đã thêm ngày lễ');
    }
    showModal.value = false;
    await loadHolidays();
  } catch (error: unknown) {
    const err = error as { response?: { data?: { detail?: string } } };
    toast.error(err.response?.data?.detail || 'Lỗi khi lưu ngày lễ');
  } finally {
    saving.value = false;
  }
};

const deleteHoliday = async (id: string) => {
  const confirmed = await confirmDialog({
    title: 'Xóa ngày lễ',
    message: 'Bạn có chắc muốn xóa ngày lễ này?',
    confirmText: 'Xóa',
    destructive: true,
  })
  if (!confirmed) return;

  try {
    await apiClient.delete(`/holidays/${id}`);
    await loadHolidays();
    toast.success('Đã xóa ngày lễ');
  } catch {
    toast.error('Không thể xóa ngày lễ');
  }
};

onMounted(() => {
  loadHolidays();
});
</script>
