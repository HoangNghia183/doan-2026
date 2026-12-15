<template>
  <SettingsLayout
    :title="isAdmin ? 'Quản lý ca làm việc' : 'Đăng ký ca làm việc'"
    :subtitle="isAdmin ? 'Tạo và quản lý ca làm việc cho tổ chức' : 'Xem và đăng ký ca làm việc'"
  >
    <div class="space-y-6">
      <!-- ── Deadline Banner (Staff) ─────────── -->
      <Card
        v-if="!isAdmin && deadlineInfo?.notification"
        :class="{
          'border-yellow-500/50 bg-yellow-50 dark:bg-yellow-950/20':
            deadlineInfo.is_open && deadlineInfo.days_until_deadline <= 2,
          'border-red-500/50 bg-red-50 dark:bg-red-950/20': !deadlineInfo.is_open,
        }"
      >
        <CardContent class="py-3 flex items-center gap-3 text-sm">
          <AlertTriangle
            v-if="deadlineInfo.is_open"
            class="h-5 w-5 text-yellow-600 shrink-0"
          />
          <XCircle v-else class="h-5 w-5 text-red-600 shrink-0" />
          <span>{{ deadlineInfo.notification }}</span>
        </CardContent>
      </Card>

      <!-- ════════ ADMIN VIEW ════════ -->
      <template v-if="isAdmin">
        <!-- AI Shift Creation -->
        <Card>
          <CardHeader class="pb-4">
            <CardTitle class="text-lg flex items-center gap-2">
              <Sparkles class="h-5 w-5 text-primary" />
              Tạo ca bằng AI
            </CardTitle>
            <CardDescription
              >Mô tả lịch làm bằng ngôn ngữ tự nhiên, AI sẽ tạo ca cho bạn</CardDescription
            >
          </CardHeader>
          <CardContent class="space-y-4">
            <div class="flex gap-2">
              <Input
                v-model="aiInput"
                placeholder='VD: "1 tuần 6 ngày, 2 ca sáng chiều, 3 người/ca"'
                class="flex-1"
                @keyup.enter="parseAiShifts"
              />
              <Button :disabled="aiParsing || !aiInput.trim()" @click="parseAiShifts">
                <Loader2 v-if="aiParsing" class="h-4 w-4 animate-spin mr-2" />
                <Sparkles v-else class="h-4 w-4 mr-2" />
                Tạo
              </Button>
            </div>

            <!-- AI Preview -->
            <div v-if="aiPreviewShifts.length" class="border rounded-lg p-4 space-y-3">
              <div class="flex items-center justify-between">
                <span class="text-sm font-medium">Preview: {{ aiPreviewShifts.length }} ca</span>
                <div class="flex gap-2">
                  <Button variant="outline" size="sm" @click="aiPreviewShifts = []">Hủy</Button>
                  <Button size="sm" @click="batchSaveAiShifts">
                    <Check class="h-4 w-4 mr-1" /> Lưu tất cả
                  </Button>
                </div>
              </div>
              <div class="grid gap-2 max-h-64 overflow-y-auto">
                <div
                  v-for="(s, i) in aiPreviewShifts"
                  :key="i"
                  class="flex items-center gap-3 p-2 bg-muted/50 rounded text-sm"
                >
                  <Badge variant="outline">{{ dayLabel(s.day_of_week) }}</Badge>
                  <span class="font-medium">{{ s.name }}</span>
                  <span class="text-muted-foreground">{{ s.start_time }} - {{ s.end_time }}</span>
                  <span class="text-muted-foreground">{{ s.max_staff }} người</span>
                  <Button
                    variant="ghost"
                    size="sm"
                    class="ml-auto h-6 w-6 p-0"
                    @click="aiPreviewShifts.splice(i, 1)"
                  >
                    <X class="h-3 w-3" />
                  </Button>
                </div>
              </div>
            </div>
          </CardContent>
        </Card>

        <!-- Create New Shift (Manual) -->
        <Card>
          <CardHeader class="pb-4">
            <CardTitle class="text-lg flex items-center gap-2">
              <Plus class="h-5 w-5 text-primary" />
              Tạo ca thủ công
            </CardTitle>
          </CardHeader>
          <CardContent>
            <form class="grid gap-4 sm:grid-cols-2 lg:grid-cols-6" @submit.prevent="createShift">
              <div class="space-y-2">
                <Label>Tên ca</Label>
                <Input v-model="shiftForm.name" placeholder="VD: Ca sáng" required />
              </div>
              <div class="space-y-2">
                <Label>Ngày</Label>
                <Select v-model="shiftForm.day_of_week">
                  <SelectTrigger><SelectValue /></SelectTrigger>
                  <SelectContent>
                    <SelectItem v-for="d in weekDays" :key="d.value" :value="String(d.value)">
                      {{ d.label }}
                    </SelectItem>
                  </SelectContent>
                </Select>
              </div>
              <div class="space-y-2">
                <Label>Bắt đầu</Label>
                <Input v-model="shiftForm.start_time" type="time" required />
              </div>
              <div class="space-y-2">
                <Label>Kết thúc</Label>
                <Input v-model="shiftForm.end_time" type="time" required />
              </div>
              <div class="space-y-2">
                <Label>Số người tối đa</Label>
                <Input v-model.number="shiftForm.max_staff" type="number" min="1" required />
              </div>
              <div class="flex items-end">
                <Button type="submit" :disabled="creatingShift" class="w-full">
                  <Loader2 v-if="creatingShift" class="h-4 w-4 animate-spin mr-2" />
                  Tạo ca
                </Button>
              </div>
            </form>
          </CardContent>
        </Card>

        <!-- Deadline Config -->
        <Card>
          <CardHeader class="pb-4">
            <CardTitle class="text-lg flex items-center gap-2">
              <Clock class="h-5 w-5 text-primary" />
              Cấu hình hạn đăng ký
            </CardTitle>
            <CardDescription>Thiết lập hạn chót để nhân viên đăng ký ca tuần mới</CardDescription>
          </CardHeader>
          <CardContent>
            <div class="flex gap-4 items-end">
              <div class="space-y-2 w-40">
                <Label>Ngày hạn chót</Label>
                <Select v-model="deadlineForm.deadline_day">
                  <SelectTrigger><SelectValue /></SelectTrigger>
                  <SelectContent>
                    <SelectItem v-for="d in weekDays" :key="d.value" :value="String(d.value)">
                      {{ d.label }}
                    </SelectItem>
                  </SelectContent>
                </Select>
              </div>
              <div class="space-y-2 w-32">
                <Label>Giờ hạn chót</Label>
                <Input v-model="deadlineForm.deadline_time" type="time" />
              </div>
              <Button :disabled="savingDeadline" @click="saveDeadlineConfig">
                <Loader2 v-if="savingDeadline" class="h-4 w-4 animate-spin mr-2" />
                Lưu
              </Button>
              <div class="ml-4">
                <Button variant="outline" @click="triggerAutoAssign">
                  <Zap class="h-4 w-4 mr-2" />
                  Tự động xếp ca
                </Button>
              </div>
            </div>
            <p v-if="deadlineInfo?.notification" class="mt-3 text-sm text-muted-foreground">
              {{ deadlineInfo.notification }}
            </p>
          </CardContent>
        </Card>

        <!-- Shift List -->
        <Card>
          <CardHeader class="pb-4">
            <CardTitle class="text-lg flex items-center gap-2">
              <Calendar class="h-5 w-5 text-primary" />
              Danh sách ca làm việc
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div v-if="loading" class="flex justify-center py-8">
              <Loader2 class="h-6 w-6 animate-spin text-muted-foreground" />
            </div>
            <div v-else-if="shifts.length === 0" class="text-center py-8">
              <p class="text-muted-foreground">Chưa có ca làm việc nào</p>
            </div>
            <div v-else class="space-y-3">
              <div v-for="shift in shifts" :key="shift.id" class="border rounded-lg p-4">
                <div class="flex items-center justify-between">
                  <div class="flex items-center gap-3">
                    <Badge variant="outline">{{ dayLabel(shift.day_of_week) }}</Badge>
                    <span class="font-medium">{{ shift.name }}</span>
                    <span class="text-sm text-muted-foreground"
                      >{{ shift.start_time }} - {{ shift.end_time }}</span
                    >
                    <Badge
                      :variant="shift.approved_count >= shift.max_staff ? 'default' : 'secondary'"
                    >
                      {{ shift.approved_count }}/{{ shift.max_staff }} người
                    </Badge>
                  </div>
                  <Button variant="ghost" size="sm" @click="deleteShift(shift.id)">
                    <Trash2 class="h-4 w-4 text-destructive" />
                  </Button>
                </div>
                <!-- Registrations for this shift -->
                <div v-if="shift.registrations?.length" class="mt-3 space-y-1">
                  <div
                    v-for="reg in shift.registrations"
                    :key="reg.id"
                    class="flex items-center gap-2 text-sm pl-4"
                  >
                    <UserIcon class="h-3 w-3" />
                    <span>{{ reg.user_name }}</span>
                    <Badge v-if="reg.auto_assigned" variant="outline" class="text-xs"
                      >Tự động</Badge
                    >
                    <Badge :variant="statusVariant(reg.status)" class="text-xs">
                      {{ statusLabel(reg.status) }}
                    </Badge>
                    <div v-if="reg.status === 'pending'" class="ml-auto flex gap-1">
                      <Button
                        size="sm"
                        variant="ghost"
                        class="h-6 text-xs"
                        @click="approveReg(reg.id)"
                      >
                        <Check class="h-3 w-3 mr-1" /> Duyệt
                      </Button>
                      <Button
                        size="sm"
                        variant="ghost"
                        class="h-6 text-xs text-destructive"
                        @click="rejectReg(reg.id)"
                      >
                        <X class="h-3 w-3 mr-1" /> Từ chối
                      </Button>
                    </div>
                  </div>
                </div>
              </div>
            </div>
          </CardContent>
        </Card>
      </template>

      <!-- ════════ STAFF VIEW ════════ -->
      <template v-else>
        <!-- Available Shifts to Register -->
        <Card>
          <CardHeader class="pb-4">
            <CardTitle class="text-lg flex items-center gap-2">
              <Calendar class="h-5 w-5 text-primary" />
              Ca làm việc có sẵn
            </CardTitle>
            <CardDescription>Chọn ca bạn muốn đăng ký cho tuần tới</CardDescription>
          </CardHeader>
          <CardContent>
            <div v-if="loading" class="flex justify-center py-8">
              <Loader2 class="h-6 w-6 animate-spin text-muted-foreground" />
            </div>
            <div v-else-if="shifts.length === 0" class="text-center py-8 text-muted-foreground">
              Chưa có ca làm việc nào được tạo
            </div>
            <div v-else class="space-y-2">
              <div
                v-for="shift in shifts"
                :key="shift.id"
                class="flex items-center justify-between border rounded-lg p-3"
              >
                <div class="flex items-center gap-3">
                  <Badge variant="outline">{{ dayLabel(shift.day_of_week) }}</Badge>
                  <span class="font-medium">{{ shift.name }}</span>
                  <span class="text-sm text-muted-foreground"
                    >{{ shift.start_time }} - {{ shift.end_time }}</span
                  >
                  <Badge
                    :variant="shift.approved_count >= shift.max_staff ? 'destructive' : 'secondary'"
                  >
                    {{ shift.approved_count }}/{{ shift.max_staff }}
                  </Badge>
                </div>
                <Button
                  v-if="
                    !isRegisteredForShift(shift.id) &&
                    shift.approved_count < shift.max_staff &&
                    deadlineInfo?.is_open !== false
                  "
                  size="sm"
                  @click="registerForShift(shift.id)"
                >
                  Đăng ký
                </Button>
                <Badge v-else-if="isRegisteredForShift(shift.id)" variant="default"
                  >Đã đăng ký</Badge
                >
                <Badge v-else variant="outline" class="text-muted-foreground">Đầy / Hết hạn</Badge>
              </div>
            </div>
          </CardContent>
        </Card>

        <!-- My Registrations -->
        <Card>
          <CardHeader class="pb-4">
            <CardTitle class="text-lg flex items-center gap-2">
              <ClipboardList class="h-5 w-5 text-primary" />
              Ca đã đăng ký
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div v-if="myRegistrations.length === 0" class="text-center py-6 text-muted-foreground">
              Bạn chưa đăng ký ca nào
            </div>
            <div v-else class="space-y-2">
              <div
                v-for="reg in myRegistrations"
                :key="reg.id"
                class="flex items-center justify-between border rounded-lg p-3"
              >
                <div class="flex items-center gap-3">
                  <Badge variant="outline">{{ dayLabel(reg.day_of_week) }}</Badge>
                  <span class="font-medium">{{ reg.shift_name || 'Ca làm việc' }}</span>
                  <span class="text-sm text-muted-foreground"
                    >{{ reg.start_time }} - {{ reg.end_time }}</span
                  >
                  <Badge :variant="statusVariant(reg.status)" class="text-xs">
                    {{ statusLabel(reg.status) }}
                  </Badge>
                  <Badge v-if="reg.auto_assigned" variant="outline" class="text-xs"
                    >Tự động xếp</Badge
                  >
                </div>
                <div class="flex gap-2">
                  <Button
                    v-if="reg.status === 'pending' || reg.status === 'approved'"
                    size="sm"
                    variant="ghost"
                    class="text-xs"
                    @click="cancelRegistration(reg.id)"
                  >
                    <X class="h-3 w-3 mr-1" /> Hủy
                  </Button>
                  <Button
                    v-if="reg.status === 'approved'"
                    size="sm"
                    variant="outline"
                    class="text-xs"
                    @click="openSwapDialog(reg)"
                  >
                    <ArrowLeftRight class="h-3 w-3 mr-1" /> Đổi ca
                  </Button>
                </div>
              </div>
            </div>
          </CardContent>
        </Card>

        <!-- Swap Requests -->
        <Card v-if="mySwaps.length > 0">
          <CardHeader class="pb-4">
            <CardTitle class="text-lg flex items-center gap-2">
              <ArrowLeftRight class="h-5 w-5 text-primary" />
              Yêu cầu đổi ca
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div class="space-y-2">
              <div v-for="swap in mySwaps" :key="swap.id" class="border rounded-lg p-3">
                <div class="flex items-center gap-2 text-sm">
                  <span class="font-medium">{{ swap.requester_name }}</span>
                  <span class="text-muted-foreground"
                    >({{ swap.requester_shift?.shift_name }}
                    {{ swap.requester_shift?.start_time }}-{{
                      swap.requester_shift?.end_time
                    }})</span
                  >
                  <ArrowLeftRight class="h-3 w-3" />
                  <span class="font-medium">{{ swap.target_user_name }}</span>
                  <span class="text-muted-foreground"
                    >({{ swap.target_shift?.shift_name }} {{ swap.target_shift?.start_time }}-{{
                      swap.target_shift?.end_time
                    }})</span
                  >
                  <Badge :variant="statusVariant(swap.status)" class="ml-2">
                    {{ statusLabel(swap.status) }}
                  </Badge>
                </div>
                <div v-if="swap.status === 'pending' && isSwapTarget(swap)" class="mt-2 flex gap-2">
                  <Button size="sm" class="text-xs" @click="respondSwap(swap.id, true)">
                    <Check class="h-3 w-3 mr-1" /> Đồng ý
                  </Button>
                  <Button
                    size="sm"
                    variant="outline"
                    class="text-xs"
                    @click="respondSwap(swap.id, false)"
                  >
                    <X class="h-3 w-3 mr-1" /> Từ chối
                  </Button>
                </div>
              </div>
            </div>
          </CardContent>
        </Card>
      </template>
    </div>

    <!-- Swap Dialog -->
    <Dialog v-model:open="swapDialogOpen">
      <DialogContent>
        <DialogHeader>
          <DialogTitle>Đổi ca làm việc</DialogTitle>
          <DialogDescription> Chọn ca của nhân viên khác trong cùng ngày để đổi </DialogDescription>
        </DialogHeader>
        <div class="space-y-3 py-4">
          <p class="text-sm font-medium">
            Ca của bạn:
            <Badge variant="outline" class="ml-2"
              >{{ swapSource?.shift_name }} {{ swapSource?.start_time }}-{{
                swapSource?.end_time
              }}</Badge
            >
          </p>
          <Label>Chọn ca để đổi (cùng ngày {{ dayLabel(swapSource?.day_of_week || 0) }}):</Label>
          <div v-if="swapTargets.length === 0" class="text-sm text-muted-foreground py-2">
            Không có ca nào khác trong cùng ngày để đổi
          </div>
          <div v-else class="space-y-2 max-h-48 overflow-y-auto">
            <div
              v-for="t in swapTargets"
              :key="t.id"
              class="flex items-center justify-between border rounded p-2 cursor-pointer hover:bg-muted/50"
              :class="{ 'ring-2 ring-primary': selectedSwapTarget === t.id }"
              @click="selectedSwapTarget = t.id"
            >
              <div class="flex items-center gap-2">
                <UserIcon class="h-3 w-3" />
                <span class="text-sm">{{ t.user_name }}</span>
                <span class="text-sm text-muted-foreground"
                  >{{ t.shift_name }} {{ t.start_time }}-{{ t.end_time }}</span
                >
              </div>
            </div>
          </div>
        </div>
        <DialogFooter>
          <Button variant="outline" @click="swapDialogOpen = false">Hủy</Button>
          <Button :disabled="!selectedSwapTarget" @click="submitSwapRequest">
            Gửi yêu cầu đổi ca
          </Button>
        </DialogFooter>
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
  AlertTriangle,
  ArrowLeftRight,
  Calendar,
  Check,
  ClipboardList,
  Clock,
  Loader2,
  Plus,
  Sparkles,
  Trash2,
  User as UserIcon,
  X,
  XCircle,
  Zap,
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
import { useAuth } from '@/composables/useAuth';
import { confirmDialog } from '@/lib/confirm-dialog';
import apiClient from '@/services/api';
import SettingsLayout from '@/views/settings/SettingsLayout.vue';

// ── Types ────────────────────────────────────────────

interface WorkShift {
  id: string;
  name: string;
  day_of_week: number;
  start_time: string;
  end_time: string;
  max_staff: number;
  registration_deadline_day: number;
  registration_deadline_time: string;
  is_active: boolean;
  registered_count: number;
  approved_count: number;
  registrations: Registration[];
}

interface Registration {
  id: string;
  user_id?: string;
  user_name?: string;
  user_email?: string;
  shift_id?: string;
  shift_name?: string;
  day_of_week: number;
  start_time: string;
  end_time: string;
  status: string;
  week_start_date?: string;
  auto_assigned: boolean;
}

interface AiPreviewShift {
  name: string;
  day_of_week: number;
  start_time: string;
  end_time: string;
  max_staff: number;
}

interface DeadlineInfo {
  deadline_day: number;
  deadline_time: string;
  is_open: boolean;
  days_until_deadline: number;
  notification: string | null;
  next_week_start: string;
}

interface SwapItem {
  id: string;
  requester_id: string;
  requester_name: string;
  target_user_id: string;
  target_user_name: string;
  requester_shift: {
    id: string;
    shift_name: string;
    start_time: string;
    end_time: string;
    day_of_week: number;
  };
  target_shift: {
    id: string;
    shift_name: string;
    start_time: string;
    end_time: string;
    day_of_week: number;
  };
  status: string;
  week_start_date?: string;
  created_at?: string;
}

interface SwapTarget {
  id: string;
  user_name: string;
  shift_name: string;
  start_time: string;
  end_time: string;
}

// ── State ────────────────────────────────────────────

const { isTenantAdmin: isAdmin, currentUser } = useAuth();

const loading = ref(true);
const shifts = ref<WorkShift[]>([]);
const myRegistrations = ref<Registration[]>([]);
const deadlineInfo = ref<DeadlineInfo | null>(null);
const mySwaps = ref<SwapItem[]>([]);

// Admin: shift creation
const creatingShift = ref(false);
const shiftForm = ref({
  name: '',
  day_of_week: '1',
  start_time: '08:00',
  end_time: '17:00',
  max_staff: 1,
});

// Admin: AI shift creation
const aiInput = ref('');
const aiParsing = ref(false);
const aiPreviewShifts = ref<AiPreviewShift[]>([]);

// Admin: deadline config
const savingDeadline = ref(false);
const deadlineForm = ref({
  deadline_day: '5',
  deadline_time: '22:00',
});

// Staff: swap dialog
const swapDialogOpen = ref(false);
const swapSource = ref<Registration | null>(null);
const swapTargets = ref<SwapTarget[]>([]);
const selectedSwapTarget = ref<string | null>(null);

// ── Helpers ──────────────────────────────────────────

const weekDays = [
  { value: 0, label: 'Chủ nhật' },
  { value: 1, label: 'Thứ hai' },
  { value: 2, label: 'Thứ ba' },
  { value: 3, label: 'Thứ tư' },
  { value: 4, label: 'Thứ năm' },
  { value: 5, label: 'Thứ sáu' },
  { value: 6, label: 'Thứ bảy' },
];

const dayLabel = (dow: number) => weekDays.find((d) => d.value === dow)?.label || `Ngày ${dow}`;

const statusLabel = (s: string) => {
  const map: Record<string, string> = {
    pending: 'Chờ duyệt',
    approved: 'Đã duyệt',
    rejected: 'Từ chối',
    accepted: 'Đã chấp nhận',
  };
  return map[s] || s;
};

const statusVariant = (s: string) => {
  const map: Record<string, 'default' | 'secondary' | 'destructive' | 'outline'> = {
    pending: 'secondary',
    approved: 'default',
    rejected: 'destructive',
    accepted: 'default',
  };
  return map[s] || 'outline';
};

const isRegisteredForShift = (shiftId: string) =>
  myRegistrations.value.some(
    (r) => r.shift_id === shiftId && (r.status === 'pending' || r.status === 'approved')
  );

const isSwapTarget = (swap: SwapItem) => swap.target_user_id === currentUser.value?.id;

// ── Data Loading ─────────────────────────────────────

async function loadAll() {
  loading.value = true;
  try {
    const [shiftsRes, deadlineRes] = await Promise.all([
      apiClient.get('/schedules/shifts'),
      apiClient.get('/schedules/deadline-status'),
    ]);
    shifts.value = shiftsRes.data.shifts || [];
    deadlineInfo.value = deadlineRes.data;

    // Set deadline form from first shift
    const [firstShift] = shifts.value;
    if (firstShift) {
      deadlineForm.value.deadline_day = String(firstShift.registration_deadline_day);
      deadlineForm.value.deadline_time = firstShift.registration_deadline_time;
    }

    if (!isAdmin.value) {
      const [regsRes, swapsRes] = await Promise.all([
        apiClient.get('/schedules/my-registrations'),
        apiClient.get('/schedules/swap/my-requests'),
      ]);
      myRegistrations.value = regsRes.data.registrations || [];
      mySwaps.value = swapsRes.data.swaps || [];
    }
  } catch (e: any) {
    toast.error(e.response?.data?.detail || 'Không thể tải dữ liệu');
  } finally {
    loading.value = false;
  }
}

onMounted(loadAll);

// ── Admin: AI Shift Creation ─────────────────────────

async function parseAiShifts() {
  if (!aiInput.value.trim()) return;
  aiParsing.value = true;
  try {
    const res = await apiClient.post('/schedules/shifts/parse-ai', { text: aiInput.value });
    aiPreviewShifts.value = res.data.shifts || [];
    toast.success(res.data.message);
  } catch (e: any) {
    toast.error(e.response?.data?.detail || 'AI không thể xử lý');
  } finally {
    aiParsing.value = false;
  }
}

async function batchSaveAiShifts() {
  try {
    const res = await apiClient.post('/schedules/shifts/batch', aiPreviewShifts.value);
    toast.success(`Đã tạo ${res.data.count} ca làm việc`);
    aiPreviewShifts.value = [];
    aiInput.value = '';
    await loadAll();
  } catch (e: any) {
    toast.error(e.response?.data?.detail || 'Không thể lưu');
  }
}

// ── Admin: Manual Shift CRUD ─────────────────────────

async function createShift() {
  creatingShift.value = true;
  try {
    await apiClient.post('/schedules/shifts', {
      name: shiftForm.value.name,
      day_of_week: parseInt(shiftForm.value.day_of_week),
      start_time: shiftForm.value.start_time,
      end_time: shiftForm.value.end_time,
      max_staff: shiftForm.value.max_staff,
    });
    toast.success('Đã tạo ca làm việc');
    shiftForm.value = {
      name: '',
      day_of_week: '1',
      start_time: '08:00',
      end_time: '17:00',
      max_staff: 1,
    };
    await loadAll();
  } catch (e: any) {
    toast.error(e.response?.data?.detail || 'Không thể tạo ca');
  } finally {
    creatingShift.value = false;
  }
}

async function deleteShift(id: string) {
  const confirmedDeleteShift = await confirmDialog({
    title: 'Xóa ca làm việc',
    message: 'Xóa ca này và tất cả đăng ký?',
    confirmText: 'Xóa',
    destructive: true,
  })
  if (!confirmedDeleteShift) return;
  try {
    await apiClient.delete(`/schedules/shifts/${id}`);
    toast.success('Ca làm việc đã bị xóa');
    await loadAll();
  } catch (e: any) {
    toast.error(e.response?.data?.detail || 'Không thể xóa');
  }
}

// ── Admin: Deadline Config ───────────────────────────

async function saveDeadlineConfig() {
  savingDeadline.value = true;
  try {
    await apiClient.put('/schedules/deadline/config', {
      deadline_day: parseInt(deadlineForm.value.deadline_day),
      deadline_time: deadlineForm.value.deadline_time,
    });
    toast.success('Đã cập nhật hạn đăng ký');
    await loadAll();
  } catch (e: any) {
    toast.error(e.response?.data?.detail || 'Không thể lưu');
  } finally {
    savingDeadline.value = false;
  }
}

async function triggerAutoAssign() {
  const confirmedAutoAssign = await confirmDialog({
    title: 'Tự động xếp ca',
    message: 'Tự động xếp ca cho nhân viên chưa đăng ký?',
    confirmText: 'Xếp ca',
  })
  if (!confirmedAutoAssign) return;
  try {
    const res = await apiClient.post('/schedules/auto-assign');
    toast.success(res.data.message);
    await loadAll();
  } catch (e: any) {
    toast.error(e.response?.data?.detail || 'Lỗi xếp ca');
  }
}

// ── Admin: Registration Approval ─────────────────────

async function approveReg(id: string) {
  try {
    await apiClient.put(`/schedules/registrations/${id}/approve`);
    toast.success('Đăng ký ca đã được duyệt');
    await loadAll();
  } catch (e: any) {
    toast.error(e.response?.data?.detail || 'Lỗi');
  }
}

async function rejectReg(id: string) {
  try {
    await apiClient.put(`/schedules/registrations/${id}/reject`);
    toast.success('Đăng ký ca đã bị từ chối');
    await loadAll();
  } catch (e: any) {
    toast.error(e.response?.data?.detail || 'Lỗi');
  }
}

// ── Staff: Registration ──────────────────────────────

async function registerForShift(shiftId: string) {
  try {
    await apiClient.post(`/schedules/register/${shiftId}`);
    toast.success('Đã đăng ký, chờ admin duyệt');
    await loadAll();
  } catch (e: any) {
    toast.error(e.response?.data?.detail || 'Không thể đăng ký');
  }
}

async function cancelRegistration(id: string) {
  const confirmedCancel = await confirmDialog({
    title: 'Hủy đăng ký ca',
    message: 'Hủy đăng ký ca này?',
    confirmText: 'Hủy đăng ký',
    destructive: true,
  })
  if (!confirmedCancel) return;
  try {
    await apiClient.delete(`/schedules/registrations/${id}`);
    toast.success('Đã hủy đăng ký ca');
    await loadAll();
  } catch (e: any) {
    toast.error(e.response?.data?.detail || 'Không thể hủy');
  }
}

// ── Staff: Shift Swap ────────────────────────────────

async function openSwapDialog(reg: Registration) {
  swapSource.value = reg;
  selectedSwapTarget.value = null;

  // Load same-day registrations from other staff
  try {
    const res = await apiClient.get('/schedules/all');
    const allSchedules = res.data.schedules || [];
    swapTargets.value = allSchedules
      .filter(
        (s: any) =>
          s.day_of_week === reg.day_of_week &&
          s.user_id !== currentUser.value?.id &&
          s.status === 'approved'
      )
      .map((s: any) => ({
        id: s.id,
        user_name: s.user_name,
        shift_name: s.shift_name || 'Ca làm việc',
        start_time: s.start_time,
        end_time: s.end_time,
      }));

    swapDialogOpen.value = true;
  } catch (e: any) {
    toast.error('Không thể tải danh sách ca');
  }
}

async function submitSwapRequest() {
  if (!selectedSwapTarget.value || !swapSource.value) return;
  try {
    await apiClient.post('/schedules/swap/request', {
      requester_schedule_id: swapSource.value.id,
      target_schedule_id: selectedSwapTarget.value,
    });
    toast.success('Yêu cầu đổi ca đã được gửi');
    swapDialogOpen.value = false;
    await loadAll();
  } catch (e: any) {
    toast.error(e.response?.data?.detail || 'Không thể gửi yêu cầu');
  }
}

async function respondSwap(swapId: string, accept: boolean) {
  try {
    await apiClient.put(`/schedules/swap/${swapId}/respond`, { accept });
    const action = accept ? 'chấp nhận' : 'từ chối';
    toast.success(`Đã ${action} yêu cầu đổi ca`);
    await loadAll();
  } catch (e: any) {
    toast.error(e.response?.data?.detail || 'Lỗi');
  }
}
</script>
