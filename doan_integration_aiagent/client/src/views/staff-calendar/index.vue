<template>
  <div class="flex flex-col h-full bg-background font-manrope">
    <!-- Header -->
    <div class="flex items-center justify-between px-6 py-5 border-b border-border bg-card">
      <div>
        <h1 class="text-2xl font-bold text-foreground">Lịch nhân viên</h1>
        <p class="text-sm text-muted-foreground mt-0.5">Quản lý và xem lịch làm việc</p>
      </div>
      <div class="flex items-center gap-3">
        <!-- View Toggle -->
        <div class="flex rounded-lg border bg-muted p-1">
          <button
            :class="[
              'px-3 py-1.5 text-sm font-medium rounded-md transition-colors',
              viewMode === 'week' ? 'bg-background shadow-sm' : 'hover:bg-background/50',
            ]"
            @click="viewMode = 'week'"
          >
            Tuần
          </button>
          <button
            :class="[
              'px-3 py-1.5 text-sm font-medium rounded-md transition-colors',
              viewMode === 'month' ? 'bg-background shadow-sm' : 'hover:bg-background/50',
            ]"
            @click="viewMode = 'month'"
          >
            Tháng
          </button>
        </div>

        <!-- Staff Filter (Admin only) -->
        <Select v-if="isAdmin" v-model="selectedStaffId">
          <SelectTrigger class="w-48">
            <SelectValue placeholder="Tất cả nhân viên" />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value="all">Tất cả nhân viên</SelectItem>
            <SelectItem v-for="staff in staffList" :key="staff.id" :value="staff.id">
              {{ staff.name }}
            </SelectItem>
          </SelectContent>
        </Select>

        <!-- Export Dropdown -->
        <DropdownMenu>
          <DropdownMenuTrigger asChild>
            <Button variant="outline" size="icon">
              <Download class="h-4 w-4" />
            </Button>
          </DropdownMenuTrigger>
          <DropdownMenuContent>
            <DropdownMenuItem @click="exportToPDF">
              <FileText class="mr-2 h-4 w-4" />
              Xuất PDF
            </DropdownMenuItem>
            <DropdownMenuItem @click="exportToExcel">
              <FileSpreadsheet class="mr-2 h-4 w-4" />
              Xuất Excel
            </DropdownMenuItem>
          </DropdownMenuContent>
        </DropdownMenu>
      </div>
    </div>

    <!-- Navigation -->
    <div class="flex items-center justify-between p-4 border-b">
      <div class="flex items-center gap-2">
        <Button variant="outline" size="icon" @click="navigatePrev">
          <ChevronLeft class="h-4 w-4" />
        </Button>
        <Button variant="outline" size="icon" @click="navigateNext">
          <ChevronRight class="h-4 w-4" />
        </Button>
        <Button variant="outline" @click="goToToday">Hôm nay</Button>
      </div>
      <h2 class="text-lg font-semibold">{{ currentPeriodLabel }}</h2>
      <div class="w-32"></div>
    </div>

    <!-- Loading State -->
    <div v-if="loading" class="flex-1 flex items-center justify-center">
      <div
        class="animate-spin h-8 w-8 border-4 border-primary border-t-transparent rounded-full"
      ></div>
    </div>

    <!-- Calendar Grid -->
    <div v-else ref="calendarRef" class="flex-1 overflow-auto p-4">
      <!-- Week View -->
      <div v-if="viewMode === 'week'" class="h-full">
        <CalendarWeekView
          :current-date="currentDate"
          :schedules="filteredSchedules"
          :is-admin="isAdmin"
          @edit="openEditModal"
          @delete="handleDelete"
          @drop="handleDrop"
        />
      </div>

      <!-- Month View -->
      <div v-else class="h-full">
        <CalendarMonthView
          :current-date="currentDate"
          :schedules="filteredSchedules"
          :is-admin="isAdmin"
          @edit="openEditModal"
          @delete="handleDelete"
          @drop="handleDrop"
        />
      </div>
    </div>

    <!-- Edit Modal -->
    <Dialog v-model:open="showEditModal">
      <DialogContent class="sm:max-w-md">
        <DialogHeader>
          <DialogTitle>Chỉnh sửa ca làm việc</DialogTitle>
          <DialogDescription>
            {{ editingSchedule?.user_name }} - {{ getDayName(editingSchedule?.day_of_week ?? 0) }}
          </DialogDescription>
        </DialogHeader>

        <form @submit.prevent="saveEdit" class="space-y-4">
          <div class="space-y-2">
            <Label for="day_of_week">Ngày trong tuần</Label>
            <Select v-model="editForm.day_of_week">
              <SelectTrigger>
                <SelectValue />
              </SelectTrigger>
              <SelectContent>
                <SelectItem v-for="day in weekDays" :key="day.value" :value="String(day.value)">
                  {{ day.label }}
                </SelectItem>
              </SelectContent>
            </Select>
          </div>

          <div class="grid grid-cols-2 gap-4">
            <div class="space-y-2">
              <Label for="start_time">Giờ bắt đầu</Label>
              <Input id="start_time" v-model="editForm.start_time" type="time" required />
            </div>
            <div class="space-y-2">
              <Label for="end_time">Giờ kết thúc</Label>
              <Input id="end_time" v-model="editForm.end_time" type="time" required />
            </div>
          </div>

          <DialogFooter class="gap-2 sm:gap-0">
            <Button type="button" variant="outline" @click="showEditModal = false">Hủy</Button>
            <Button type="submit" :disabled="saving">
              <span
                v-if="saving"
                class="mr-2 h-4 w-4 animate-spin border-2 border-current border-t-transparent rounded-full"
              ></span>
              Lưu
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
  ChevronLeft,
  ChevronRight,
  Download,
  FileSpreadsheet,
  FileText,
} from 'lucide-vue-next';
import { toast } from 'vue-sonner';

import CalendarMonthView from '@/components/calendar/CalendarMonthView.vue';
import CalendarWeekView from '@/components/calendar/CalendarWeekView.vue';
import { Button } from '@/components/ui/button';
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog';
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuTrigger,
} from '@/components/ui/dropdown-menu';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select';
import { useAuth } from '@/composables/useAuth';
import { confirmDialog } from '@/lib/confirm-dialog';
import apiClient from '@/services/api';

interface ScheduleWithUser {
  id: string;
  user_id: string;
  user_name: string;
  user_email: string;
  day_of_week: number;
  start_time: string;
  end_time: string;
  is_active: boolean;
}

interface StaffInfo {
  id: string;
  name: string;
}

const { isTenantAdmin: isAdmin } = useAuth();

const weekDays = [
  { value: 0, label: 'Chủ nhật' },
  { value: 1, label: 'Thứ hai' },
  { value: 2, label: 'Thứ ba' },
  { value: 3, label: 'Thứ tư' },
  { value: 4, label: 'Thứ năm' },
  { value: 5, label: 'Thứ sáu' },
  { value: 6, label: 'Thứ bảy' },
];

const loading = ref(true);
const saving = ref(false);
const viewMode = ref<'week' | 'month'>('week');
const currentDate = ref(new Date());
const schedules = ref<ScheduleWithUser[]>([]);
const staffList = ref<StaffInfo[]>([]);
const selectedStaffId = ref('all');
const calendarRef = ref<HTMLElement | null>(null);

// Edit modal
const showEditModal = ref(false);
const editingSchedule = ref<ScheduleWithUser | null>(null);
const editForm = ref({
  day_of_week: '1',
  start_time: '08:00',
  end_time: '17:00',
});

const getDayName = (dayIndex: number): string => {
  return weekDays.find((d) => d.value === dayIndex)?.label || '';
};

const currentPeriodLabel = computed(() => {
  const d = currentDate.value;
  const monthNames = [
    'Tháng 1',
    'Tháng 2',
    'Tháng 3',
    'Tháng 4',
    'Tháng 5',
    'Tháng 6',
    'Tháng 7',
    'Tháng 8',
    'Tháng 9',
    'Tháng 10',
    'Tháng 11',
    'Tháng 12',
  ];

  if (viewMode.value === 'month') {
    return `${monthNames[d.getMonth()]} ${d.getFullYear()}`;
  } else {
    // Week view: show week range
    const startOfWeek = new Date(d);
    const day = startOfWeek.getDay();
    startOfWeek.setDate(startOfWeek.getDate() - day);
    const endOfWeek = new Date(startOfWeek);
    endOfWeek.setDate(endOfWeek.getDate() + 6);

    return `${startOfWeek.getDate()}/${startOfWeek.getMonth() + 1} - ${endOfWeek.getDate()}/${endOfWeek.getMonth() + 1}/${endOfWeek.getFullYear()}`;
  }
});

const filteredSchedules = computed(() => {
  if (selectedStaffId.value === 'all') {
    return schedules.value;
  }
  return schedules.value.filter((s) => s.user_id === selectedStaffId.value);
});

const loadSchedules = async () => {
  loading.value = true;
  try {
    const response = await apiClient.get('/schedules/all');
    schedules.value = response.data.schedules || [];

    // Extract unique staff
    const staffMap = new Map<string, StaffInfo>();
    for (const s of schedules.value) {
      if (!staffMap.has(s.user_id)) {
        staffMap.set(s.user_id, { id: s.user_id, name: s.user_name });
      }
    }
    staffList.value = Array.from(staffMap.values());
  } catch (error) {
    console.error('Failed to load schedules:', error);
    toast.error('Không thể tải lịch làm việc');
  } finally {
    loading.value = false;
  }
};

const navigatePrev = () => {
  const d = new Date(currentDate.value);
  if (viewMode.value === 'week') {
    d.setDate(d.getDate() - 7);
  } else {
    d.setMonth(d.getMonth() - 1);
  }
  currentDate.value = d;
};

const navigateNext = () => {
  const d = new Date(currentDate.value);
  if (viewMode.value === 'week') {
    d.setDate(d.getDate() + 7);
  } else {
    d.setMonth(d.getMonth() + 1);
  }
  currentDate.value = d;
};

const goToToday = () => {
  currentDate.value = new Date();
};

const openEditModal = (schedule: ScheduleWithUser) => {
  editingSchedule.value = schedule;
  editForm.value = {
    day_of_week: String(schedule.day_of_week),
    start_time: schedule.start_time,
    end_time: schedule.end_time,
  };
  showEditModal.value = true;
};

const saveEdit = async () => {
  if (!editingSchedule.value) return;

  if (editForm.value.start_time >= editForm.value.end_time) {
    toast.error('Giờ kết thúc phải sau giờ bắt đầu');
    return;
  }

  saving.value = true;
  try {
    await apiClient.put(`/schedules/${editingSchedule.value.id}`, {
      day_of_week: parseInt(editForm.value.day_of_week),
      start_time: editForm.value.start_time,
      end_time: editForm.value.end_time,
    });

    toast.success('Đã cập nhật ca làm việc');
    showEditModal.value = false;
    await loadSchedules();
  } catch (error: unknown) {
    const err = error as { response?: { data?: { detail?: string } } };
    toast.error(err.response?.data?.detail || 'Lỗi khi cập nhật');
  } finally {
    saving.value = false;
  }
};

const handleDelete = async (schedule: ScheduleWithUser) => {
  const confirmed = await confirmDialog({
    title: 'Xóa ca làm việc',
    message: `Xóa ca làm việc của ${schedule.user_name}?`,
    confirmText: 'Xóa',
    destructive: true,
  })
  if (!confirmed) return;

  try {
    const endpoint = isAdmin.value
      ? `/schedules/admin/${schedule.id}`
      : `/schedules/${schedule.id}`;
    await apiClient.delete(endpoint);
    toast.success('Đã xóa ca làm việc');
    await loadSchedules();
  } catch {
    toast.error('Không thể xóa ca làm việc');
  }
};

const handleDrop = async (scheduleId: string, newDayOfWeek: number) => {
  try {
    await apiClient.put(`/schedules/${scheduleId}`, {
      day_of_week: newDayOfWeek,
    });
    toast.success('Đã cập nhật lịch');
    await loadSchedules();
  } catch {
    toast.error('Không thể cập nhật lịch');
  }
};

const exportToPDF = async () => {
  try {
    const html2canvas = (await import('html2canvas')).default;
    const jsPDF = (await import('jspdf')).default;

    if (!calendarRef.value) return;

    const canvas = await html2canvas(calendarRef.value);
    const imgData = canvas.toDataURL('image/png');
    const pdf = new jsPDF('l', 'mm', 'a4');
    const imgProps = pdf.getImageProperties(imgData);
    const pdfWidth = pdf.internal.pageSize.getWidth();
    const pdfHeight = (imgProps.height * pdfWidth) / imgProps.width;

    pdf.addImage(imgData, 'PNG', 0, 0, pdfWidth, pdfHeight);
    pdf.save('staff-calendar.pdf');
    toast.success('Đã xuất PDF');
  } catch {
    toast.error('Lỗi khi xuất PDF');
  }
};

const exportToExcel = async () => {
  try {
    const XLSX = await import('xlsx');

    const data = filteredSchedules.value.map((s) => ({
      'Nhân viên': s.user_name,
      Email: s.user_email,
      Ngày: getDayName(s.day_of_week),
      'Bắt đầu': s.start_time,
      'Kết thúc': s.end_time,
    }));

    const ws = XLSX.utils.json_to_sheet(data);
    const wb = XLSX.utils.book_new();
    XLSX.utils.book_append_sheet(wb, ws, 'Lịch nhân viên');
    XLSX.writeFile(wb, 'staff-calendar.xlsx');
    toast.success('Đã xuất Excel');
  } catch {
    toast.error('Lỗi khi xuất Excel');
  }
};

onMounted(() => {
  loadSchedules();
});
</script>
