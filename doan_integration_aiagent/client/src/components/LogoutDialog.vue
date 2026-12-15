<script setup lang="ts">
import { Button } from '@/components/ui/button'
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog'

const open = defineModel<boolean>('open', { required: true })
const emit = defineEmits<{ confirm: [] }>()
</script>

<template>
  <Dialog v-model:open="open">
    <DialogContent
      :show-close-button="false"
      overlay-class="bg-black/45 dark:bg-black/65 motion-reduce:animate-none"
      class="gap-0 overflow-hidden rounded-2xl bg-card p-0 font-manrope shadow-md sm:max-w-sm motion-reduce:animate-none"
    >
      <DialogHeader class="gap-2 p-6 text-start">
        <DialogTitle class="leading-6 text-foreground">Xác nhận đăng xuất</DialogTitle>
        <DialogDescription class="leading-5">
          Bạn sẽ cần đăng nhập lại để tiếp tục làm việc.
        </DialogDescription>
      </DialogHeader>

      <DialogFooter class="flex-row justify-end border-t border-border bg-muted/40 px-6 py-4">
        <Button type="button" variant="outline" class="h-11" @click="open = false">Ở lại</Button>
        <Button type="button" class="h-11" @click="emit('confirm')">Đăng xuất</Button>
      </DialogFooter>
    </DialogContent>
  </Dialog>
</template>
