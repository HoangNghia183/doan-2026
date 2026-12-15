<template>
  <SettingsLayout title="Hồ sơ cá nhân">
    <div class="space-y-6">
      <!-- Avatar + Identity Hero -->
      <AppCard>
        <div class="flex flex-col sm:flex-row items-center gap-6 p-6">
          <!-- Avatar upload zone -->
          <div class="relative group">
            <div
              class="h-24 w-24 rounded-full ring-4 ring-[#0D47A1]/10 overflow-hidden bg-muted shrink-0"
            >
              <img
                v-if="profileForm.avatar_url"
                :src="profileForm.avatar_url"
                alt="Ảnh đại diện"
                class="h-full w-full object-cover"
              />
              <div v-else class="flex h-full w-full items-center justify-center bg-[#0D47A1]/5">
                <span class="text-2xl font-bold text-primary">
                  {{ getInitials(profileForm.full_name || user?.email || '') }}
                </span>
              </div>
            </div>

            <!-- Upload overlay -->
            <label
              class="absolute inset-0 flex cursor-pointer items-center justify-center rounded-full bg-black/40 opacity-0 transition-opacity group-hover:opacity-100"
            >
              <Camera v-if="!uploadingAvatar" class="h-5 w-5 text-white" />
              <Loader2 v-else class="h-5 w-5 text-white animate-spin" />
              <input
                type="file"
                accept="image/jpeg,image/png,image/webp,image/gif"
                class="hidden"
                :disabled="uploadingAvatar"
                @change="handleAvatarUpload"
              />
            </label>

            <!-- Remove button -->
            <button
              v-if="profileForm.avatar_url && !uploadingAvatar"
              type="button"
              class="absolute -top-1 -right-1 flex h-6 w-6 items-center justify-center rounded-full bg-red-500 text-white shadow-md transition-transform hover:scale-110"
              @click="removeAvatar"
            >
              <X class="h-3 w-3" />
            </button>
          </div>

          <!-- Info -->
          <div class="min-w-0 text-center sm:text-left">
            <h3 class="text-xl font-bold text-foreground font-manrope">
              {{ profileForm.full_name || user?.email || 'Tên người dùng' }}
            </h3>
            <p class="mt-0.5 text-sm text-muted-foreground">{{ user?.email }}</p>
            <span
              :class="[
                'mt-2 inline-flex items-center gap-1.5 rounded-full px-3 py-1 text-xs font-semibold',
                user?.role === 'admin'
                  ? 'bg-[#0D47A1]/10 text-primary'
                  : 'bg-muted text-muted-foreground',
              ]"
            >
              <span
                :class="[
                  'h-1.5 w-1.5 rounded-full',
                  user?.role === 'admin' ? 'bg-primary' : 'bg-slate-400',
                ]"
              />
              {{ user?.role === 'admin' ? 'Quản trị viên' : user?.role === 'tenant_admin' ? 'Khách thuê' : 'Nhân viên' }}
            </span>
          </div>
        </div>
      </AppCard>

      <!-- Personal info form -->
      <AppCard>
        <div class="flex items-center gap-3 mb-5">
          <AppIconWrapper color="blue" size="md" rounded="lg">
            <UserCircle class="w-4 h-4" />
          </AppIconWrapper>
          <div>
            <h3 class="text-base font-semibold text-foreground font-manrope">Thông tin cá nhân</h3>
            <p class="text-xs text-muted-foreground">Cập nhật tên, liên hệ và mạng xã hội</p>
          </div>
        </div>

        <form @submit.prevent="saveProfile" class="space-y-4">
          <div class="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div class="space-y-1.5">
              <label class="text-xs font-semibold text-muted-foreground uppercase tracking-wider font-manrope">
                Họ và tên
              </label>
              <AppInput
                v-model="profileForm.full_name"
                placeholder="Nguyễn Văn A"
              />
            </div>
            <div class="space-y-1.5">
              <label class="text-xs font-semibold text-muted-foreground uppercase tracking-wider font-manrope">
                Số điện thoại
              </label>
              <AppInput
                v-model="profileForm.phone"
                type="tel"
                placeholder="0901 234 567"
              />
            </div>
          </div>

          <div class="space-y-1.5">
            <label class="text-xs font-semibold text-muted-foreground uppercase tracking-wider font-manrope">
              Địa chỉ
            </label>
            <AppInput
              v-model="profileForm.address"
              placeholder="Địa chỉ của bạn"
            />
          </div>

          <div class="space-y-1.5">
            <label class="text-xs font-semibold text-muted-foreground uppercase tracking-wider font-manrope">
              Facebook
            </label>
            <AppInput
              v-model="profileForm.facebook_url"
              type="url"
              placeholder="https://facebook.com/username"
            />
          </div>

          <div class="flex justify-end">
            <AppButton type="submit" variant="primary" :loading="savingProfile">
              <Save v-if="!savingProfile" class="w-4 h-4" />
              Lưu thông tin
            </AppButton>
          </div>
        </form>
      </AppCard>

      <!-- Change Password -->
      <AppCard>
        <div class="flex items-center gap-3 mb-5">
          <AppIconWrapper color="orange" size="md" rounded="lg">
            <Lock class="w-4 h-4" />
          </AppIconWrapper>
          <div>
            <h3 class="text-base font-semibold text-foreground font-manrope">Đổi mật khẩu</h3>
            <p class="text-xs text-muted-foreground">Thay đổi mật khẩu đăng nhập của bạn</p>
          </div>
        </div>

        <form @submit.prevent="changePassword" class="space-y-4">
          <div class="space-y-1.5">
            <label class="text-xs font-semibold text-muted-foreground uppercase tracking-wider font-manrope">
              Mật khẩu hiện tại
            </label>
            <div class="relative">
              <AppInput
                v-model="passwordForm.current_password"
                :type="showCurrentPwd ? 'text' : 'password'"
                placeholder="••••••••"
                class="pr-10"
              />
              <button
                type="button"
                class="absolute right-3 top-1/2 -translate-y-1/2 text-muted-foreground hover:text-muted-foreground transition-colors"
                @click="showCurrentPwd = !showCurrentPwd"
              >
                <Eye v-if="!showCurrentPwd" class="h-4 w-4" />
                <EyeOff v-else class="h-4 w-4" />
              </button>
            </div>
          </div>

          <div class="space-y-1.5">
            <label class="text-xs font-semibold text-muted-foreground uppercase tracking-wider font-manrope">
              Mật khẩu mới
            </label>
            <div class="relative">
              <AppInput
                v-model="passwordForm.new_password"
                :type="showNewPwd ? 'text' : 'password'"
                placeholder="••••••••"
                class="pr-10"
              />
              <button
                type="button"
                class="absolute right-3 top-1/2 -translate-y-1/2 text-muted-foreground hover:text-muted-foreground transition-colors"
                @click="showNewPwd = !showNewPwd"
              >
                <Eye v-if="!showNewPwd" class="h-4 w-4" />
                <EyeOff v-else class="h-4 w-4" />
              </button>
            </div>
          </div>

          <div class="space-y-1.5">
            <label class="text-xs font-semibold text-muted-foreground uppercase tracking-wider font-manrope">
              Xác nhận mật khẩu mới
            </label>
            <div class="relative">
              <AppInput
                v-model="passwordForm.confirm_password"
                :type="showConfirmPwd ? 'text' : 'password'"
                placeholder="••••••••"
                class="pr-10"
                :class="passwordMismatch ? '!border-red-400 !ring-red-200' : ''"
              />
              <button
                type="button"
                class="absolute right-3 top-1/2 -translate-y-1/2 text-muted-foreground hover:text-muted-foreground transition-colors"
                @click="showConfirmPwd = !showConfirmPwd"
              >
                <Eye v-if="!showConfirmPwd" class="h-4 w-4" />
                <EyeOff v-else class="h-4 w-4" />
              </button>
            </div>
            <p v-if="passwordMismatch" class="text-xs text-red-500 font-medium">Mật khẩu không khớp</p>
          </div>

          <!-- Password strength -->
          <div v-if="passwordForm.new_password" class="space-y-1.5">
            <div class="flex gap-1">
              <div
                v-for="i in 4"
                :key="i"
                :class="['h-1.5 flex-1 rounded-full transition-colors', strengthColor(i)]"
              />
            </div>
            <p class="text-xs text-muted-foreground">{{ strengthLabel }}</p>
          </div>

          <div class="flex justify-end">
            <AppButton
              type="submit"
              variant="secondary"
              :loading="savingPassword"
              :disabled="passwordMismatch"
            >
              <Lock v-if="!savingPassword" class="w-4 h-4" />
              Đổi mật khẩu
            </AppButton>
          </div>
        </form>
      </AppCard>
    </div>
  </SettingsLayout>
</template>

<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { toast } from 'vue-sonner'
import { Camera, Eye, EyeOff, Loader2, Lock, Save, UserCircle, X } from 'lucide-vue-next'

import { AppButton, AppCard, AppIconWrapper, AppInput } from '@/components/base'
import SettingsLayout from '../SettingsLayout.vue'
import apiClient from '@/services/api'

interface UserInfo {
  id: string
  email: string
  full_name: string | null
  role: string
  phone: string | null
  address: string | null
  facebook_url: string | null
  avatar_url: string | null
}

const user = ref<UserInfo | null>(null)
const savingProfile = ref(false)
const savingPassword = ref(false)
const uploadingAvatar = ref(false)
const showCurrentPwd = ref(false)
const showNewPwd = ref(false)
const showConfirmPwd = ref(false)

const profileForm = ref({
  full_name: '',
  phone: '',
  address: '',
  facebook_url: '',
  avatar_url: '',
})

const passwordForm = ref({
  current_password: '',
  new_password: '',
  confirm_password: '',
})

const passwordMismatch = computed(
  () =>
    passwordForm.value.confirm_password.length > 0 &&
    passwordForm.value.new_password !== passwordForm.value.confirm_password,
)

function passwordStrength(pwd: string): number {
  let score = 0
  if (pwd.length >= 8) score++
  if (/[A-Z]/.test(pwd)) score++
  if (/[0-9]/.test(pwd)) score++
  if (/[^A-Za-z0-9]/.test(pwd)) score++
  return score
}

const strengthLabel = computed(() => {
  const s = passwordStrength(passwordForm.value.new_password)
  if (s <= 1) return 'Rất yếu'
  if (s === 2) return 'Yếu'
  if (s === 3) return 'Trung bình'
  return 'Mạnh'
})

function strengthColor(index: number): string {
  const s = passwordStrength(passwordForm.value.new_password)
  if (index > s) return 'bg-slate-200'
  if (s <= 1) return 'bg-red-500'
  if (s === 2) return 'bg-orange-400'
  if (s === 3) return 'bg-yellow-400'
  return 'bg-green-500'
}

function getInitials(name: string): string {
  return name
    .split(' ')
    .map((n) => n[0])
    .join('')
    .toUpperCase()
    .slice(0, 2)
}

// ── Avatar upload via Cloudinary ──
async function handleAvatarUpload(event: Event) {
  const input = event.target as HTMLInputElement
  const file = input.files?.[0]
  if (!file) return

  if (file.size > 10 * 1024 * 1024) {
    toast.error('Ảnh quá lớn. Tối đa 10MB')
    return
  }

  uploadingAvatar.value = true
  try {
    const formData = new FormData()
    formData.append('file', file)

    const { data } = await apiClient.post('/uploads/image', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    })

    profileForm.value.avatar_url = data.url

    // Auto-save avatar immediately
    await apiClient.put('/auth/me', {
      full_name: profileForm.value.full_name || null,
      phone: profileForm.value.phone || null,
      address: profileForm.value.address || null,
      facebook_url: profileForm.value.facebook_url || null,
      avatar_url: data.url,
    })

    toast.success('Đã cập nhật ảnh đại diện')
  } catch {
    toast.error('Không thể tải ảnh lên. Vui lòng thử lại.')
  } finally {
    uploadingAvatar.value = false
    input.value = ''
  }
}

function removeAvatar() {
  profileForm.value.avatar_url = ''
  // Will be saved when user clicks "Lưu thông tin"
  toast.info('Đã xóa ảnh đại diện. Nhấn "Lưu thông tin" để áp dụng.')
}

// ── Profile CRUD ──
const loadProfile = async () => {
  try {
    const response = await apiClient.get('/auth/me')
    const data = response.data as UserInfo
    user.value = data
    profileForm.value = {
      full_name: data.full_name || '',
      phone: data.phone || '',
      address: data.address || '',
      facebook_url: data.facebook_url || '',
      avatar_url: data.avatar_url || '',
    }
  } catch {
    toast.error('Không thể tải thông tin hồ sơ')
  }
}

const saveProfile = async () => {
  savingProfile.value = true
  try {
    const response = await apiClient.put('/auth/me', {
      full_name: profileForm.value.full_name || null,
      phone: profileForm.value.phone || null,
      address: profileForm.value.address || null,
      facebook_url: profileForm.value.facebook_url || null,
      avatar_url: profileForm.value.avatar_url || null,
    })
    user.value = response.data
    toast.success('Đã cập nhật thông tin cá nhân')
  } catch (error: unknown) {
    const err = error as { response?: { data?: { detail?: string } } }
    toast.error(err.response?.data?.detail || 'Lỗi khi lưu thông tin')
  } finally {
    savingProfile.value = false
  }
}

const changePassword = async () => {
  if (passwordMismatch.value) return
  if (!passwordForm.value.current_password || !passwordForm.value.new_password) {
    toast.error('Vui lòng điền đầy đủ thông tin')
    return
  }
  if (passwordForm.value.new_password.length < 8) {
    toast.error('Mật khẩu mới phải có ít nhất 8 ký tự')
    return
  }

  savingPassword.value = true
  try {
    await apiClient.post('/auth/change-password', {
      current_password: passwordForm.value.current_password,
      new_password: passwordForm.value.new_password,
    })
    toast.success('Đã đổi mật khẩu thành công')
    passwordForm.value = { current_password: '', new_password: '', confirm_password: '' }
  } catch (error: unknown) {
    const err = error as { response?: { data?: { detail?: string } } }
    toast.error(err.response?.data?.detail || 'Lỗi khi đổi mật khẩu')
  } finally {
    savingPassword.value = false
  }
}

onMounted(loadProfile)
</script>
