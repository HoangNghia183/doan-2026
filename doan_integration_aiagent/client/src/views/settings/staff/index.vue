<template>
  <SettingsLayout title="Quản lý nhân viên">
    <TooltipProvider :delay-duration="120">
      <div class="space-y-5">
        <div class="grid grid-cols-1 sm:grid-cols-3 gap-4">
          <Card class="shadow-sm">
            <CardContent class="pt-5 pb-4">
              <div class="flex items-start justify-between">
                <div>
                  <p class="text-xs font-semibold text-muted-foreground uppercase tracking-wider">Tổng nhân viên</p>
                  <p class="mt-1 text-3xl font-bold text-foreground">{{ staffList.length }}</p>
                </div>
                <div class="flex h-10 w-10 items-center justify-center rounded-xl bg-primary/10">
                  <Users class="h-5 w-5 text-primary shrink-0" />
                </div>
              </div>
              <p class="mt-2 text-xs text-emerald-600 font-medium flex items-center gap-1">
                <TrendingUp class="h-3 w-3 shrink-0" />
                {{ activeCount }} đang hoạt động
              </p>
            </CardContent>
          </Card>
          <Card class="shadow-sm">
            <CardContent class="pt-5 pb-4">
              <div class="flex items-start justify-between">
                <div>
                  <p class="text-xs font-semibold text-muted-foreground uppercase tracking-wider">Đã kích hoạt</p>
                  <p class="mt-1 text-3xl font-bold text-foreground">
                    {{ staffList.length ? Math.round(activeCount / staffList.length * 100) : 0 }}%
                  </p>
                </div>
                <span class="text-xs font-medium text-emerald-600 bg-emerald-50 px-2 py-0.5 rounded-full">Active</span>
              </div>
              <div class="mt-3 h-1.5 rounded-full bg-muted overflow-hidden">
                <div
                  class="h-full rounded-full bg-emerald-500 transition-colors duration-700"
                  :style="{ width: staffList.length ? `${Math.round(activeCount / staffList.length * 100)}%` : '0%' }"
                />
              </div>
            </CardContent>
          </Card>
          <Card class="shadow-sm">
            <CardContent class="pt-5 pb-4">
              <div class="flex items-start justify-between">
                <div>
                  <p class="text-xs font-semibold text-muted-foreground uppercase tracking-wider">Vô hiệu hóa</p>
                  <p class="mt-1 text-3xl font-bold text-foreground">{{ inactiveCount }}</p>
                </div>
                <div class="flex h-10 w-10 items-center justify-center rounded-xl bg-rose-50">
                  <UserX class="h-5 w-5 text-rose-500 shrink-0" />
                </div>
              </div>
              <p class="mt-2 text-xs text-muted-foreground">tài khoản bị vô hiệu hóa</p>
            </CardContent>
          </Card>
        </div>

        <Card class="shadow-sm">
          <CardHeader class="pb-3 border-b">
            <div class="flex items-start justify-between gap-3 flex-wrap">
              <div>
                <CardTitle class="text-base font-semibold">Danh sách nhân viên</CardTitle>
                <CardDescription class="text-sm mt-0.5">Quản lý và kiểm tra hồ sơ nhân viên</CardDescription>
              </div>
              <div class="flex gap-2">
                <AppButton variant="secondary" size="sm" @click="showImportDialog = true">
                  <Upload class="mr-1.5 h-3.5 w-3.5 shrink-0" />
                  Import
                </AppButton>
                <AppButton variant="primary" size="sm" @click="openCreateModal">
                  <UserPlus class="mr-1.5 h-3.5 w-3.5 shrink-0" />
                  Thêm nhân viên
                </AppButton>
              </div>
            </div>
            <div class="relative mt-3">
              <Search class="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-muted-foreground shrink-0" />
              <AppInput v-model="search" placeholder="Tìm theo tên, email, username..." class="pl-9 h-9 text-sm bg-background border-border" />
            </div>
          </CardHeader>
          <CardContent class="p-0">
            <div v-if="loading" class="py-14 text-center text-muted-foreground">
              <div class="animate-spin mx-auto h-7 w-7 border-4 border-primary border-t-transparent rounded-full mb-3" />
              Đang tải...
            </div>
            <div v-else-if="filteredStaff.length === 0" class="py-16 text-center">
              <Users class="mx-auto h-10 w-10 text-muted-foreground/40 mb-3" />
              <p class="text-sm text-muted-foreground">{{ search ? 'Không tìm thấy kết quả phù hợp' : 'Chưa có nhân viên nào' }}</p>
              <AppButton v-if="!search" variant="ghost" size="sm" class="mt-1" @click="openCreateModal">Thêm nhân viên đầu tiên</AppButton>
            </div>
            <div v-else class="overflow-x-auto">
              <table class="w-full text-sm">
                <thead>
                  <tr class="border-b bg-slate-50/80">
                    <th class="text-left py-3 px-5 font-semibold text-muted-foreground text-xs uppercase tracking-wide">Nhân viên</th>
                    <th class="text-left py-3 px-4 font-semibold text-muted-foreground text-xs uppercase tracking-wide">Tên đăng nhập</th>
                    <th class="text-center py-3 px-4 font-semibold text-muted-foreground text-xs uppercase tracking-wide">Vai trò</th>
                    <th class="text-left py-3 px-4 font-semibold text-muted-foreground text-xs uppercase tracking-wide hidden md:table-cell">Liên hệ</th>
                    <th class="text-center py-3 px-4 font-semibold text-muted-foreground text-xs uppercase tracking-wide">Trạng thái</th>
                    <th class="text-right py-3 px-5 font-semibold text-muted-foreground text-xs uppercase tracking-wide">Thao tác</th>
                  </tr>
                </thead>
                <tbody class="divide-y divide-slate-100">
                  <tr
                    v-for="staff in filteredStaff"
                    :key="staff.id"
                    :class="['transition-colors cursor-pointer group', profileStaff?.id === staff.id ? 'bg-primary/4 hover:bg-primary/6' : 'hover:bg-slate-50/80']"
                    @click="openProfile(staff)"
                  >
                    <td class="py-3.5 px-5">
                      <div class="flex items-center gap-3">
                        <div class="relative shrink-0">
                          <Avatar class="h-9 w-9 ring-2 ring-white shadow-sm">
                            <AvatarImage v-if="staff.avatar_url" :src="staff.avatar_url" alt="" class="object-cover" />
                            <AvatarFallback class="bg-accent text-accent-foreground font-semibold text-xs">
                              {{ getInitials(staff.full_name || staff.email) }}
                            </AvatarFallback>
                          </Avatar>
                          <span v-if="staff.is_active" class="absolute bottom-0 right-0 h-2.5 w-2.5 rounded-full bg-emerald-400 ring-2 ring-white" />
                        </div>
                        <div class="min-w-0">
                          <p class="font-medium text-foreground truncate max-w-[160px]">{{ staff.full_name || 'Chưa có tên' }}</p>
                          <p class="text-xs text-muted-foreground truncate max-w-[160px]">{{ staff.email }}</p>
                        </div>
                      </div>
                    </td>
                    <td class="py-3.5 px-4">
                      <code v-if="staff.username" class="text-xs bg-muted text-muted-foreground px-2 py-0.5 rounded font-mono">@{{ staff.username }}</code>
                      <span v-else class="text-xs text-slate-300">—</span>
                    </td>
                    <td class="py-3.5 px-4 text-center">
                      <Badge variant="outline" class="text-[10px] px-1.5 py-0.5 uppercase">
                        {{ staff.role === 'admin' ? 'Quản trị viên' : staff.role === 'tenant_admin' ? 'Khách thuê' : 'Nhân viên' }}
                      </Badge>
                    </td>
                    <td class="py-3.5 px-4 hidden md:table-cell">
                      <div class="space-y-0.5">
                        <div v-if="staff.phone" class="flex items-center gap-1.5 text-muted-foreground">
                          <Phone class="h-3 w-3 shrink-0" />
                          <span class="text-xs">{{ staff.phone }}</span>
                        </div>
                        <div v-if="staff.address" class="flex items-center gap-1.5 text-muted-foreground">
                          <MapPin class="h-3 w-3 shrink-0" />
                          <span class="text-xs truncate max-w-[140px]">{{ staff.address }}</span>
                        </div>
                        <span v-if="!staff.phone && !staff.address" class="text-xs text-slate-300">—</span>
                      </div>
                    </td>
                    <td class="py-3.5 px-4 text-center">
                      <span :class="['inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full text-xs font-medium', staff.is_active ? 'bg-emerald-50 text-emerald-700' : 'bg-muted text-muted-foreground']">
                        <span class="h-1.5 w-1.5 rounded-full shrink-0" :class="staff.is_active ? 'bg-emerald-500' : 'bg-slate-400'" />
                        {{ staff.is_active ? 'Hoạt động' : 'Vô hiệu' }}
                      </span>
                    </td>
                    <td class="py-3.5 px-5 text-right" @click.stop>
                      <div class="flex items-center justify-end gap-1 opacity-0 group-hover:opacity-100 transition-opacity">
                        <Tooltip>
                          <TooltipTrigger as-child>
                            <Button variant="ghost" size="icon" class="h-7 w-7" @click="openProfile(staff)">
                              <Pencil class="h-3.5 w-3.5" />
                            </Button>
                          </TooltipTrigger>
                          <TooltipContent>Chỉnh sửa trong sidebar</TooltipContent>
                        </Tooltip>
                        <Tooltip v-if="staff.is_active">
                          <TooltipTrigger as-child>
                            <Button variant="ghost" size="icon" class="h-7 w-7 text-rose-500 hover:text-rose-600 hover:bg-rose-50" @click="deactivateStaff(staff)">
                              <ShieldOff class="h-3.5 w-3.5" />
                            </Button>
                          </TooltipTrigger>
                          <TooltipContent>Vô hiệu hóa</TooltipContent>
                        </Tooltip>
                        <Tooltip v-else>
                          <TooltipTrigger as-child>
                            <Button variant="ghost" size="icon" class="h-7 w-7 text-emerald-600 hover:text-emerald-700 hover:bg-emerald-50" @click="reactivateStaff(staff)">
                              <ShieldCheck class="h-3.5 w-3.5" />
                            </Button>
                          </TooltipTrigger>
                          <TooltipContent>Kích hoạt lại</TooltipContent>
                        </Tooltip>
                      </div>
                    </td>
                  </tr>
                </tbody>
              </table>
              <p class="text-xs text-muted-foreground px-5 py-3 border-t">Hiển thị {{ filteredStaff.length }} / {{ staffList.length }} nhân viên</p>
            </div>
          </CardContent>
        </Card>
      </div>

      <Sheet v-model:open="showProfile">
        <SheetContent class="w-[390px] sm:w-[430px] p-0 overflow-y-auto" side="right">
          <form v-if="profileStaff" class="flex flex-col h-full" @submit.prevent="saveProfileEdit">
            <div class="flex items-center px-5 py-4 border-b">
              <h3 class="font-semibold text-foreground">Hồ sơ nhân viên</h3>
            </div>
            <div class="flex-1 overflow-y-auto p-5 space-y-4">
              <div class="flex flex-col items-center text-center pb-4 border-b">
                <div class="relative mb-2 cursor-pointer group" @click="triggerAvatarUpload('edit')">
                  <Avatar class="h-20 w-20 ring-4 ring-white shadow-md">
                    <AvatarImage v-if="editForm.avatar_url" :src="editForm.avatar_url" alt="" class="object-cover" />
                    <AvatarFallback class="bg-accent text-accent-foreground font-bold text-2xl">
                      {{ getInitials(editForm.full_name || editForm.email) }}
                    </AvatarFallback>
                  </Avatar>
                  <div class="absolute inset-0 rounded-full bg-black/25 opacity-0 group-hover:opacity-100 flex items-center justify-center transition-opacity">
                    <Camera v-if="!uploadingAvatar" class="h-5 w-5 text-white" />
                    <div v-else class="h-5 w-5 border-2 border-white border-t-transparent rounded-full animate-spin" />
                  </div>
                  <span class="absolute bottom-1 right-1 h-4 w-4 rounded-full ring-2 ring-white" :class="profileStaff?.is_active ? 'bg-emerald-400' : 'bg-slate-300'" />
                </div>
                <p class="text-xs text-muted-foreground">Nhấn avatar để đổi ảnh</p>
                <input ref="editAvatarInput" type="file" accept="image/*" class="hidden" @change="(e) => handleAvatarChange(e, 'edit')" />
              </div>

              <div class="space-y-3 rounded-lg border p-4 bg-slate-50/50">
                <p class="text-xs font-semibold text-muted-foreground">Thông tin tài khoản</p>
                <div class="space-y-1.5">
                  <Label for="s_email">Email</Label>
                  <AppInput id="s_email" v-model="editForm.email" type="email" placeholder="nhanvien@email.com" disabled class="bg-card" />
                </div>
                <div class="space-y-1.5">
                  <Label for="s_fullname">Họ và tên</Label>
                  <AppInput id="s_fullname" v-model="editForm.full_name" type="text" class="bg-card" placeholder="Nhập họ và tên" />
                </div>
                <div class="space-y-1.5">
                  <Label for="s_username">Tên đăng nhập</Label>
                  <div class="relative">
                    <span class="absolute left-3 top-1/2 -translate-y-1/2 text-muted-foreground text-sm">@</span>
                    <AppInput id="s_username" :model-value="editForm.username" placeholder="username" readonly class="pl-7 font-mono text-sm bg-muted text-muted-foreground" />
                  </div>
                  <p class="text-xs text-muted-foreground">Tên đăng nhập là cố định và không thể chỉnh sửa.</p>
                </div>
              </div>

              <div class="space-y-3 rounded-lg border p-4 bg-slate-50/50">
                <p class="text-xs font-semibold text-muted-foreground">Thông tin liên hệ</p>
                <div class="space-y-1.5">
                  <Label for="s_phone">Số điện thoại</Label>
                  <AppInput id="s_phone" v-model="editForm.phone" type="tel" placeholder="0901 234 567" class="bg-card" />
                </div>
                <div class="space-y-1.5">
                  <Label for="s_address">Địa chỉ</Label>
                  <AppInput id="s_address" v-model="editForm.address" type="text" placeholder="Nhập địa chỉ" class="bg-card" />
                </div>
                <div class="space-y-1.5">
                  <Label for="s_fb">Facebook</Label>
                  <AppInput id="s_fb" v-model="editForm.facebook_url" type="url" placeholder="https://facebook.com/username" class="bg-card" />
                </div>
              </div>

            </div>
            <div class="px-5 py-4 border-t bg-card flex gap-2">
              <Tooltip v-if="profileStaff.role === 'staff'">
                <TooltipTrigger as-child>
                  <AppButton
                    type="button"
                    variant="secondary"
                    size="sm"
                    class="flex-1 h-8 px-3 text-xs text-amber-700 border-amber-200 hover:bg-amber-50"
                    :disabled="savingEdit || resettingPassword"
                    @click="resetPasswordToDefault"
                  >
                    <span v-if="resettingPassword" class="mr-2 h-4 w-4 animate-spin border-2 border-current border-t-transparent rounded-full" />
                    Cấp lại mật khẩu
                  </AppButton>
                </TooltipTrigger>
                <TooltipContent>Reset về mật khẩu mặc định của hệ thống</TooltipContent>
              </Tooltip>
              <Tooltip>
                <TooltipTrigger as-child>
                  <AppButton type="submit" variant="primary" size="sm" class="flex-1 h-8 px-3 text-xs" :loading="savingEdit" :disabled="savingEdit">
                    Lưu thay đổi
                  </AppButton>
                </TooltipTrigger>
                <TooltipContent>Lưu toàn bộ chỉnh sửa</TooltipContent>
              </Tooltip>
            </div>
          </form>
        </SheetContent>
      </Sheet>
    </TooltipProvider>

    <!-- ═══════════════════════════════════════
         Quick Create Dialog (minimal fields)
    ═══════════════════════════════════════ -->
    <Dialog :open="showCreateModal" @update:open="showCreateModal = savingCreate || $event">
      <DialogContent class="sm:max-w-md">
        <template v-if="createdStaff">
          <DialogHeader>
            <DialogTitle>Đã tạo tài khoản nhân viên</DialogTitle>
            <DialogDescription>Mật khẩu chỉ hiển thị lần này. Hãy sao chép để bàn giao cho nhân viên.</DialogDescription>
          </DialogHeader>
          <div class="space-y-2">
            <p class="break-all text-sm">Email đăng nhập <strong>{{ createdStaff.email }}</strong></p>
            <Label for="created-staff-password">Mật khẩu ban đầu</Label>
            <div class="flex items-center gap-2">
              <AppInput id="created-staff-password" :model-value="createdStaff.generated_password" readonly class="min-w-0 flex-1 font-mono" />
              <Button variant="outline" @click="copyStaffPassword">Sao chép</Button>
            </div>
          </div>
          <DialogFooter>
            <Button @click="showCreateModal = false">Đóng</Button>
          </DialogFooter>
        </template>
        <DialogHeader v-if="!createdStaff">
          <DialogTitle>Thêm nhân viên mới</DialogTitle>
          <DialogDescription>Nhập thông tin cơ bản. Bạn có thể bổ sung thêm sau khi tạo.</DialogDescription>
        </DialogHeader>

        <form v-if="!createdStaff" @submit.prevent="saveCreate" class="space-y-4 mt-1">
          <!-- Avatar upload -->
          <div class="flex flex-col items-center gap-2">
            <div
              class="relative cursor-pointer group"
              @click="triggerAvatarUpload('create')"
            >
              <Avatar class="h-20 w-20 ring-4 ring-slate-100 group-hover:ring-primary/30 transition-colors">
                <AvatarImage v-if="createForm.avatar_url" :src="createForm.avatar_url" alt="" class="object-cover" />
                <AvatarFallback class="bg-accent text-accent-foreground font-bold text-2xl">
                  {{ createForm.full_name ? getInitials(createForm.full_name) : '?' }}
                </AvatarFallback>
              </Avatar>
              <div class="absolute inset-0 rounded-full bg-black/30 flex items-center justify-center opacity-0 group-hover:opacity-100 transition-opacity">
                <Camera v-if="!uploadingAvatar" class="h-6 w-6 text-white" />
                <div v-else class="h-5 w-5 border-2 border-white border-t-transparent rounded-full animate-spin" />
              </div>
            </div>
            <p class="text-xs text-muted-foreground">Nhấn để tải ảnh lên</p>
            <input ref="createAvatarInput" type="file" accept="image/*" class="hidden" @change="(e) => handleAvatarChange(e, 'create')" />
          </div>

          <!-- Email -->
          <div class="space-y-1.5">
            <Label for="c-email">Email <span class="text-destructive">*</span></Label>
            <AppInput
              id="c-email"
              v-model="createForm.email"
              type="email"
              placeholder="nhanvien@email.com"
              required
              @input="onCreateEmailInput"
            />
          </div>

          <!-- Full name -->
          <div class="space-y-1.5">
            <Label for="c-name">Họ và tên</Label>
            <AppInput
              id="c-name"
              v-model="createForm.full_name"
              type="text"
              placeholder="Nguyễn Văn A"
              @input="onCreateNameInput"
            />
          </div>

          <!-- Username (auto-generated, editable) -->
          <div class="space-y-1.5">
            <Label for="c-username">Tên đăng nhập</Label>
            <div class="relative">
              <span class="absolute left-3 top-1/2 -translate-y-1/2 text-muted-foreground text-sm select-none">@</span>
              <AppInput
                id="c-username"
                :model-value="createForm.username"
                readonly
                class="pl-7 font-mono text-sm bg-muted text-muted-foreground"
                placeholder="nguyenvana"
              />
            </div>
            <p class="text-xs text-muted-foreground">Tên đăng nhập được tạo tự động và không thể chỉnh sửa.</p>
          </div>

          <!-- Initial password notice -->
          <div class="flex items-start gap-2.5 rounded-lg bg-blue-50 border border-blue-100 p-3 text-xs text-blue-700">
            <Info class="h-4 w-4 mt-0.5 shrink-0 text-blue-500" />
            <div>
              <p class="font-semibold">Mật khẩu ban đầu</p>
              <p class="text-blue-600 mt-0.5">Hệ thống sẽ tạo và hiển thị mật khẩu sau khi lưu. Nhân viên nên đổi mật khẩu sau lần đăng nhập đầu tiên.</p>
            </div>
          </div>

          <DialogFooter class="gap-2 sm:gap-0 pt-1">
            <AppButton type="button" variant="secondary" size="sm" class="h-8 px-3 text-xs" :disabled="savingCreate" @click="showCreateModal = false">Hủy</AppButton>
            <AppButton type="submit" variant="primary" size="sm" class="h-8 px-3 text-xs" :loading="savingCreate" :disabled="savingCreate">
              Tạo nhân viên
            </AppButton>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>


    <!-- ═══════════════════════════════════════
         Import Dialog
    ═══════════════════════════════════════ -->
    <Dialog v-model:open="showImportDialog">
      <DialogContent class="sm:max-w-md">
        <DialogHeader>
          <DialogTitle>Import nhân viên từ Excel</DialogTitle>
          <DialogDescription>
            File CSV/Excel cần cột <strong>email</strong>, <strong>full_name</strong>.
            Tùy chọn: username, phone, address, facebook_url.
          </DialogDescription>
        </DialogHeader>
        <div class="space-y-4">
          <div
            class="border-2 border-dashed rounded-lg p-6 text-center cursor-pointer hover:bg-background transition-colors"
            @click="excelFileInput?.click()"
            @dragover.prevent
            @drop.prevent="handleFileDrop"
          >
            <FileSpreadsheet class="h-10 w-10 mx-auto text-muted-foreground mb-2" />
            <p class="text-sm text-muted-foreground">
              Kéo thả hoặc <span class="text-primary font-medium">nhấn để chọn file</span>
            </p>
            <p class="text-xs text-muted-foreground mt-1">Chấp nhận .xlsx, .csv</p>
            <input ref="excelFileInput" type="file" accept=".xlsx,.csv" class="hidden" @change="handleFileSelect" />
          </div>
          <div v-if="importFile" class="flex items-center gap-2 p-3 bg-muted/50 rounded-lg text-sm">
            <FileSpreadsheet class="h-4 w-4 text-green-600 shrink-0" />
            <span class="truncate flex-1">{{ importFile.name }}</span>
            <button @click="importFile = null"><X class="h-4 w-4 text-muted-foreground" /></button>
          </div>
          <div v-if="importResults.length > 0" class="space-y-1 max-h-48 overflow-y-auto">
            <div
              v-for="(r, i) in importResults"
              :key="i"
              :class="['flex items-start gap-2 text-xs p-2 rounded', r.success ? 'bg-green-50 text-green-700' : 'bg-red-50 text-red-700']"
            >
              <CheckCircle2 v-if="r.success" class="h-3.5 w-3.5 shrink-0 mt-0.5" />
              <AlertCircle v-else class="h-3.5 w-3.5 shrink-0 mt-0.5" />
              <span>{{ r.message }}</span>
            </div>
          </div>
        </div>
        <DialogFooter>
          <AppButton variant="secondary" size="sm" class="h-8 px-3 text-xs" @click="showImportDialog = false; importFile = null; importResults = []">Đóng</AppButton>
          <AppButton variant="primary" size="sm" class="h-8 px-3 text-xs" :loading="importing" :disabled="!importFile || importing" @click="processImport">
            Import
          </AppButton>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  </SettingsLayout>
</template>

<script setup lang="ts">
import {
  computed,
  nextTick,
  onMounted,
  ref,
  watch,
} from 'vue';

import {
  AlertCircle,
  Camera,
  CheckCircle2,
  FileSpreadsheet,
  Info,
  MapPin,
  Pencil,
  Phone,
  Search,
  ShieldCheck,
  ShieldOff,
  TrendingUp,
  Upload,
  UserPlus,
  Users,
  UserX,
  X,
} from 'lucide-vue-next';
import { toast } from 'vue-sonner';

import {
  AppButton,
  AppInput,
} from '@/components/base';
import {
  Avatar,
  AvatarFallback,
  AvatarImage,
} from '@/components/ui/avatar';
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
import { Label } from '@/components/ui/label';
import {
  Sheet,
  SheetContent,
} from '@/components/ui/sheet';
import {
  Tooltip,
  TooltipContent,
  TooltipProvider,
  TooltipTrigger,
} from '@/components/ui/tooltip';
import { confirmDialog } from '@/lib/confirm-dialog';
import apiClient from '@/services/api';

import SettingsLayout from '../SettingsLayout.vue';

// ---------------------------------------------------------------------------
// Types
// ---------------------------------------------------------------------------

interface Staff {
  id: string
  email: string
  username: string | null
  full_name: string | null
  role: string
  is_active: boolean
  phone: string | null
  address: string | null
  facebook_url: string | null
  avatar_url: string | null
}

interface ImportResult { success: boolean; message: string }
type StaffCredentials = Pick<Staff, 'email'> & { generated_password: string }

// ---------------------------------------------------------------------------
// State
// ---------------------------------------------------------------------------

const loading = ref(true)
const savingCreate = ref(false)
const savingEdit = ref(false)
const resettingPassword = ref(false)
const importing = ref(false)
const uploadingAvatar = ref(false)

const staffList = ref<Staff[]>([])
const search = ref('')

// Profile sheet
const showProfile = ref(false)
const profileStaff = ref<Staff | null>(null)

// Quick create dialog
const showCreateModal = ref(false)
const createdStaff = ref<StaffCredentials | null>(null)
const createAvatarInput = ref<HTMLInputElement | null>(null)
const createForm = ref({
  email: '',
  full_name: '',
  username: '',
  avatar_url: '',
})

// Profile edit (single sidebar)
const editAvatarInput = ref<HTMLInputElement | null>(null)
const editForm = ref({
  email: '',
  full_name: '',
  username: '',
  avatar_url: '',
  phone: '',
  address: '',
  facebook_url: '',
})

// Import
const showImportDialog = ref(false)
const importFile = ref<File | null>(null)
const importResults = ref<ImportResult[]>([])
const excelFileInput = ref<HTMLInputElement | null>(null)

// ---------------------------------------------------------------------------
// Computed
// ---------------------------------------------------------------------------

const activeCount = computed(() => staffList.value.filter((s) => s.is_active).length)
const inactiveCount = computed(() => staffList.value.filter((s) => !s.is_active).length)

const filteredStaff = computed(() => {
  const q = search.value.toLowerCase().trim()
  if (!q) return staffList.value
  return staffList.value.filter(
    (s) =>
      (s.full_name || '').toLowerCase().includes(q) ||
      s.email.toLowerCase().includes(q) ||
      (s.username || '').toLowerCase().includes(q) ||
      (s.phone || '').includes(q),
  )
})

// ---------------------------------------------------------------------------
// Username slugify (mirrors backend)
// ---------------------------------------------------------------------------

function slugify(text: string): string {
  return (
    text
      .normalize('NFD')
      .replace(/[\u0300-\u036f]/g, '')
      .replace(/đ/gi, 'd')
      .toLowerCase()
      .replace(/[^a-z0-9]/g, '') || 'user'
  )
}

function autoUsername(name: string, email: string): string {
  return slugify(name || email.split('@')[0] || '')
}

// ---------------------------------------------------------------------------
// Avatar upload helper
// ---------------------------------------------------------------------------

function triggerAvatarUpload(mode: 'create' | 'edit') {
  if (mode === 'create') createAvatarInput.value?.click()
  else editAvatarInput.value?.click()
}

async function handleAvatarChange(event: Event, mode: 'create' | 'edit') {
  const file = (event.target as HTMLInputElement).files?.[0]
  if (!file) return

  uploadingAvatar.value = true
  try {
    const formData = new FormData()
    formData.append('file', file)
    const res = await apiClient.post('/uploads/image', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    })
    const url: string = res.data.url
    if (mode === 'create') createForm.value.avatar_url = url
    else editForm.value.avatar_url = url
    toast.success('Đã tải ảnh lên thành công')
  } catch {
    toast.error('Không thể tải ảnh lên. Vui lòng thử lại.')
  } finally {
    uploadingAvatar.value = false
    // Reset input so the same file can be re-selected
    if (mode === 'create' && createAvatarInput.value) createAvatarInput.value.value = ''
    if (mode === 'edit' && editAvatarInput.value) editAvatarInput.value.value = ''
  }
}

// ---------------------------------------------------------------------------
// Helpers
// ---------------------------------------------------------------------------

function getInitials(name: string): string {
  return name
    .split(' ')
    .map((n) => n[0])
    .join('')
    .toUpperCase()
    .slice(0, 2)
}

// ---------------------------------------------------------------------------
// Data loading
// ---------------------------------------------------------------------------

async function loadStaff() {
  loading.value = true
  try {
    const res = await apiClient.get('/staff/')
    staffList.value = res.data
    if (profileStaff.value) {
      profileStaff.value = staffList.value.find((s) => s.id === profileStaff.value!.id) ?? null
      if (!profileStaff.value) showProfile.value = false
    }
  } catch {
    toast.error('Không thể tải danh sách nhân viên')
  } finally {
    loading.value = false
  }
}

// ---------------------------------------------------------------------------
// Profile sheet
// ---------------------------------------------------------------------------

function openProfile(staff: Staff) {
  if (profileStaff.value?.id === staff.id && showProfile.value) {
    showProfile.value = false
    return
  }
  profileStaff.value = staff
  editForm.value = {
    email: staff.email,
    full_name: staff.full_name || '',
    username: staff.username || '',
    avatar_url: staff.avatar_url || '',
    phone: staff.phone || '',
    address: staff.address || '',
    facebook_url: staff.facebook_url || '',
  }
  showProfile.value = true
}

// ---------------------------------------------------------------------------
// Quick Create
// ---------------------------------------------------------------------------

watch(showCreateModal, (open) => {
  if (open) createForm.value = { email: '', full_name: '', username: '', avatar_url: '' }
  else createdStaff.value = null
})

function onCreateNameInput() {
  createForm.value.username = autoUsername(createForm.value.full_name, createForm.value.email)
}
function onCreateEmailInput() {
  if (!createForm.value.full_name) {
    createForm.value.username = autoUsername('', createForm.value.email)
  }
}

function openCreateModal() {
  showCreateModal.value = true
}

async function saveCreate() {
  if (savingCreate.value) return
  savingCreate.value = true
  try {
    const { data } = await apiClient.post<StaffCredentials>('/staff/', {
      email: createForm.value.email,
      full_name: createForm.value.full_name || null,
      username: createForm.value.username || undefined,
      avatar_url: createForm.value.avatar_url || null,
      generate_password: true,
    })
    createdStaff.value = { email: data.email, generated_password: data.generated_password }
    await nextTick()
    document.getElementById('created-staff-password')?.focus()
    await loadStaff()
  } catch (err: unknown) {
    const e = err as { response?: { data?: { detail?: string } } }
    toast.error(e.response?.data?.detail || 'Lỗi khi tạo nhân viên')
  } finally {
    savingCreate.value = false
  }
}

async function copyStaffPassword() {
  if (!createdStaff.value) return
  try {
    await navigator.clipboard.writeText(createdStaff.value.generated_password)
    toast.success('Đã sao chép mật khẩu')
  } catch {
    toast.error('Không thể sao chép tự động. Hãy chọn và sao chép mật khẩu trong ô.')
  }
}

async function saveProfileEdit() {
  if (!profileStaff.value?.id) return
  savingEdit.value = true
  try {
    const data: Record<string, unknown> = {
      full_name: editForm.value.full_name || null,
      phone: editForm.value.phone || null,
      address: editForm.value.address || null,
      facebook_url: editForm.value.facebook_url || null,
      avatar_url: editForm.value.avatar_url || null,
    }
    await apiClient.put(`/staff/${profileStaff.value.id}`, data)

    const updatedStaff: Staff = {
      ...profileStaff.value,
      full_name: editForm.value.full_name || null,
      phone: editForm.value.phone || null,
      address: editForm.value.address || null,
      facebook_url: editForm.value.facebook_url || null,
      avatar_url: editForm.value.avatar_url || null,
    }

    const staffIndex = staffList.value.findIndex((s) => s.id === updatedStaff.id)
    if (staffIndex !== -1) {
      staffList.value.splice(staffIndex, 1, updatedStaff)
    }
    profileStaff.value = updatedStaff

    toast.success('Đã cập nhật thông tin nhân viên')
  } catch (err: unknown) {
    const e = err as { response?: { data?: { detail?: string } } }
    toast.error(e.response?.data?.detail || 'Lỗi khi lưu thông tin')
  } finally {
    savingEdit.value = false
  }
}

async function resetPasswordToDefault() {
  if (!profileStaff.value?.id) return
  const confirmed = await confirmDialog({
    title: 'Cấp lại mật khẩu',
    message: `Cấp lại mật khẩu mặc định cho ${profileStaff.value.full_name || profileStaff.value.email}?`,
    confirmText: 'Cấp lại',
  })
  if (!confirmed) return
  resettingPassword.value = true
  try {
    await apiClient.post(`/staff/${profileStaff.value.id}/reset-password`)
    toast.success('Đã cấp lại mật khẩu mặc định')
  } catch (err: unknown) {
    const e = err as { response?: { data?: { detail?: string } } }
    toast.error(e.response?.data?.detail || 'Không thể cấp lại mật khẩu')
  } finally {
    resettingPassword.value = false
  }
}

// ---------------------------------------------------------------------------
// Deactivate / Reactivate
// ---------------------------------------------------------------------------

async function deactivateStaff(staff: Staff) {
  const confirmed = await confirmDialog({
    title: 'Vô hiệu hóa tài khoản',
    message: `Vô hiệu hóa tài khoản của ${staff.full_name || staff.email}?`,
    confirmText: 'Vô hiệu hóa',
    destructive: true,
  })
  if (!confirmed) return
  try {
    await apiClient.delete(`/staff/${staff.id}`)
    toast.success('Đã vô hiệu hóa nhân viên')
    showProfile.value = false
    await loadStaff()
  } catch {
    toast.error('Không thể vô hiệu hóa nhân viên')
  }
}

async function reactivateStaff(staff: Staff) {
  try {
    await apiClient.put(`/staff/${staff.id}`, { is_active: true })
    toast.success('Đã kích hoạt lại nhân viên')
    showProfile.value = false
    await loadStaff()
  } catch {
    toast.error('Không thể kích hoạt lại nhân viên')
  }
}

// ---------------------------------------------------------------------------
// Import
// ---------------------------------------------------------------------------

function handleFileSelect(event: Event) {
  const target = event.target as HTMLInputElement
  if (target.files?.[0]) importFile.value = target.files[0]
}

function handleFileDrop(event: DragEvent) {
  const file = event.dataTransfer?.files?.[0]
  if (file) importFile.value = file
}

async function processImport() {
  if (!importFile.value) return
  importing.value = true
  importResults.value = []
  try {
    const text = await importFile.value.text()
    const lines = text.split('\n').map((l) => l.trim()).filter(Boolean)
    if (lines.length < 2) { toast.error('File không có dữ liệu'); return }

    const headers = lines[0]!.split(',').map((h) => h.trim().replace(/"/g, '').toLowerCase())
    const emailIdx = headers.indexOf('email')
    const nameIdx = headers.indexOf('full_name')
    const usernameIdx = headers.indexOf('username')
    const phoneIdx = headers.indexOf('phone')
    const addrIdx = headers.indexOf('address')
    const fbIdx = headers.indexOf('facebook_url')

    if (emailIdx === -1 || nameIdx === -1) { toast.error('File cần có cột email và full_name'); return }

    const results: ImportResult[] = []
    for (let i = 1; i < lines.length; i++) {
      const cols = lines[i]!.split(',').map((c) => c.trim().replace(/"/g, ''))
      const email = cols[emailIdx]; const fullName = cols[nameIdx]
      if (!email || !fullName) continue
      try {
        await apiClient.post('/staff/', {
          email, full_name: fullName,
          username: usernameIdx !== -1 ? cols[usernameIdx] || undefined : undefined,
          phone: phoneIdx !== -1 ? cols[phoneIdx] || null : null,
          address: addrIdx !== -1 ? cols[addrIdx] || null : null,
          facebook_url: fbIdx !== -1 ? cols[fbIdx] || null : null,
        })
        results.push({ success: true, message: `✓ ${fullName} (${email})` })
      } catch (err: unknown) {
        const e = err as { response?: { data?: { detail?: string } } }
        results.push({ success: false, message: `✗ ${email}: ${e.response?.data?.detail || 'Lỗi'}` })
      }
    }
    importResults.value = results
    toast.success(`Import hoàn tất: ${results.filter((r) => r.success).length}/${results.length} nhân viên`)
    await loadStaff()
  } catch { toast.error('Lỗi đọc file') }
  finally { importing.value = false }
}

onMounted(loadStaff)
</script>
