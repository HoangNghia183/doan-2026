<script setup lang="ts">
import type { Component } from 'vue';

import {
  Bot,
  CheckCircle2,
  Contact,
  FileText,
  Loader2,
  Mail,
  MapPin,
  PenLine,
  Phone,
  Trash2,
  User,
} from 'lucide-vue-next';

import { Button } from '@/components/ui/button';
import { ScrollArea } from '@/components/ui/scroll-area';
import {
  Sheet,
  SheetContent,
  SheetDescription,
  SheetHeader,
  SheetTitle,
} from '@/components/ui/sheet';

import type { ContactInfo } from '@/types/contact';

defineProps<{
  open: boolean
  contacts: ContactInfo[]
  loading: boolean
}>()

const emit = defineEmits<{
  'update:open': [value: boolean]
  'verify': [contact: ContactInfo]
  'delete': [contactId: string]
}>()

function contactSourceMeta(source: string): { label: string; icon: Component } {
  switch (source) {
    case 'extracted':
      return { label: 'Tự động', icon: Bot }
    case 'manual':
      return { label: 'Nhập tay', icon: PenLine }
    case 'form':
      return { label: 'Form', icon: FileText }
    default:
      return { label: source || 'Khác', icon: FileText }
  }
}
</script>

<template>
  <Sheet :open="open" @update:open="emit('update:open', $event)">
    <SheetContent
      side="right"
      class="flex w-full flex-col gap-0 p-0 font-manrope sm:max-w-[400px]"
    >
      <SheetHeader class="space-y-0 border-b border-slate-200/90 bg-slate-50/90 px-4 pb-4 pt-5 pr-14 text-left">
        <div class="flex gap-3">
          <span
            class="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-[#0D47A1]/10 text-primary"
          >
            <Contact class="h-5 w-5" aria-hidden="true" />
          </span>
          <div class="min-w-0 space-y-1">
            <SheetTitle class="text-base font-semibold text-foreground">
              Thông tin liên hệ
            </SheetTitle>
            <SheetDescription class="text-xs font-normal leading-relaxed text-muted-foreground">
              Liên hệ được trích xuất tự động từ hội thoại
            </SheetDescription>
          </div>
        </div>
      </SheetHeader>

      <ScrollArea class="min-h-0 flex-1">
        <div class="space-y-3 p-4">
          <div v-if="loading" class="flex justify-center py-12">
            <Loader2 class="h-6 w-6 animate-spin text-muted-foreground" aria-hidden="true" />
          </div>

          <div
            v-else-if="contacts.length === 0"
            class="rounded-xl border border-dashed border-border bg-slate-50/50 px-4 py-12 text-center"
          >
            <div class="mx-auto mb-4 flex h-14 w-14 items-center justify-center rounded-2xl bg-card shadow-sm ring-1 ring-slate-200/80">
              <Contact class="h-7 w-7 text-slate-300" aria-hidden="true" />
            </div>
            <p class="text-sm font-medium text-secondary-foreground">Chưa có thông tin liên hệ</p>
            <p class="mx-auto mt-2 max-w-[240px] text-xs leading-relaxed text-muted-foreground">
              Thông tin sẽ được trích xuất khi khách gửi email hoặc số điện thoại trong cuộc trò chuyện.
            </p>
          </div>

          <div v-else class="space-y-3">
            <div
              v-for="contact in contacts"
              :key="contact.id"
              :class="[
                'rounded-xl border p-4 transition-shadow',
                contact.is_verified
                  ? 'border-emerald-200/90 bg-emerald-50/60 shadow-sm'
                  : 'border-slate-200/90 bg-card shadow-sm ring-1 ring-slate-100/80 hover:shadow-md',
              ]"
            >
              <div
                v-if="contact.is_verified"
                class="mb-3 flex items-center gap-2 text-xs font-medium text-emerald-700"
              >
                <CheckCircle2 class="h-3.5 w-3.5 shrink-0" aria-hidden="true" />
                <span>Đã xác nhận bởi {{ contact.verified_by_name || 'nhân viên' }}</span>
              </div>

              <div class="space-y-2.5">
                <div v-if="contact.email" class="flex min-w-0 items-start gap-3">
                  <span
                    class="mt-0.5 flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-sky-50 text-sky-700"
                  >
                    <Mail class="h-4 w-4" aria-hidden="true" />
                  </span>
                  <span class="break-all text-sm leading-snug text-foreground">{{ contact.email }}</span>
                </div>
                <div v-if="contact.phone" class="flex items-start gap-3">
                  <span
                    class="mt-0.5 flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-emerald-50 text-emerald-700"
                  >
                    <Phone class="h-4 w-4" aria-hidden="true" />
                  </span>
                  <span class="text-sm font-medium tabular-nums text-foreground">{{ contact.phone }}</span>
                </div>
                <div v-if="contact.name" class="flex items-start gap-3">
                  <span
                    class="mt-0.5 flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-violet-50 text-violet-700"
                  >
                    <User class="h-4 w-4" aria-hidden="true" />
                  </span>
                  <span class="text-sm text-foreground">{{ contact.name }}</span>
                </div>
                <div v-if="contact.address" class="flex items-start gap-3">
                  <span
                    class="mt-0.5 flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-amber-50 text-amber-800"
                  >
                    <MapPin class="h-4 w-4" aria-hidden="true" />
                  </span>
                  <span class="text-sm leading-snug text-foreground line-clamp-3">{{ contact.address }}</span>
                </div>
              </div>

              <div class="mt-3 flex items-center">
                <template v-for="meta in [contactSourceMeta(contact.source)]" :key="`${contact.id}-src`">
                  <span
                    class="inline-flex items-center gap-1.5 rounded-full border border-slate-200/90 bg-background px-2.5 py-1 text-[11px] font-medium uppercase tracking-wide text-muted-foreground"
                  >
                    <component :is="meta.icon" class="h-3 w-3 text-muted-foreground" aria-hidden="true" />
                    {{ meta.label }}
                  </span>
                </template>
              </div>

              <div
                v-if="!contact.is_verified"
                class="mt-4 flex gap-2 border-t border-border pt-4"
              >
                <Button
                  class="h-9 flex-1 gap-2 bg-primary text-xs font-semibold hover:bg-primary/90"
                  @click="emit('verify', contact)"
                >
                  <CheckCircle2 class="h-3.5 w-3.5 shrink-0" aria-hidden="true" />
                  Xác nhận
                </Button>
                <Button
                  variant="outline"
                  size="icon"
                  class="h-9 w-9 shrink-0 border-red-200 text-red-600 hover:bg-red-50 hover:text-red-700"
                  title="Xóa"
                  @click="emit('delete', contact.id)"
                >
                  <Trash2 class="h-4 w-4" aria-hidden="true" />
                </Button>
              </div>
            </div>
          </div>
        </div>
      </ScrollArea>
    </SheetContent>
  </Sheet>
</template>
