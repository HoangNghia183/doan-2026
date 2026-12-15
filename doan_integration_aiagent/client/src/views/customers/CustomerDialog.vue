<script setup lang="ts">
import {
  AppButton,
  AppInput,
} from '@/components/base';
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog';

const props = defineProps<{
  open: boolean
  editing: boolean
  externalIdReadonly: boolean
  form: { email: string; name: string; phone: string; external_id: string }
}>()

const emit = defineEmits<{
  'update:open': [value: boolean]
  'update:form': [value: { email: string; name: string; phone: string; external_id: string }]
  'save': []
}>()

const updateField = (field: keyof typeof props.form, value: string) => {
  emit('update:form', { ...props.form, [field]: value })
}
</script>

<template>
  <Dialog :open="open" @update:open="emit('update:open', $event)">
    <DialogContent class="max-h-[calc(100dvh-2rem)] overflow-auto rounded-2xl font-manrope sm:max-w-md">
      <DialogHeader>
        <DialogTitle class="text-foreground">{{ editing ? 'Sửa khách hàng' : 'Thêm khách hàng' }}</DialogTitle>
        <DialogDescription>Nhập email hoặc số điện thoại để lưu hồ sơ.</DialogDescription>
      </DialogHeader>

      <div class="space-y-4 py-2">
        <label class="tenant-records-field">
          Email
          <AppInput
            :model-value="form.email"
            type="email"
            placeholder="khachhang@email.com"
            class="tenant-records-control"
            @update:model-value="updateField('email', $event)"
          />
        </label>
        <label class="tenant-records-field">
          Họ tên
          <AppInput
            :model-value="form.name"
            type="text"
            placeholder="Nguyễn Văn A"
            class="tenant-records-control"
            @update:model-value="updateField('name', $event)"
          />
        </label>
        <label class="tenant-records-field">
          Số điện thoại
          <AppInput
            :model-value="form.phone"
            type="tel"
            placeholder="0901234567"
            class="tenant-records-control"
            @update:model-value="updateField('phone', $event)"
          />
        </label>
        <label class="tenant-records-field">
          Mã khách từ nguồn
          <AppInput
            :model-value="form.external_id"
            :readonly="externalIdReadonly"
            type="text"
            placeholder="Mã từ hệ thống bên ngoài (tùy chọn)"
            class="tenant-records-control"
            @update:model-value="updateField('external_id', $event)"
          />
        </label>
      </div>

      <DialogFooter class="gap-2">
        <AppButton variant="secondary" @click="emit('update:open', false)">Hủy</AppButton>
        <AppButton
          variant="primary"
          :disabled="!form.email.trim() && !form.phone.trim()"
          @click="emit('save')"
        >Lưu</AppButton>
      </DialogFooter>
    </DialogContent>
  </Dialog>
</template>
