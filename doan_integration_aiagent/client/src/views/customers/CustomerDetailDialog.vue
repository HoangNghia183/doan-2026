<script setup lang="ts">
import { AppButton } from '@/components/base';
import { Badge } from '@/components/ui/badge';
import {
  Dialog,
  DialogContent,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog';
import type { Customer } from '@/types/customer';
import { formatRecordDateTime } from '@/utils/format'

const props = defineProps<{
  open: boolean
  customer: Customer | null
}>()

function formatAmount(value: number, currency: string | null | undefined) {
  const code = currency && /^[A-Z]{3}$/.test(currency) ? currency : 'VND'
  return new Intl.NumberFormat('vi-VN', { style: 'currency', currency: code }).format(value)
}

const emit = defineEmits<{
  'update:open': [value: boolean]
}>()
</script>

<template>
  <Dialog :open="open" @update:open="emit('update:open', $event)">
    <DialogContent class="max-h-[calc(100dvh-2rem)] overflow-auto rounded-2xl font-manrope sm:max-w-2xl">
      <DialogHeader>
        <DialogTitle class="text-foreground">
          {{ customer?.name || customer?.email || 'Chi tiết khách hàng' }}
        </DialogTitle>
      </DialogHeader>

      <div v-if="customer" class="space-y-6 py-2">
        <!-- Info grid -->
        <dl class="grid gap-4 rounded-lg border p-4 sm:grid-cols-2">
          <div v-for="field in [
            { label: 'Email', value: customer.email || '-' },
            { label: 'Số điện thoại', value: customer.phone || '-' },
            { label: 'Mã khách từ nguồn', value: customer.external_id || '—' },
            { label: 'Ngày tạo hồ sơ', value: formatRecordDateTime(customer.created_at) },
          ]" :key="field.label">
            <dt class="text-xs font-medium text-muted-foreground">{{ field.label }}</dt>
            <dd class="mt-1 break-all text-sm tabular-nums text-foreground">{{ field.value }}</dd>
          </div>
        </dl>

        <section v-if="customer.metadata?.customer_sync?.addresses">
          <h3 class="mb-3 text-sm font-semibold">Địa chỉ giao hàng</h3>
          <p v-if="!customer.metadata.customer_sync.addresses.length" class="text-sm text-muted-foreground">Khách hàng chưa lưu địa chỉ.</p>
          <ul v-else class="space-y-2">
            <li v-for="address in customer.metadata.customer_sync.addresses" :key="address.id" class="rounded-lg border p-3 text-sm">
              <div class="flex flex-wrap items-center gap-2">
                <strong>{{ address.name }}</strong>
                <Badge v-if="address.is_default" variant="outline">Mặc định</Badge>
              </div>
              <p class="mt-1 text-muted-foreground">{{ address.phone }} · {{ address.address }}</p>
            </li>
          </ul>
        </section>

        <!-- Order history -->
        <div v-if="customer.orders && customer.orders.length > 0">
          <h3 class="mb-3 text-sm font-semibold text-foreground">Lịch sử đơn hàng</h3>
          <div class="space-y-2">
            <div
              v-for="order in customer.orders"
              :key="order.id"
              class="rounded-lg border border-border bg-card p-3"
            >
              <div class="flex flex-wrap items-start justify-between gap-2">
                <div>
                  <p class="font-medium text-foreground text-sm">Đơn #{{ order.external_order_id || order.id }}</p>
                  <p class="tenant-records-metadata text-xs">{{ formatRecordDateTime(order.created_at) }}</p>
                </div>
                <Badge
                  :variant="order.status === 'completed' ? 'default' : order.status === 'pending' ? 'secondary' : 'outline'"
                >
                  {{ order.status }}
                  </Badge>
                </div>
                <dl v-if="order.total_amount != null" class="mt-3 grid grid-cols-[minmax(0,1fr)_auto] gap-x-3 gap-y-1 text-sm tabular-nums [&_dd]:text-right">
                  <template v-if="order.subtotal != null">
                    <dt>Tạm tính tiền hàng</dt><dd>{{ formatAmount(order.subtotal, order.currency) }}</dd>
                  </template>
                  <template v-if="order.discount_amount != null">
                    <dt>Giảm giá <span v-if="order.metadata?.coupon_code">({{ order.metadata.coupon_code }})</span></dt>
                    <dd>{{ formatAmount(-order.discount_amount, order.currency) }}</dd>
                  </template>
                  <template v-if="order.shipping_fee != null">
                    <dt>Phí vận chuyển</dt><dd>{{ formatAmount(order.shipping_fee, order.currency) }}</dd>
                  </template>
                  <dt class="font-semibold">Tổng thanh toán</dt>
                  <dd class="font-semibold">{{ formatAmount(order.total_amount, order.currency) }}</dd>
                </dl>
              </div>
          </div>
        </div>

        <section v-if="customer.conversations?.length">
          <h3 class="mb-3 text-sm font-semibold">Hội thoại</h3>
          <ul class="divide-y divide-border">
            <li v-for="conversation in customer.conversations" :key="conversation.id" class="flex flex-wrap items-center justify-between gap-2 py-2 text-sm">
              <span>{{ conversation.channel === 'widget' ? 'Chat trên website' : conversation.channel }} · {{ formatRecordDateTime(conversation.updated_at) }}</span>
              <RouterLink class="font-medium text-primary underline" :to="{ name: 'conversations', query: { conversation: conversation.id } }">
                Mở hội thoại
              </RouterLink>
            </li>
          </ul>
        </section>

        <!-- Context -->
        <div v-if="customer.context">
          <h3 class="mb-3 text-sm font-semibold text-foreground">Ngữ cảnh trò chuyện</h3>
          <div class="rounded-xl bg-background border border-border p-4">
            <p class="text-sm text-secondary-foreground">{{ customer.context }}</p>
          </div>
        </div>
      </div>

      <DialogFooter>
        <AppButton variant="secondary" @click="emit('update:open', false)">Đóng</AppButton>
      </DialogFooter>
    </DialogContent>
  </Dialog>
</template>
