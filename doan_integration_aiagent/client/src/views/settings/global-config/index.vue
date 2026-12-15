<template>
  <SettingsLayout
    title="Cấu hình chung các tổ chức"
    subtitle="Giá trị mặc định áp dụng cho mọi tổ chức (giờ làm việc, tiền tệ, múi giờ, gợi ý). Không bao gồm cấu hình API Keys — mỗi tổ chức cấu hình API trong mục API Keys."
  >
    <div class="space-y-6">
      <Tabs v-model="activeTab">
        <TabsList class="w-full">
          <TabsTrigger value="system" class="flex-1">Giá trị mặc định</TabsTrigger>
          <TabsTrigger value="org" class="flex-1">Thiết lập riêng theo tổ chức</TabsTrigger>
        </TabsList>

        <!-- Tab: System Defaults -->
        <TabsContent value="system">
          <Card>
            <CardHeader>
              <div class="flex items-center justify-between">
                <div>
                  <CardTitle>Giá trị mặc định</CardTitle>
                  <CardDescription class="mt-1">
                    Các thiết lập này dùng chung cho tất cả tổ chức. Chỉ Admin có thể sửa.
                  </CardDescription>
                </div>
                <Badge v-if="isAdmin" variant="secondary" class="bg-purple-100 text-purple-700">
                  Admin
                </Badge>
              </div>
            </CardHeader>
            <CardContent>
              <div v-if="loadingGlobal" class="py-8 text-center text-muted-foreground text-sm">
                Đang tải...
              </div>
              <div v-else class="divide-y divide-border">
                <div
                  v-for="entry in globalEntries"
                  :key="entry.key"
                  class="flex items-start justify-between py-4 first:pt-0 last:pb-0"
                >
                  <div class="min-w-0 flex-1">
                    <div class="flex items-center gap-2 flex-wrap">
                      <span class="font-medium text-foreground">
                        {{ keyLabel(entry.key) }}
                      </span>
                      <Tooltip>
                        <TooltipTrigger as-child>
                          <button type="button" class="inline-flex text-muted-foreground hover:text-foreground">
                            <Info class="h-4 w-4" />
                          </button>
                        </TooltipTrigger>
                        <TooltipContent class="max-w-xs">
                          <p>{{ keyDescription(entry.key) || entry.description || 'Không có mô tả.' }}</p>
                        </TooltipContent>
                      </Tooltip>
                      <Badge v-if="entry.is_hardcode_default" variant="outline" class="text-xs">
                        Mặc định code
                      </Badge>
                    </div>
                    <p class="mt-0.5 text-xs text-muted-foreground">
                      {{ keyDescription(entry.key) || entry.description }}
                    </p>
                    <p class="mt-1 text-sm font-medium text-foreground">
                      {{ formatValue(entry.value) }}
                    </p>
                    <code v-if="showTechnicalKey(entry.key)" class="mt-0.5 block text-[10px] text-muted-foreground/70 font-mono">
                      {{ entry.key }}
                    </code>
                    <p v-if="entry.updated_at" class="mt-0.5 text-xs text-muted-foreground">
                      Cập nhật: {{ formatDate(entry.updated_at) }}
                    </p>
                  </div>
                  <div v-if="isAdmin" class="ml-4 flex shrink-0 gap-2">
                    <Button
                      variant="ghost"
                      size="sm"
                      class="text-muted-foreground hover:text-destructive"
                      :disabled="entry.is_hardcode_default"
                      @click="resetToDefault(entry.key)"
                    >
                      Mặc định
                    </Button>
                    <Button
                      variant="outline"
                      size="sm"
                      @click="openEditModal(entry)"
                    >
                      Sửa
                    </Button>
                  </div>
                </div>
              </div>
            </CardContent>
          </Card>
        </TabsContent>

        <!-- Tab: Org Override -->
        <TabsContent value="org">
          <Card>
            <CardHeader>
              <CardTitle>Thiết lập riêng theo tổ chức</CardTitle>
              <CardDescription>
                Tổ chức đang chọn có thể đặt giá trị khác với mặc định. Xóa mục bên dưới để dùng lại giá trị mặc định.
              </CardDescription>
            </CardHeader>
            <CardContent class="space-y-6">
              <div v-if="loadingGlobal" class="py-8 text-center text-muted-foreground text-sm">
                Đang tải...
              </div>

              <div
                v-else-if="orgOverrides.length === 0"
                class="rounded-lg border-2 border-dashed border-border py-10 text-center"
              >
                <p class="text-sm text-muted-foreground">Tổ chức này chưa có thiết lập riêng.</p>
                <p class="mt-1 text-xs text-muted-foreground">
                  Đang dùng toàn bộ giá trị mặc định.
                </p>
              </div>

              <div v-else class="divide-y divide-border">
                <div
                  v-for="(val, key) in orgSettings"
                  :key="key"
                  class="flex items-start justify-between py-4 first:pt-0 last:pb-0"
                >
                  <div class="min-w-0 flex-1">
                    <span class="font-medium text-foreground">{{ keyLabel(key) }}</span>
                    <p class="mt-0.5 text-xs text-muted-foreground">{{ keyDescription(key) }}</p>
                    <p class="mt-1 text-sm font-medium text-foreground">{{ formatValue(val) }}</p>
                    <span class="mt-0.5 inline-flex items-center text-xs text-blue-600">
                      Thiết lập riêng
                    </span>
                  </div>
                  <Button
                    variant="outline"
                    size="sm"
                    class="ml-4 shrink-0 text-destructive border-destructive/30 hover:bg-destructive/10"
                    @click="removeOrgOverride(key)"
                  >
                    Xóa
                  </Button>
                </div>
              </div>

              <!-- Add Override -->
              <div class="border-t border-border pt-6">
                <Label class="text-sm font-semibold mb-3 block">Thêm thiết lập riêng cho tổ chức</Label>
                <div class="flex flex-col gap-3">
                  <Select v-model="newOverrideKey">
                    <SelectTrigger class="w-64">
                      <SelectValue placeholder="Chọn mục cần thiết lập riêng" />
                    </SelectTrigger>
                    <SelectContent>
                      <SelectItem v-for="entry in globalEntries" :key="entry.key" :value="entry.key">
                        {{ keyLabel(entry.key) }}
                      </SelectItem>
                    </SelectContent>
                  </Select>
                  <div class="min-w-0">
                    <JsonEditor
                      v-model="newOverrideValue"
                      :min-height="'160px'"
                      :show-highlight="true"
                      placeholder='VD: "gpt-4o", 2000, true hoặc {"start":"08:00","end":"17:00"}'
                    />
                  </div>
                  <Button
                    @click="addOrgOverride"
                    :disabled="!newOverrideKey || !newOverrideValue.trim()"
                  >
                    Thêm
                  </Button>
                </div>
                <p class="mt-1 text-xs text-muted-foreground">
                  Dùng nút <strong>Định dạng</strong> để thụt dòng JSON, <strong>Kiểm tra</strong> để phát hiện lỗi.
                </p>
              </div>
            </CardContent>
          </Card>
        </TabsContent>
      </Tabs>
    </div>

    <!-- Edit Dialog -->
    <Dialog v-model:open="editModal.open">
      <DialogContent class="max-w-2xl max-h-[90vh] overflow-y-auto">
        <DialogHeader>
          <DialogTitle>Sửa: {{ keyLabel(editModal.key) }}</DialogTitle>
          <code class="text-[10px] text-muted-foreground font-mono">{{ editModal.key }}</code>
        </DialogHeader>

        <div class="space-y-4 py-2">
          <div class="space-y-1.5">
            <Label>Giá trị</Label>
            <JsonEditor
              v-model="editModal.valueStr"
              :show-highlight="true"
              placeholder='VD: "gpt-4o", 2000, true, {"start":"08:00","end":"17:00"}'
            />
            <p class="text-xs text-muted-foreground">
              Chuỗi: <code class="font-mono">"gpt-4o"</code>. Số: <code class="font-mono">2000</code>. Bật/tắt: <code class="font-mono">true</code>/<code class="font-mono">false</code>. Object: dùng nút Định dạng để thụt dòng.
            </p>
          </div>
          <div class="space-y-1.5">
            <Label>Ghi chú (tùy chọn)</Label>
            <Input v-model="editModal.description" type="text" placeholder="Mô tả ngắn cho mục này" />
          </div>
          <p v-if="editModal.error" class="text-sm text-destructive">{{ editModal.error }}</p>
        </div>

        <DialogFooter>
          <Button variant="outline" @click="closeEditModal">Hủy</Button>
          <Button @click="saveGlobalConfig" :disabled="editModal.saving">
            {{ editModal.saving ? 'Đang lưu...' : 'Lưu' }}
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

import { Info } from 'lucide-vue-next';
import { toast } from 'vue-sonner';

import JsonEditor from '@/components/JsonEditor.vue';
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
import {
  Tabs,
  TabsContent,
  TabsList,
  TabsTrigger,
} from '@/components/ui/tabs';
import { Textarea } from '@/components/ui/textarea';
import {
  Tooltip,
  TooltipContent,
  TooltipTrigger,
} from '@/components/ui/tooltip';
import { useAuth } from '@/composables/useAuth';
import { confirmDialog } from '@/lib/confirm-dialog';
import apiClient from '@/services/api';

import SettingsLayout from '../SettingsLayout.vue';

// Nhãn và mô tả thân thiện (chỉ các key hiển thị trong GlobalConfig — không bao gồm API/LLM)
const KEY_LABELS: Record<string, { label: string; description: string }> = {
  default_business_hours: {
    label: 'Giờ làm việc mặc định',
    description: 'Giờ bắt đầu, kết thúc và múi giờ áp dụng chung. Dùng cho tính khả dụng nhân viên, thông báo ngoài giờ.',
  },
  default_currency: {
    label: 'Đơn vị tiền tệ mặc định',
    description: 'Đơn vị tiền hiển thị mặc định cho toàn hệ thống, ví dụ: VND, USD.',
  },
  default_timezone: {
    label: 'Múi giờ mặc định',
    description: 'Múi giờ dùng để hiển thị ngày giờ cho các tổ chức chưa đặt riêng.',
  },
  prompt_similarity_threshold: {
    label: 'Ngưỡng gợi ý prompt',
    description: 'Độ tương đồng (0–1) để hệ thống gợi ý prompt phù hợp. Số càng cao càng chặt.',
  },
};

function keyLabel(key: string): string {
  return KEY_LABELS[key]?.label ?? key;
}

function keyDescription(key: string): string {
  return KEY_LABELS[key]?.description ?? '';
}

function showTechnicalKey(key: string): boolean {
  return key in KEY_LABELS;
}

interface GlobalConfigEntry {
  key: string;
  value: unknown;
  description?: string;
  updated_by?: string;
  updated_at?: string;
  is_hardcode_default: boolean;
}

const { isAdmin } = useAuth();

const activeTab = ref<'system' | 'org'>('system');
const loadingGlobal = ref(false);
const globalEntries = ref<GlobalConfigEntry[]>([]);
const orgSettings = ref<Record<string, unknown>>({});
const orgOverrides = computed(() => Object.keys(orgSettings.value));

const newOverrideKey = ref('');
const newOverrideValue = ref('');

const editModal = ref({
  open: false,
  key: '',
  valueStr: '',
  description: '',
  error: '',
  saving: false,
});

async function loadGlobalConfigs() {
  loadingGlobal.value = true;
  try {
    const res = await apiClient.get<GlobalConfigEntry[]>('/admin/global-config');
    globalEntries.value = res.data;
  } catch (e) {
    console.error('Failed to load global config', e);
  } finally {
    loadingGlobal.value = false;
  }
}

async function loadOrgSettings() {
  try {
    const res = await apiClient.get<{ settings: Record<string, unknown> }>('/settings');
    orgSettings.value = res.data.settings || {};
  } catch (e) {
    console.error('Failed to load org settings', e);
  }
}

onMounted(() => {
  loadGlobalConfigs();
  loadOrgSettings();
});

async function addOrgOverride() {
  if (!newOverrideKey.value || !newOverrideValue.value) return;
  try {
    const parsed = JSON.parse(newOverrideValue.value);
    const current = { ...orgSettings.value, [newOverrideKey.value]: parsed };
    await apiClient.put('/settings', { settings: current });
    orgSettings.value = current;
    newOverrideKey.value = '';
    newOverrideValue.value = '';
  } catch {
    toast.error('Giá trị JSON không hợp lệ. Hãy kiểm tra lại.')
  }
}

async function removeOrgOverride(key: string) {
  const current = { ...orgSettings.value };
  delete current[key];
  await apiClient.put('/settings', { settings: current });
  orgSettings.value = current;
}

function openEditModal(entry: GlobalConfigEntry) {
  editModal.value = {
    open: true,
    key: entry.key,
    valueStr: JSON.stringify(entry.value, null, 2),
    description: entry.description || '',
    error: '',
    saving: false,
  };
}

function closeEditModal() {
  editModal.value.open = false;
}

async function saveGlobalConfig() {
  editModal.value.error = '';
  let parsedValue: unknown;
  try {
    parsedValue = JSON.parse(editModal.value.valueStr);
  } catch {
    editModal.value.error = 'Giá trị JSON không hợp lệ.';
    return;
  }

  editModal.value.saving = true;
  try {
    const res = await apiClient.put<GlobalConfigEntry>(
      `/admin/global-config/${editModal.value.key}`,
      { value: parsedValue, description: editModal.value.description || undefined },
    );
    const idx = globalEntries.value.findIndex((e) => e.key === editModal.value.key);
    if (idx !== -1) globalEntries.value[idx] = res.data;
    closeEditModal();
  } catch {
    editModal.value.error = 'Lưu thất bại. Vui lòng thử lại.';
  } finally {
    editModal.value.saving = false;
  }
}

async function resetToDefault(key: string) {
  const confirmed = await confirmDialog({
    title: 'Đặt lại cấu hình',
    message: `Đặt lại "${keyLabel(key)}" về giá trị mặc định?`,
    confirmText: 'Đặt lại',
  })
  if (!confirmed) return
  try {
    const res = await apiClient.delete(`/admin/global-config/${key}`)
    const idx = globalEntries.value.findIndex((e) => e.key === key)
    const entry = globalEntries.value[idx]
    if (entry) {
      globalEntries.value[idx] = {
        ...entry,
        value: res.data.value,
        is_hardcode_default: true,
        updated_at: undefined,
        updated_by: undefined,
      }
    }
    toast.success(`Đã đặt lại "${keyLabel(key)}" về mặc định.`)
  } catch {
    toast.error('Không thể đặt lại. Vui lòng thử lại.')
  }
}

function formatValue(val: unknown): string {
  if (val === null || val === undefined) return '(trống)';
  if (typeof val === 'object') return JSON.stringify(val);
  return String(val);
}

function formatDate(iso: string): string {
  return new Date(iso).toLocaleString('vi-VN');
}
</script>
