<script setup lang="ts">
import {
  computed,
  ref,
} from 'vue';

import {
  AlertCircle,
  Building,
  CheckCircle,
  Eye,
  EyeOff,
  Loader2,
  Lock,
  Mail,
  MessageCircle,
  ShieldCheck,
  User,
  UserPlus,
} from 'lucide-vue-next';
import { useForm } from 'vee-validate';
import { useRouter } from 'vue-router';
import { z } from 'zod';

import { AppButton } from '@/components/base';
import {
  Alert,
  AlertDescription,
  AlertTitle,
} from '@/components/ui/alert';
import {
  Card,
  CardContent,
} from '@/components/ui/card';
import { Checkbox } from '@/components/ui/checkbox';
import {
  FormControl,
  FormDescription,
  FormField,
  FormItem,
  FormLabel,
  FormMessage,
} from '@/components/ui/form';
import { Input } from '@/components/ui/input';
import apiClient from '@/services/api';
import { toTypedSchema } from '@vee-validate/zod';

import AuthHeroPanel from './AuthHeroPanel.vue';
import AuthLayout from './AuthLayout.vue';

const router = useRouter()

const formSchema = toTypedSchema(
  z.object({
    fullName: z.string().optional(),
    email: z
      .string({ required_error: 'Vui lòng nhập email' })
      .email('Vui lòng nhập địa chỉ email hợp lệ'),
    organizationName: z.string().optional(),
    password: z
      .string({ required_error: 'Vui lòng nhập mật khẩu' })
      .min(8, 'Mật khẩu phải có ít nhất 8 ký tự'),
    confirmPassword: z.string({ required_error: 'Vui lòng xác nhận mật khẩu' }),
    acceptTerms: z.boolean().refine((val) => val === true, 'Bạn phải đồng ý với điều khoản'),
  }).refine((data) => data.password === data.confirmPassword, {
    message: 'Mật khẩu xác nhận không khớp',
    path: ['confirmPassword'],
  })
)

const { handleSubmit, isSubmitting, values } = useForm({
  validationSchema: formSchema,
  initialValues: {
    fullName: '', email: '', organizationName: '',
    password: '', confirmPassword: '', acceptTerms: false,
  },
})

const showPassword = ref(false)
const error = ref('')
const success = ref(false)

const passwordStrength = computed(() => {
  const pwd = values.password || ''
  if (!pwd) return 0
  let strength = 0
  if (pwd.length >= 8) strength++
  if (/[a-z]/.test(pwd) && /[A-Z]/.test(pwd)) strength++
  if (/\d/.test(pwd)) strength++
  if (/[^a-zA-Z0-9]/.test(pwd)) strength++
  return strength
})

const strengthColors: Record<number, string> = {
  1: 'bg-red-500', 2: 'bg-amber-500', 3: 'bg-emerald-500', 4: 'bg-emerald-600',
}
const strengthLabels: Record<number, string> = {
  1: 'Yếu', 2: 'Trung bình', 3: 'Tốt', 4: 'Mạnh',
}

const onSubmit = handleSubmit(async (formValues) => {
  error.value = ''
  success.value = false
  try {
    await apiClient.post('/auth/register', {
      email: formValues.email,
      password: formValues.password,
      full_name: formValues.fullName || undefined,
      organization_name: formValues.organizationName || undefined,
    })
    success.value = true
    setTimeout(() => router.push('/login'), 2000)
  } catch (err: unknown) {
    const axiosError = err as { response?: { data?: { detail?: string } } }
    error.value = axiosError.response?.data?.detail || 'Đăng ký thất bại. Vui lòng thử lại.'
  }
})
</script>

<template>
  <AuthLayout>
    <template #hero>
      <AuthHeroPanel>
        <template #description>
          <p class="max-w-[43ch] text-sm leading-6 text-muted-foreground">Theo dõi câu hỏi, tiếp nhận khi khách cần nhân viên và kiểm tra các mốc xử lý của cửa hàng.</p>
        </template>
      </AuthHeroPanel>
    </template>

    <template #mobile-logo>
      <div class="mb-8 flex items-center justify-center gap-3 lg:hidden">
        <div class="flex h-10 w-10 items-center justify-center rounded-xl bg-primary">
          <MessageCircle class="h-6 w-6 text-white shrink-0" />
        </div>
        <span class="text-xl font-bold text-foreground">AI Chatbot</span>
      </div>
    </template>

    <div class="mb-6">
      <h2 class="text-2xl font-bold text-foreground">Tạo tài khoản</h2>
      <p class="mt-2 text-muted-foreground">Điền thông tin để tạo tài khoản AI Chatbot</p>
    </div>

    <Card class="border-border shadow-none">
      <CardContent class="pt-6">
        <form class="space-y-4" @submit="onSubmit">
          <FormField v-slot="{ componentField }" name="fullName">
            <FormItem>
              <FormLabel class="text-secondary-foreground font-medium">Họ và tên</FormLabel>
              <FormControl>
                <div class="relative">
                  <User class="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground shrink-0" />
                  <Input type="text" placeholder="Nguyễn Văn A" class="pl-10 border-border focus:border-primary" autocomplete="name" v-bind="componentField" :disabled="isSubmitting" />
                </div>
              </FormControl>
              <FormMessage />
            </FormItem>
          </FormField>

          <FormField v-slot="{ componentField }" name="email">
            <FormItem>
              <FormLabel class="text-secondary-foreground font-medium">Địa chỉ Email <span class="text-red-500">*</span></FormLabel>
              <FormControl>
                <div class="relative">
                  <Mail class="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground shrink-0" />
                  <Input type="email" placeholder="you@example.com" class="pl-10 border-border focus:border-primary" autocomplete="email" v-bind="componentField" :disabled="isSubmitting" />
                </div>
              </FormControl>
              <FormMessage />
            </FormItem>
          </FormField>

          <FormField v-slot="{ componentField }" name="organizationName">
            <FormItem>
              <FormLabel class="text-secondary-foreground font-medium">
                Tên tổ chức <span class="text-muted-foreground font-normal">(tùy chọn)</span>
              </FormLabel>
              <FormControl>
                <div class="relative">
                  <Building class="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground shrink-0" />
                  <Input type="text" placeholder="Công ty ABC" class="pl-10 border-border focus:border-primary" autocomplete="organization" v-bind="componentField" :disabled="isSubmitting" />
                </div>
              </FormControl>
              <FormDescription class="text-muted-foreground">Để trống nếu muốn tham gia tổ chức hiện có</FormDescription>
              <FormMessage />
            </FormItem>
          </FormField>

          <FormField v-slot="{ componentField, meta }" name="password">
            <FormItem>
              <FormLabel class="text-secondary-foreground font-medium">Mật khẩu <span class="text-red-500">*</span></FormLabel>
              <FormControl>
                <div class="relative">
                  <Lock class="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground shrink-0" />
                  <Input :type="showPassword ? 'text' : 'password'" placeholder="••••••••" class="pl-10 pr-10 border-border focus:border-primary" autocomplete="new-password" v-bind="componentField" :disabled="isSubmitting" />
                  <button type="button" tabindex="-1" class="absolute right-3 top-1/2 -translate-y-1/2 text-muted-foreground hover:text-muted-foreground transition-colors" @click="showPassword = !showPassword">
                    <EyeOff v-if="showPassword" class="h-4 w-4 shrink-0" />
                    <Eye v-else class="h-4 w-4 shrink-0" />
                  </button>
                </div>
              </FormControl>
              <div v-if="meta.dirty && passwordStrength > 0" class="mt-2">
                <div class="flex gap-1">
                  <div v-for="i in 4" :key="i" :class="['h-1 flex-1 rounded transition-colors', i <= passwordStrength ? strengthColors[passwordStrength] : 'bg-slate-200']" />
                </div>
                <p class="mt-1 text-xs text-muted-foreground">{{ strengthLabels[passwordStrength] }}</p>
              </div>
              <FormMessage />
            </FormItem>
          </FormField>

          <FormField v-slot="{ componentField }" name="confirmPassword">
            <FormItem>
              <FormLabel class="text-secondary-foreground font-medium">Xác nhận mật khẩu <span class="text-red-500">*</span></FormLabel>
              <FormControl>
                <div class="relative">
                  <ShieldCheck class="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground shrink-0" />
                  <Input :type="showPassword ? 'text' : 'password'" placeholder="••••••••" class="pl-10 border-border focus:border-primary" autocomplete="new-password" v-bind="componentField" :disabled="isSubmitting" />
                </div>
              </FormControl>
              <FormMessage />
            </FormItem>
          </FormField>

          <FormField v-slot="{ value, handleChange }" name="acceptTerms">
            <FormItem class="flex items-start gap-2 space-y-0">
              <FormControl>
                <Checkbox :model-value="value" @update:model-value="handleChange" class="mt-1" />
              </FormControl>
              <FormLabel class="text-sm font-normal leading-relaxed cursor-pointer text-muted-foreground">
                Tôi đồng ý với
                <a href="#" class="font-medium text-primary hover:text-blue-800">Điều khoản dịch vụ</a>
                và
                <a href="#" class="font-medium text-primary hover:text-blue-800">Chính sách bảo mật</a>
              </FormLabel>
            </FormItem>
            <FormMessage />
          </FormField>

          <Alert v-if="success" class="bg-emerald-50 border-emerald-200">
            <CheckCircle class="h-4 w-4 text-emerald-600 shrink-0" />
            <AlertTitle class="text-emerald-900">Tạo tài khoản thành công!</AlertTitle>
            <AlertDescription class="text-emerald-700">Đang chuyển đến trang đăng nhập...</AlertDescription>
          </Alert>

          <Alert v-if="error" variant="destructive">
            <AlertCircle class="h-4 w-4 shrink-0" />
            <AlertTitle>Lỗi</AlertTitle>
            <AlertDescription>{{ error }}</AlertDescription>
          </Alert>

          <AppButton type="submit" variant="primary" class="w-full justify-center py-2.5" :loading="isSubmitting" :disabled="isSubmitting">
            Tạo tài khoản
            <UserPlus v-if="!isSubmitting" class="ml-2 h-4 w-4 shrink-0" />
          </AppButton>
        </form>
      </CardContent>
    </Card>

    <p class="mt-6 text-center text-sm text-muted-foreground">
      Đã có tài khoản?
      <router-link to="/login" class="font-semibold text-primary hover:text-blue-800 transition-colors">
        Đăng nhập
      </router-link>
    </p>
  </AuthLayout>
</template>
