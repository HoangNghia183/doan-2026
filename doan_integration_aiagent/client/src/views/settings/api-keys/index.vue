<template>
  <SettingsLayout
    title="Khóa API" wide
  >
    <div class="space-y-4">
      <!-- Import / Sync from another org (Admin only) -->
      <div v-if="isAdmin" class="min-w-0 rounded-xl border border-border bg-card p-4 sm:p-5">
        <div class="flex flex-wrap items-end gap-3">
          <div class="min-w-0 flex-[1_1_14rem]">
            <label class="mb-1 block text-sm font-medium text-secondary-foreground">Nhập hoặc đồng bộ từ tổ chức</label>
            <Select v-model="sourceOrgIdForImport">
              <SelectTrigger>
                <SelectValue placeholder="Chọn tổ chức nguồn" />
              </SelectTrigger>
              <SelectContent>
                <SelectItem v-for="o in otherOrgs" :key="o.id" :value="o.id">
                  {{ o.name }}
                </SelectItem>
              </SelectContent>
            </Select>
          </div>
          <Button
            :disabled="!sourceOrgIdForImport || importSyncLoading"
            @click="doImportFromOrg"
          >
            <Loader2 v-if="importSyncLoading === 'import'" class="mr-2 h-4 w-4 animate-spin" />
            Nhập
          </Button>
          <Button
            variant="outline"
            :disabled="!sourceOrgIdForImport || importSyncLoading"
            @click="doSyncFromOrg"
          >
            <Loader2 v-if="importSyncLoading === 'sync'" class="mr-2 h-4 w-4 animate-spin" />
            Đồng bộ
          </Button>
        </div>
        <p class="mt-2 text-xs text-muted-foreground">
          <strong>Nhập:</strong> thêm API key từ tổ chức nguồn (chỉ các key chưa có ở tổ chức hiện tại).
          <strong>Đồng bộ:</strong> cập nhật key trùng nhà cung cấp/loại và thêm key mới; không xóa key thừa ở tổ chức hiện tại.
        </p>
      </div>

      <!-- API Keys Card -->
      <div class="min-w-0 rounded-xl border border-border bg-card p-4 sm:p-5">
        <div class="mb-4 flex flex-wrap items-center justify-between gap-3">
          <div>
            <h2 class="text-lg font-semibold text-foreground">Danh sách khóa</h2>
          </div>
          <Button type="button" @click="openAddModal">
            <Plus class="size-4" aria-hidden="true" />
            Thêm khóa API
          </Button>
        </div>

        <!-- Loading State -->
        <div v-if="loading" class="py-8 text-center text-muted-foreground">
          <Loader2 class="mx-auto h-6 w-6 animate-spin" />
          <p class="mt-2">Đang tải...</p>
        </div>

        <!-- Empty State -->
        <div
          v-else-if="apiKeys.length === 0"
          class="rounded-lg border border-dashed border-border bg-muted/30 px-4 py-8 text-center"
        >
          <p class="mt-4 text-muted-foreground">Chưa có khóa API</p>
        </div>

        <!-- Keys List - Grouped by Type (Chat/Embedding) with Drag-Drop -->
        <div v-else class="space-y-6">
          <!-- Khóa API Chat Section -->
          <div class="rounded-lg border border-border bg-muted/30 p-3 sm:p-4">

            <h3 class="mb-3 flex items-center gap-2 text-sm font-semibold text-secondary-foreground">
              <Bot class="size-4 text-muted-foreground" />
              Khóa Chat
              <span class="text-gray-400">({{ chatKeys.length }})</span>
              <Tooltip>
                <TooltipTrigger as-child>
                  <button type="button" class="text-gray-400 hover:text-muted-foreground">
                    <Info class="h-4 w-4" />
                  </button>
                </TooltipTrigger>
                <TooltipContent class="max-w-xs">
                  <p>Key dùng cho chatbot trả lời khách. Thứ tự ưu tiên: key số 1 được dùng trước, nếu lỗi sẽ thử key tiếp theo.</p>
                </TooltipContent>
              </Tooltip>
            </h3>
            <p v-if="chatCount > 1" class="mb-3 text-xs text-muted-foreground">
              Kéo hoặc dùng các nút mũi tên để đổi thứ tự. Khóa ở vị trí 1 được thử trước.
            </p>

            <Reorder.Group
              v-if="chatKeys.length > 0"
              axis="y"
              :values="chatKeys"
              @update:values="previewKeyOrder('chat', $event)"
              class="space-y-2"
            >
              <Reorder.Item
                v-for="(key, index) in chatKeys"
                :key="key.id"
                :value="key"
                :drag-listener="isRanked(key, 'chat') && !savingOrder"
                :drag-momentum="false"
                @drag-end="savePreview('chat')"
                class="relative"
              >
                <div
                  class="group flex flex-wrap items-center gap-3 rounded-lg border border-border bg-card p-3 transition-colors hover:bg-muted/40 sm:flex-nowrap"
                  :class="{ 'ring-1 ring-primary/30': index === 0 && isRanked(key, 'chat') }"
                >
                  <!-- Position Number -->
                  <div
                    class="flex h-7 w-7 shrink-0 items-center justify-center rounded-md text-xs font-medium tabular-nums"
                    :class="index === 0 && isRanked(key, 'chat') ? 'bg-primary text-primary-foreground' : 'bg-muted text-muted-foreground'"
                  >
                    {{ isRanked(key, 'chat') ? index + 1 : '—' }}
                  </div>

                  <!-- Drag Handle -->
                  <div v-if="isRanked(key, 'chat') && chatCount > 1" class="cursor-grab text-muted-foreground active:cursor-grabbing" aria-hidden="true">
                    <GripVertical class="h-4 w-4" />
                  </div>

                  <!-- Key Info -->
                  <div class="min-w-0 flex-1">
                    <div class="flex min-w-0 flex-wrap items-center gap-x-2 gap-y-1">
                      <p class="min-w-0 break-words font-medium text-foreground">{{ key.display_name }}</p>
                      <span
                        class="rounded-md bg-muted px-2 py-0.5 text-xs font-medium text-muted-foreground"
                      >
                        {{ getProviderLabel(key.provider) }}
                      </span>
                      <span
                        v-if="index === 0 && isRanked(key, 'chat')"
                        class="shrink-0 rounded-full bg-accent px-2 py-0.5 text-xs font-medium text-accent-foreground"
                      >
                        Ưu tiên
                      </span>
                    </div>
                    <p v-if="key.model_name" class="mt-0.5 truncate text-xs text-muted-foreground">
                      {{ key.model_name }}
                    </p>
                    <p v-if="!isRanked(key, 'chat')" class="text-xs text-muted-foreground">{{ key.is_active ? 'Chưa xác định loại khóa' : 'Đã tắt' }}</p>
                  </div>

                  <div class="flex w-full items-center justify-end gap-1 sm:w-auto" @pointerdown.stop>
                    <div v-if="isRanked(key, 'chat') && chatCount > 1" class="flex shrink-0">
                      <Button
                        type="button" variant="ghost" size="icon-sm" aria-label="Đưa khóa chat lên"
                        :disabled="savingOrder || index === 0"
                        @click="moveKey('chat', index, -1)"
                      >
                        <ArrowUp class="size-4" />
                      </Button>
                      <Button
                        type="button" variant="ghost" size="icon-sm" aria-label="Đưa khóa chat xuống"
                        :disabled="savingOrder || index === chatCount - 1"
                        @click="moveKey('chat', index, 1)"
                      >
                        <ArrowDown class="size-4" />
                      </Button>
                    </div>
                    <!-- Actions -->
                    <div
                      class="flex shrink-0 items-center gap-1"
                    >
                      <button
                        @click.stop="testKey(key)"
                        :disabled="testingKeyId === key.id"
                        class="grid size-9 place-items-center rounded-md text-muted-foreground hover:bg-muted focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring"
                        title="Kiểm tra khóa" aria-label="Kiểm tra khóa"
                      >
                        <Loader2 v-if="testingKeyId === key.id" class="h-4 w-4 animate-spin" />
                        <FlaskConical v-else class="size-4" stroke-width="1.5" aria-hidden="true" />
                      </button>
                      <button
                        @click.stop="openEditModal(key)"
                        class="grid size-9 place-items-center rounded-md text-muted-foreground hover:bg-muted focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring"
                        title="Sửa khóa" aria-label="Sửa khóa"
                      >
                        <Pencil class="h-4 w-4" />
                      </button>
                      <button
                        @click.stop="deleteApiKey(key.id)"
                        class="grid size-9 place-items-center rounded-md text-muted-foreground hover:bg-muted hover:text-destructive focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring"
                        title="Xóa khóa" aria-label="Xóa khóa"
                      >
                        <Trash2 class="h-4 w-4" />
                      </button>
                    </div>
                  </div>
                </div>
              </Reorder.Item>
            </Reorder.Group>

            <div
              v-else
              class="rounded-lg border border-dashed border-border py-6 text-center text-sm text-muted-foreground"
            >
              Chưa có khóa Chat
            </div>
          </div>

          <!-- Embedding API Keys Section -->
          <div class="rounded-lg border border-border bg-muted/30 p-3 sm:p-4">
            <h3 class="mb-3 flex items-center gap-2 text-sm font-semibold text-secondary-foreground">
              <Layers3 class="size-4 text-muted-foreground" stroke-width="1.5" aria-hidden="true" />
              Khóa Embedding
              <span class="text-gray-400">({{ embeddingKeys.length }})</span>
              <Tooltip>
                <TooltipTrigger as-child>
                  <button type="button" class="text-gray-400 hover:text-muted-foreground">
                    <Info class="h-4 w-4" />
                  </button>
                </TooltipTrigger>
                <TooltipContent class="max-w-xs">
                  <p>Key dùng để tạo vector tìm kiếm trong cơ sở tri thức. Model dạng embedding (ví dụ text-embedding-3-small).</p>
                </TooltipContent>
              </Tooltip>
            </h3>
            <p v-if="embeddingCount > 1" class="mb-3 text-xs text-muted-foreground">
              Kéo hoặc dùng các nút mũi tên để đổi thứ tự. Khóa ở vị trí 1 được thử trước.
            </p>

            <Reorder.Group
              v-if="embeddingKeys.length > 0"
              axis="y"
              :values="embeddingKeys"
              @update:values="previewKeyOrder('embedding', $event)"
              class="space-y-2"
            >
              <Reorder.Item
                v-for="(key, index) in embeddingKeys"
                :key="key.id"
                :value="key"
                :drag-listener="isRanked(key, 'embedding') && !savingOrder"
                :drag-momentum="false"
                @drag-end="savePreview('embedding')"
                class="relative"
              >
                <div
                  class="group flex flex-wrap items-center gap-3 rounded-lg border border-border bg-card p-3 transition-colors hover:bg-muted/40 sm:flex-nowrap"
                  :class="{ 'ring-1 ring-primary/30': index === 0 && isRanked(key, 'embedding') }"
                >
                  <!-- Position Number -->
                  <div
                    class="flex h-7 w-7 shrink-0 items-center justify-center rounded-md text-xs font-medium tabular-nums"
                    :class="index === 0 && isRanked(key, 'embedding') ? 'bg-primary text-primary-foreground' : 'bg-muted text-muted-foreground'"
                  >
                    {{ isRanked(key, 'embedding') ? index + 1 : '—' }}
                  </div>

                  <!-- Drag Handle -->
                  <div v-if="isRanked(key, 'embedding') && embeddingCount > 1" class="cursor-grab text-muted-foreground active:cursor-grabbing" aria-hidden="true">
                    <GripVertical class="h-4 w-4" />
                  </div>

                  <!-- Key Info -->
                  <div class="min-w-0 flex-1">
                    <div class="flex min-w-0 flex-wrap items-center gap-x-2 gap-y-1">
                      <p class="min-w-0 break-words font-medium text-foreground">{{ key.display_name }}</p>
                      <span
                        class="rounded-md bg-muted px-2 py-0.5 text-xs font-medium text-muted-foreground"
                      >
                        {{ getProviderLabel(key.provider) }}
                      </span>
                      <span
                        v-if="index === 0 && isRanked(key, 'embedding')"
                        class="shrink-0 rounded-full bg-accent px-2 py-0.5 text-xs font-medium text-accent-foreground"
                      >
                        Ưu tiên
                      </span>
                    </div>
                    <p v-if="key.model_name" class="mt-0.5 truncate text-xs text-muted-foreground">
                      {{ key.model_name }}
                    </p>
                    <p v-if="!key.is_active" class="text-xs text-muted-foreground">Đã tắt</p>
                  </div>

                  <div class="flex w-full items-center justify-end gap-1 sm:w-auto" @pointerdown.stop>
                    <div v-if="isRanked(key, 'embedding') && embeddingCount > 1" class="flex shrink-0">
                      <Button
                        type="button" variant="ghost" size="icon-sm" aria-label="Đưa khóa embedding lên"
                        :disabled="savingOrder || index === 0"
                        @click="moveKey('embedding', index, -1)"
                      >
                        <ArrowUp class="size-4" />
                      </Button>
                      <Button
                        type="button" variant="ghost" size="icon-sm" aria-label="Đưa khóa embedding xuống"
                        :disabled="savingOrder || index === embeddingCount - 1"
                        @click="moveKey('embedding', index, 1)"
                      >
                        <ArrowDown class="size-4" />
                      </Button>
                    </div>
                    <!-- Actions -->
                    <div
                      class="flex shrink-0 items-center gap-1"
                    >
                      <button
                        @click.stop="testKey(key)"
                        :disabled="testingKeyId === key.id"
                        class="grid size-9 place-items-center rounded-md text-muted-foreground hover:bg-muted focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring"
                        title="Kiểm tra khóa" aria-label="Kiểm tra khóa"
                      >
                        <Loader2 v-if="testingKeyId === key.id" class="h-4 w-4 animate-spin" />
                        <FlaskConical v-else class="size-4" stroke-width="1.5" aria-hidden="true" />
                      </button>
                      <button
                        @click.stop="openEditModal(key)"
                        class="grid size-9 place-items-center rounded-md text-muted-foreground hover:bg-muted focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring"
                        title="Sửa khóa" aria-label="Sửa khóa"
                      >
                        <Pencil class="h-4 w-4" />
                      </button>
                      <button
                        @click.stop="deleteApiKey(key.id)"
                        class="grid size-9 place-items-center rounded-md text-muted-foreground hover:bg-muted hover:text-destructive focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring"
                        title="Xóa khóa" aria-label="Xóa khóa"
                      >
                        <Trash2 class="h-4 w-4" />
                      </button>
                    </div>
                  </div>
                </div>
              </Reorder.Item>
            </Reorder.Group>

            <div
              v-else
              class="rounded-lg border border-dashed border-border py-6 text-center text-sm text-muted-foreground"
            >
              Chưa có khóa Embedding
            </div>
          </div>
        </div>
      </div>

      <!-- Logs Section -->
      <div class="min-w-0 rounded-xl border border-border bg-card p-4 sm:p-5">
        <div class="mb-4 flex flex-wrap items-center justify-between gap-3">
          <div>
            <h2 class="text-lg font-semibold text-foreground">Nhật ký hoạt động</h2>
          </div>
          <button
            @click="loadLogs"
            class="inline-flex items-center gap-2 rounded-lg border border-border bg-card px-3 py-1.5 text-sm font-medium text-secondary-foreground transition-colors hover:bg-background"
          >
            <RefreshCw class="h-4 w-4" :class="{ 'animate-spin': logsLoading }" />
            Làm mới
          </button>
        </div>

        <!-- Logs Loading -->
        <div v-if="logsLoading" class="py-6 text-center text-muted-foreground">
          <Loader2 class="mx-auto h-5 w-5 animate-spin" />
          <p class="mt-2 text-sm">Đang tải nhật ký...</p>
        </div>

        <!-- Logs Empty -->
        <div
          v-else-if="logs.length === 0"
          class="rounded-lg border border-dashed border-border py-8 text-center"
        >
          <p class="text-sm text-muted-foreground">Chưa có nhật ký</p>
        </div>

        <!-- Logs List -->
        <div v-else class="space-y-2 max-h-80 overflow-y-auto">
          <div
            v-for="log in logs"
            :key="log.id"
            class="flex items-start gap-3 rounded-lg border border-border bg-muted/30 p-3"
          >
            <!-- Level Icon -->
            <div
              :class="[
                'mt-0.5 flex h-6 w-6 shrink-0 items-center justify-center rounded-full',
                log.level === 'error' && 'bg-red-100 text-red-600',
                log.level === 'warning' && 'bg-yellow-100 text-yellow-600',
                log.level === 'success' && 'bg-green-100 text-green-600',
                log.level === 'info' && 'bg-blue-100 text-blue-600',
              ]"
            >
              <AlertCircle v-if="log.level === 'error'" class="h-3.5 w-3.5" />
              <AlertTriangle v-else-if="log.level === 'warning'" class="h-3.5 w-3.5" />
              <CheckCircle v-else-if="log.level === 'success'" class="h-3.5 w-3.5" />
              <Info v-else class="h-3.5 w-3.5" />
            </div>

            <!-- Content -->
            <div class="flex-1 min-w-0">
              <p class="text-sm text-foreground">{{ log.message }}</p>
              <p class="mt-1 text-xs text-muted-foreground">{{ formatLogTime(log.created_at) }}</p>
            </div>
          </div>
        </div>
      </div>
    </div>

    <!-- Add/Edit API Key Modal -->
    <Dialog v-model:open="showModal">
      <DialogContent class="max-h-[calc(100dvh-2rem)] overflow-y-auto sm:max-w-md">
        <DialogHeader>
          <DialogTitle>{{ isEditing ? 'Sửa khóa API' : 'Thêm khóa API' }}</DialogTitle>
        </DialogHeader>

        <div class="space-y-4 py-4">
          <!-- Provider -->
          <div>
            <label class="mb-2 block text-sm font-medium text-secondary-foreground">Nhà cung cấp</label>
            <Select :model-value="form.provider" :disabled="isEditing" @update:model-value="changeProvider">
              <SelectTrigger aria-label="Nhà cung cấp">
                <SelectValue />
              </SelectTrigger>
              <SelectContent>
                <SelectItem v-for="p in providers" :key="p.value" :value="p.value">
                  {{ p.label }}
                </SelectItem>
              </SelectContent>
            </Select>
          </div>

          <!-- Display Name -->
          <div>
            <label class="mb-2 block text-sm font-medium text-secondary-foreground">Tên hiển thị</label>
            <Input
              v-model="form.display_name"
              type="text"
              placeholder="GPT-4 Key của tôi"
            />
          </div>

          <!-- API Key -->
          <div>
            <label for="api-key-secret" class="mb-2 block text-sm font-medium text-secondary-foreground">
              {{ form.provider === 'cloudflare' ? 'Workers AI API Token' : 'Khóa API' }}
              <span v-if="isEditing" class="font-normal text-gray-400"
                >(để trống nếu giữ nguyên)</span
              >
            </label>
            <div class="relative">
              <Input
                id="api-key-secret"
                v-model="form.api_key"
                :type="showPassword ? 'text' : 'password'"
                autocomplete="off"
                data-lpignore="true"
                data-form-type="other"
                class="pr-10 font-mono"
                :placeholder="form.provider === 'groq' ? 'gsk_…' : form.provider === 'cloudflare' ? 'Nhập token Workers AI' : 'Nhập API key'"
              />
              <button
                type="button"
                :aria-label="showPassword ? 'Ẩn khóa API' : 'Hiện khóa API'"
                @click="showPassword = !showPassword"
                class="absolute right-2 top-1/2 -translate-y-1/2 text-gray-400 hover:text-muted-foreground"
              >
                <EyeOff v-if="showPassword" class="h-4 w-4" />
                <Eye v-else class="h-4 w-4" />
              </button>
            </div>
          </div>

          <div v-if="form.provider === 'cloudflare'">
            <label for="workers-ai-account" class="mb-2 block text-sm font-medium text-secondary-foreground">Cloudflare Account ID</label>
            <Input id="workers-ai-account" v-model.trim="form.base_url" type="text" maxlength="32" autocomplete="off"
              spellcheck="false" placeholder="32 ký tự hệ thập lục phân" />
            <p class="mt-2 text-xs text-muted-foreground">Lấy Account ID của tài khoản có quyền chạy Workers AI. Hệ thống tự tạo Base URL.</p>
          </div>
          <p v-else-if="form.provider === 'groq'" class="text-xs text-muted-foreground">Groq hỗ trợ khóa Chat trong ứng dụng.</p>

          <!-- Model Name (with ModelCombobox) -->
          <div>
            <label class="mb-2 block text-sm font-medium text-secondary-foreground">
              Tên Model
              <span v-if="!requiresModel" class="font-normal text-gray-400">(tùy chọn)</span>
            </label>
            <ModelCombobox
              v-model="form.model_name"
              inline-dropdown
              :provider="form.provider"
              :api-key="form.api_key"
              :base-url="form.base_url"
              :placeholder="getModelPlaceholder(form.provider)"
            />
          </div>

          <!-- Base URL -->
          <div v-if="!requiresModel">
            <label class="mb-2 block text-sm font-medium text-secondary-foreground">
              Base URL
              <span class="font-normal text-gray-400">(proxy, tùy chọn)</span>
            </label>
            <Input
              v-model="form.base_url"
              type="text"
              placeholder="https://your-proxy.com (để trống nếu dùng mặc định)"
            />
          </div>
        </div>

        <DialogFooter>
          <Button variant="outline" @click="showModal = false">Hủy</Button>
          <Button @click="saveKey" :disabled="saving">
            <Loader2 v-if="saving" class="mr-2 h-4 w-4 animate-spin" />
            {{ isEditing ? 'Cập nhật' : 'Thêm' }}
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
  AlertCircle,
  AlertTriangle,
  ArrowDown,
  ArrowUp,
  Bot,
  CheckCircle,
  Eye,
  EyeOff,
  FlaskConical,
  GripVertical,
  Info,
  Layers3,
  Loader2,
  Pencil,
  Plus,
  RefreshCw,
  Search,
  Sparkles,
  Trash2,
  Zap,
} from 'lucide-vue-next';
import { Reorder } from 'motion-v';
import { toast } from 'vue-sonner';

import ModelCombobox from '@/components/ModelCombobox.vue';
import { Button } from '@/components/ui/button';
import {
  Dialog,
  DialogContent,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog';
import { Input } from '@/components/ui/input';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select';
import {
  Tooltip,
  TooltipContent,
  TooltipTrigger,
} from '@/components/ui/tooltip';
import { useAuth } from '@/composables/useAuth';
import { confirmDialog } from '@/lib/confirm-dialog';
import apiClient from '@/services/api';

import SettingsLayout from '../SettingsLayout.vue';

interface ApiKey {
  id: string;
  provider: string;
  display_name: string;
  model_name?: string;
  base_url?: string;
  model_type?: number; // 1=chat, 2=embedding
  is_primary_chat: boolean;
  is_primary_embedding: boolean;
  priority_chat?: number;
  priority_embedding?: number;
  is_active: boolean;
  created_at: string;
}

type KeyType = 'chat' | 'embedding';

interface SystemLog {
  id: string;
  log_type: string;
  level: string;
  message: string;
  extra_data?: Record<string, unknown>;
  created_at: string;
}

// Provider definitions with icons
const providers = [
  {
    value: 'openai',
    label: 'OpenAI',
    icon: Bot,
    bgColor: 'bg-green-100',
    iconColor: 'text-green-600',
  },
  {
    value: 'gemini',
    label: 'Google Gemini',
    icon: Sparkles,
    bgColor: 'bg-blue-100',
    iconColor: 'text-blue-600',
  },
  {
    value: 'deepseek',
    label: 'DeepSeek',
    icon: Search,
    bgColor: 'bg-purple-100',
    iconColor: 'text-purple-600',
  },
  {
    value: 'groq',
    label: 'Groq',
    icon: Zap,
    bgColor: 'bg-muted',
    iconColor: 'text-primary',
  },
  {
    value: 'cloudflare',
    label: 'Cloudflare Workers AI',
    icon: Bot,
    bgColor: 'bg-muted',
    iconColor: 'text-primary',
  },
];

// State
const loading = ref(true);
const saving = ref(false);
const apiKeys = ref<ApiKey[]>([]);
const showModal = ref(false);
const showPassword = ref(false);
const isEditing = ref(false);
const editingKeyId = ref<string | null>(null);
const testingKeyId = ref<string | null>(null);
const savingOrder = ref(false);
const orderPreview = ref<{ type: KeyType; keys: ApiKey[] } | null>(null);

// Logs
const logs = ref<SystemLog[]>([]);
const logsLoading = ref(false);
// Import/Sync from org (admin)
const { isAdmin, currentOrgId, organizations, loadOrganizations } = useAuth();
const sourceOrgIdForImport = ref('');
const importSyncLoading = ref<'import' | 'sync' | null>(null);

const otherOrgs = computed(() => {
  const id = currentOrgId.value;
  if (!id) return [];
  return (organizations.value || []).filter((o) => o.id !== id);
});

async function doImportFromOrg() {
  if (!sourceOrgIdForImport.value) return;
  importSyncLoading.value = 'import';
  try {
    const res = await apiClient.post('/models/api-keys/import-from-org', {
      source_org_id: sourceOrgIdForImport.value,
    });
    toast.success(res.data?.message || 'Đã nhập API key.');
    await loadApiKeys();
  } catch (err: unknown) {
    const e = err as { response?: { data?: { detail?: string } } };
    toast.error(e.response?.data?.detail || 'Nhập thất bại.');
  } finally {
    importSyncLoading.value = null;
  }
}

async function doSyncFromOrg() {
  if (!sourceOrgIdForImport.value) return;
  importSyncLoading.value = 'sync';
  try {
    const res = await apiClient.post('/models/api-keys/sync-from-org', {
      source_org_id: sourceOrgIdForImport.value,
    });
    toast.success(res.data?.message || 'Đã đồng bộ API key.');
    await loadApiKeys();
  } catch (err: unknown) {
    const e = err as { response?: { data?: { detail?: string } } };
    toast.error(e.response?.data?.detail || 'Đồng bộ thất bại.');
  } finally {
    importSyncLoading.value = null;
  }
}

// Form
const form = ref({
  provider: 'openai',
  display_name: '',
  model_name: '',
  api_key: '',
  base_url: '',
});

function isRanked(key: ApiKey, type: KeyType) {
  return key.is_active && key.model_type === (type === 'chat' ? 1 : 2);
}

function rankedKeys(type: KeyType) {
  return apiKeys.value.filter(key => isRanked(key, type));
}

function keysForType(type: KeyType) {
  const ranked = orderPreview.value?.type === type ? orderPreview.value.keys : rankedKeys(type);
  const unranked = apiKeys.value.filter(key => (key.model_type === 2) === (type === 'embedding') && !isRanked(key, type));
  return [...ranked, ...unranked];
}

const chatKeys = computed(() => keysForType('chat'));
const embeddingKeys = computed(() => keysForType('embedding'));
const chatCount = computed(() => rankedKeys('chat').length);
const embeddingCount = computed(() => rankedKeys('embedding').length);

// Methods
function getProviderLabel(provider: string): string {
  return providers.find((p) => p.value === provider)?.label || provider;
}

function previewKeyOrder(type: KeyType, newOrder: ApiKey[]) {
  if (savingOrder.value) return;
  const keys = newOrder.filter(key => isRanked(key, type));
  if (keys.length === rankedKeys(type).length) orderPreview.value = { type, keys };
}

async function savePreview(type: KeyType) {
  const preview = orderPreview.value;
  if (savingOrder.value || preview?.type !== type) return;
  const keys = preview.keys;
  if (rankedKeys(type).every((key, index) => key.id === keys[index]?.id)) {
    orderPreview.value = null;
    return;
  }

  savingOrder.value = true;
  try {
    await apiClient.put('/models/api-keys/reorder', {
      key_type: type,
      key_ids: keys.map(key => key.id),
    });
    apiKeys.value = [...keys, ...apiKeys.value.filter(key => !isRanked(key, type))];
    toast.success('Đã lưu thứ tự ưu tiên');
  } catch {
    toast.error('Không thể lưu thứ tự mới');
    await loadApiKeys();
  } finally {
    orderPreview.value = null;
    savingOrder.value = false;
  }
}

function moveKey(type: KeyType, index: number, offset: -1 | 1) {
  const keys = rankedKeys(type);
  const target = index + offset;
  const key = keys[index];
  if (savingOrder.value || !key || target < 0 || target >= keys.length) return;
  keys.splice(index, 1);
  keys.splice(target, 0, key);
  orderPreview.value = { type, keys };
  void savePreview(type);
}

function getModelPlaceholder(provider: string): string {
  const placeholders: Record<string, string> = {
    openai: 'gpt-4o, gpt-3.5-turbo, text-embedding-3-small',
    gemini: 'Chọn model Gemini từ danh sách',
    deepseek: 'deepseek-chat, deepseek-coder',
    groq: 'Ví dụ llama-3.3-70b-versatile',
    cloudflare: 'Chọn hoặc nhập model Workers AI',
  };
  return placeholders[provider] || 'model-name';
}

const requiresModel = computed(() => ['groq', 'cloudflare'].includes(form.value.provider))

function changeProvider(value: unknown) {
  if (typeof value !== 'string' || form.value.provider === value) return
  form.value = { ...form.value, provider: value, api_key: '', model_name: '', base_url: '' }
  showPassword.value = false
}

function openAddModal() {
  isEditing.value = false;
  editingKeyId.value = null;
  form.value = { provider: 'openai', display_name: '', model_name: '', api_key: '', base_url: '' };
  showPassword.value = false;
  showModal.value = true;
}

function openEditModal(key: ApiKey) {
  isEditing.value = true;
  editingKeyId.value = key.id;
  form.value = {
    provider: key.provider,
    display_name: key.display_name,
    model_name: key.model_name || '',
    api_key: '',
    base_url: key.provider === 'cloudflare'
      ? key.base_url?.match(/\/accounts\/([a-f0-9]{32})\/ai\/v1\/?$/i)?.[1] || ''
      : key.base_url || '',
  };
  showPassword.value = false;
  showModal.value = true;
}

async function loadApiKeys() {
  loading.value = true;
  try {
    const response = await apiClient.get('/models/api-keys');
    apiKeys.value = response.data || [];
  } catch {
    console.error('Không thể tải danh sách API keys');
  } finally {
    loading.value = false;
  }
}

async function loadLogs() {
  logsLoading.value = true;
  try {
    const response = await apiClient.get('/models/logs', {
      params: { log_type: 'api-key', limit: 30 },
    });
    logs.value = response.data || [];
  } catch {
    console.error('Không thể tải nhật ký');
  } finally {
    logsLoading.value = false;
  }
}

function formatLogTime(isoString: string): string {
  const date = new Date(isoString);
  return date.toLocaleString('vi-VN', {
    day: '2-digit',
    month: '2-digit',
    year: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
  });
}

async function saveKey() {
  const apiKey = form.value.api_key.trim();
  const modelName = form.value.model_name.trim();
  if (!form.value.display_name) {
    toast.error('Please enter a display name');
    return;
  }
  if (!isEditing.value && !apiKey) {
    toast.error('Please enter an API key');
    return;
  }
  if (requiresModel.value && !modelName) {
    toast.error('Chọn hoặc nhập tên model của nhà cung cấp.');
    return;
  }
  if (form.value.provider === 'cloudflare' && !/^[a-f0-9]{32}$/i.test(form.value.base_url.trim())) {
    toast.error('Cloudflare Account ID phải gồm 32 ký tự hệ thập lục phân.');
    return;
  }

  saving.value = true;
  try {
    // Validate API key + model if model is specified
    if (modelName && apiKey) {
      const validateResponse = await apiClient.post('/models/validate', {
        provider: form.value.provider,
        api_key: apiKey,
        model_name: modelName,
        base_url: form.value.base_url || null,
        test_type: 'chat',
      });

      if (!validateResponse.data.success) {
        const msg = validateResponse.data.message || 'Validation failed';
        const hint = validateResponse.data.hint;
        toast.error(hint ? `${msg}. ${hint}` : msg);
        saving.value = false;
        return;
      }
    }

    const payload = {
      provider: form.value.provider,
      display_name: form.value.display_name,
      model_name: modelName || null,
      base_url: form.value.base_url || null,
      ...(apiKey && { key_value: apiKey }),
    };

    if (isEditing.value && editingKeyId.value) {
      await apiClient.put(`/models/api-keys/${editingKeyId.value}`, payload);
      toast.success('API key updated');
    } else {
      await apiClient.post('/models/api-keys', payload);
      toast.success('API key added');
    }

    showModal.value = false;
    await loadApiKeys();
  } catch (err: unknown) {
    const error = err as { response?: { data?: { detail?: string } } };
    toast.error(error.response?.data?.detail || 'Failed to save API key');
  } finally {
    saving.value = false;
  }
}

async function deleteApiKey(id: string) {
  const confirmed = await confirmDialog({
    title: 'Xóa API key',
    message: 'Bạn có chắc muốn xóa API key này?',
    confirmText: 'Xóa',
    destructive: true,
  })
  if (!confirmed) return;

  try {
    await apiClient.delete(`/models/api-keys/${id}`);
    toast.success('Đã xóa API key');
    await loadApiKeys();
  } catch {
    toast.error('Không thể xóa API key');
  }
}

async function testKey(key: ApiKey) {
  testingKeyId.value = key.id;
  try {
    const response = await apiClient.post('/ai-config/test', {
      provider: key.provider,
      key_id: key.id,
    });

    if (response.data.success) {
      toast.success(`${getProviderLabel(key.provider)}: Kết nối thành công`);
    } else {
      toast.error(`${getProviderLabel(key.provider)}: ${response.data.message}`);
    }
  } catch (err: unknown) {
    const error = err as { response?: { data?: { detail?: string } } };
    toast.error(error.response?.data?.detail || 'Test thất bại');
  } finally {
    testingKeyId.value = null;
  }
}

onMounted(() => {
  loadApiKeys();
  loadLogs();
  if (isAdmin.value) {
    loadOrganizations();
  }
});
</script>
