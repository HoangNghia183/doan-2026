<script setup lang="ts">
import { MessageCircle, ShoppingBag } from 'lucide-vue-next'
</script>

<template>
  <aside class="hidden w-[52%] flex-col justify-between border-r border-border bg-background p-10 lg:flex xl:p-14">
    <div class="flex items-center gap-3 text-lg font-semibold text-foreground">
      <slot name="mark">
        <span class="grid size-9 place-items-center rounded-lg bg-accent text-accent-foreground"><MessageCircle class="size-[18px]" /></span>
      </slot>
      AI Chatbot
    </div>

    <div class="mx-auto my-10 w-full max-w-lg space-y-6">
      <div class="space-y-3">
        <h2 class="max-w-[16ch] text-4xl font-semibold leading-tight text-foreground">Hỗ trợ khách từ hội thoại đến đơn hàng</h2>
        <slot name="description" />
      </div>
      <div class="overflow-hidden rounded-xl border border-border bg-card">
        <div class="flex items-center justify-between gap-3 border-b border-border px-4 py-3">
          <div class="text-sm font-semibold">Hội thoại mẫu</div>
          <span class="rounded-md bg-accent px-2 py-1 text-xs text-accent-foreground">Widget</span>
        </div>
        <div class="space-y-4 p-4 text-sm leading-6">
          <p class="ml-auto w-fit max-w-[85%] rounded-lg bg-accent px-3 py-2 text-accent-foreground">Đơn hàng của mình đã được xác nhận chưa?</p>
          <div class="max-w-[90%] rounded-lg bg-muted px-3 py-2">
            <p class="text-xs font-semibold text-muted-foreground">AI Chatbot</p>
            <p>Đơn mẫu đã được cửa hàng xác nhận và đang chờ giao.</p>
          </div>
          <div class="flex items-center gap-2 border-l-2 border-primary pl-3 text-xs text-muted-foreground">
            <ShoppingBag class="size-4" /> Cửa hàng đã xác nhận đơn
          </div>
        </div>
      </div>
    </div>
    <div></div>
  </aside>
</template>
