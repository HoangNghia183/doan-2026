<script setup lang="ts">
import { ref } from 'vue';

import {
  AlertCircle,
  ArrowRight,
  Eye,
  EyeOff,
  Loader2,
  Lock,
  Mail,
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
    identifier: z
      .string({ required_error: 'Vui lòng nhập email hoặc tên đăng nhập' })
      .min(1, 'Vui lòng nhập email hoặc tên đăng nhập'),
    password: z
      .string({ required_error: 'Vui lòng nhập mật khẩu' })
      .min(1, 'Vui lòng nhập mật khẩu'),
    rememberMe: z.boolean().default(false),
  })
)

const { handleSubmit, isSubmitting } = useForm({
  validationSchema: formSchema,
  initialValues: { identifier: '', password: '', rememberMe: false },
})

const showPassword = ref(false)
const error = ref('')

const onSubmit = handleSubmit(async (values) => {
  error.value = ''
  try {
    // OAuth2 password flow: body must be true x-www-form-urlencoded (not multipart FormData)
    const body = new URLSearchParams()
    body.set('username', values.identifier)  // OAuth2 spec uses 'username' field name
    body.set('password', values.password)

    const response = await apiClient.post('/auth/login', body, {
      headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
    })

    localStorage.removeItem('current_org_id')
    localStorage.removeItem('user_info')
    localStorage.setItem('auth_token', response.data.access_token)
    if (response.data.refresh_token) {
      localStorage.setItem('refresh_token', response.data.refresh_token)
    }

    try {
      const userResponse = await apiClient.get('/auth/me')
      localStorage.setItem('user_info', JSON.stringify(userResponse.data))
    } catch { /* continue */ }

    router.push('/dashboard')
  } catch (err: unknown) {
    const axiosError = err as { response?: { data?: { detail?: string } } }
    error.value = axiosError.response?.data?.detail || 'Email/tên đăng nhập hoặc mật khẩu không chính xác.'
  }
})
</script>

<template>
  <AuthLayout>
    <template #hero>
      <AuthHeroPanel>
        <template #mark>
          <img src="/chatbot-mark.svg" alt="" width="36" height="36" class="size-9 shrink-0" />
        </template>
      </AuthHeroPanel>
    </template>

    <template #mobile-logo>
      <div class="mb-8 flex items-center justify-center gap-3 lg:hidden">
        <img src="/chatbot-mark.svg" alt="" width="40" height="40" class="size-10 shrink-0" />
        <span class="text-xl font-bold text-foreground">AI Chatbot</span>
      </div>
    </template>

    <h1 class="mb-6 text-2xl font-semibold text-foreground">Đăng nhập</h1>

    <Card class="border-border shadow-none">
      <CardContent class="pt-6">
        <form class="space-y-5" @submit="onSubmit">
          <FormField v-slot="{ componentField }" name="identifier">
            <FormItem>
              <FormLabel class="text-secondary-foreground font-medium">Email hoặc tên đăng nhập</FormLabel>
              <FormControl>
                <div class="relative">
                  <Mail class="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground shrink-0" />
                  <Input
                    type="text"
                    placeholder="you@example.com hoặc nguyenvana"
                    class="pl-10 border-border focus:border-primary focus:ring-[#0D47A1]/20"
                    autocomplete="username"
                    v-bind="componentField"
                    :disabled="isSubmitting"
                  />
                </div>
              </FormControl>
              <FormMessage />
            </FormItem>
          </FormField>

          <FormField v-slot="{ componentField }" name="password">
            <FormItem>
              <FormLabel class="text-secondary-foreground font-medium">Mật khẩu</FormLabel>
              <FormControl>
                <div class="relative">
                  <Lock class="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground shrink-0" />
                  <Input
                    :type="showPassword ? 'text' : 'password'"
                    placeholder="••••••••"
                    class="pl-10 pr-10 border-border focus:border-primary focus:ring-[#0D47A1]/20"
                    autocomplete="current-password"
                    v-bind="componentField"
                    :disabled="isSubmitting"
                  />
                  <button
                    type="button"
                    tabindex="-1"
                    class="absolute right-3 top-1/2 -translate-y-1/2 text-muted-foreground hover:text-muted-foreground transition-colors"
                    @click="showPassword = !showPassword"
                  >
                    <EyeOff v-if="showPassword" class="h-4 w-4 shrink-0" />
                    <Eye v-else class="h-4 w-4 shrink-0" />
                  </button>
                </div>
              </FormControl>
              <FormMessage />
            </FormItem>
          </FormField>

          <div class="flex items-center justify-between">
            <FormField v-slot="{ value, handleChange }" name="rememberMe">
              <FormItem class="flex items-center gap-2 space-y-0">
                <FormControl>
                  <Checkbox :model-value="value" @update:model-value="handleChange" />
                </FormControl>
                <FormLabel class="text-sm font-normal cursor-pointer text-muted-foreground">Ghi nhớ đăng nhập</FormLabel>
              </FormItem>
            </FormField>
            <router-link
              to="/forgot-password"
              class="text-sm font-medium text-primary hover:text-blue-800 transition-colors"
            >
              Quên mật khẩu?
            </router-link>
          </div>

          <Alert v-if="error" variant="destructive">
            <AlertCircle class="h-4 w-4 shrink-0" />
            <AlertTitle>Lỗi</AlertTitle>
            <AlertDescription>{{ error }}</AlertDescription>
          </Alert>

          <AppButton
            type="submit"
            variant="primary"
            class="w-full justify-center py-2.5"
            :loading="isSubmitting"
            :disabled="isSubmitting"
          >
            Đăng nhập
            <ArrowRight v-if="!isSubmitting" class="ml-2 h-4 w-4 shrink-0" />
          </AppButton>
        </form>
      </CardContent>
    </Card>
  </AuthLayout>
</template>
