<script setup lang="ts">
import { computed } from 'vue'
import { useRouter } from 'vue-router'

import { Button } from '@/components/ui/button'

defineOptions({
  name: 'NotFoundView',
})

const router = useRouter()
const isAuthenticated = computed(() => Boolean(localStorage.getItem('auth_token')))

const goBack = () => {
  router.back()
}

const goHome = () => {
  if (isAuthenticated.value) {
    router.push('/dashboard')
    return
  }
  router.push('/login')
}
</script>

<template>
  <div class="flex min-h-screen items-center justify-center bg-background p-6 font-manrope">
    <div class="w-full max-w-xl rounded-2xl border border-border bg-card p-8 text-center shadow-sm">
      <p class="text-sm font-semibold uppercase tracking-wider text-muted-foreground">Lỗi điều hướng</p>
      <h1 class="mt-3 text-5xl font-bold text-primary">404</h1>
      <h2 class="mt-2 text-2xl font-bold text-foreground">Không tìm thấy trang</h2>
      <p class="mt-3 text-base text-muted-foreground">
        Đường dẫn bạn truy cập không tồn tại hoặc đã được thay đổi.
      </p>

      <div class="mt-6 flex flex-col justify-center gap-3 sm:flex-row">
        <Button
          variant="outline"
          class="border-border bg-card text-secondary-foreground hover:bg-muted"
          @click="goBack"
        >
          Quay lại
        </Button>
        <Button
          class="bg-primary text-primary-foreground hover:bg-primary/90"
          @click="goHome"
        >
          Về trang chính
        </Button>
      </div>
    </div>
  </div>
</template>
