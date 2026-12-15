<script setup lang="ts">
import {
  onUnmounted,
  ref,
} from 'vue';

import {
  AlertCircle,
  ArrowLeft,
  KeyRound,
  Loader2,
  Mail,
  MailCheck,
  MessageCircle,
} from 'lucide-vue-next';
import { useForm } from 'vee-validate';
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
  CardDescription,
  CardHeader,
  CardTitle,
} from '@/components/ui/card';
import {
  FormControl,
  FormField,
  FormItem,
  FormLabel,
  FormMessage,
} from '@/components/ui/form';
import { Input } from '@/components/ui/input';
import { toTypedSchema } from '@vee-validate/zod';

const formSchema = toTypedSchema(
  z.object({
    email: z
      .string({ required_error: 'Email là bắt buộc' })
      .email('Vui lòng nhập địa chỉ email hợp lệ'),
  })
)

const { handleSubmit, isSubmitting, values } = useForm({
  validationSchema: formSchema,
  initialValues: { email: '' },
})

const error = ref('')
const emailSent = ref(false)
const sentEmail = ref('')
const resendCooldown = ref(0)
let cooldownInterval: number | null = null

const onSubmit = handleSubmit(async (formValues) => {
  error.value = ''
  try {
    await new Promise<void>((resolve) => setTimeout(resolve, 1500))
    sentEmail.value = formValues.email
    emailSent.value = true
    startCooldown()
  } catch (err: unknown) {
    const axiosError = err as { response?: { data?: { detail?: string } } }
    error.value = axiosError.response?.data?.detail || 'Không thể gửi email đặt lại. Vui lòng thử lại.'
  }
})

const handleResend = async () => {
  if (resendCooldown.value > 0) return
  try {
    await new Promise<void>((resolve) => setTimeout(resolve, 1000))
    startCooldown()
  } catch {
    error.value = 'Không thể gửi lại email.'
  }
}

const startCooldown = () => {
  resendCooldown.value = 60
  cooldownInterval = window.setInterval(() => {
    resendCooldown.value--
    if (resendCooldown.value <= 0 && cooldownInterval) {
      clearInterval(cooldownInterval)
      cooldownInterval = null
    }
  }, 1000)
}

onUnmounted(() => {
  if (cooldownInterval) clearInterval(cooldownInterval)
})
</script>

<template>
  <div class="flex min-h-screen items-center justify-center bg-background px-4 font-manrope">
    <div class="w-full max-w-md">
      <div class="mb-8 flex items-center justify-center gap-3">
        <div class="flex h-12 w-12 items-center justify-center rounded-xl bg-primary">
          <MessageCircle class="h-7 w-7 text-white shrink-0" />
        </div>
        <span class="text-2xl font-bold text-foreground">AI Chatbot</span>
      </div>

      <Card class="border-border shadow-none">
        <CardHeader>
          <router-link
            to="/login"
            class="inline-flex items-center gap-2 text-sm text-muted-foreground hover:text-secondary-foreground transition-colors mb-4"
          >
            <ArrowLeft class="h-4 w-4 shrink-0" />
            Quay lại đăng nhập
          </router-link>

          <div class="flex h-14 w-14 items-center justify-center rounded-full bg-[#0D47A1]/10 mb-4">
            <KeyRound class="h-7 w-7 text-primary shrink-0" />
          </div>
          <CardTitle class="text-2xl font-bold text-foreground">Quên mật khẩu?</CardTitle>
          <CardDescription class="text-muted-foreground">
            Đừng lo, chúng tôi sẽ gửi hướng dẫn đặt lại cho bạn.
          </CardDescription>
        </CardHeader>

        <CardContent>
          <form v-if="!emailSent" class="space-y-5" @submit="onSubmit">
            <FormField v-slot="{ componentField }" name="email">
              <FormItem>
                <FormLabel class="text-secondary-foreground font-medium">Địa chỉ Email</FormLabel>
                <FormControl>
                  <div class="relative">
                    <Mail class="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground shrink-0" />
                    <Input
                      type="email"
                      placeholder="Nhập email của bạn"
                      class="pl-10 border-border focus:border-primary"
                      autocomplete="email"
                      v-bind="componentField"
                      :disabled="isSubmitting"
                    />
                  </div>
                </FormControl>
                <FormMessage />
              </FormItem>
            </FormField>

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
              Đặt lại mật khẩu
            </AppButton>
          </form>

          <div v-else class="py-4 text-center">
            <div class="mb-4 flex justify-center">
              <div class="flex h-16 w-16 items-center justify-center rounded-full bg-emerald-100">
                <MailCheck class="h-8 w-8 text-emerald-600 shrink-0" />
              </div>
            </div>
            <h3 class="text-xl font-semibold text-foreground">Kiểm tra email</h3>
            <p class="mt-2 text-muted-foreground">
              Chúng tôi đã gửi liên kết đặt lại đến<br />
              <span class="font-medium text-secondary-foreground">{{ sentEmail }}</span>
            </p>

            <AppButton
              variant="ghost"
              class="mt-6"
              :disabled="resendCooldown > 0"
              @click="handleResend"
            >
              {{ resendCooldown > 0 ? `Gửi lại sau ${resendCooldown}s` : 'Chưa nhận được email? Nhấn để gửi lại' }}
            </AppButton>

            <div class="mt-6">
              <AppButton variant="secondary" as-child>
                <router-link to="/login" class="inline-flex items-center gap-2">
                  <ArrowLeft class="h-4 w-4 shrink-0" />
                  Quay lại đăng nhập
                </router-link>
              </AppButton>
            </div>
          </div>
        </CardContent>
      </Card>

      <p class="mt-8 text-center text-sm text-muted-foreground">
        Nhớ mật khẩu?
        <router-link to="/login" class="font-medium text-primary hover:text-blue-800 transition-colors">
          Đăng nhập
        </router-link>
      </p>
    </div>
  </div>
</template>
