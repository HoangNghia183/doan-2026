<template>
  <Teleport to="body">
    <Transition name="modal">
      <div v-if="modelValue" class="fixed inset-0 z-50 overflow-y-auto" @click.self="close">
        <!-- Backdrop -->
        <div class="pointer-events-none fixed inset-0 bg-black/50 transition-opacity"></div>

        <!-- Modal -->
        <div class="relative flex min-h-full items-center justify-center p-4" @click.self="close">
          <div
            class="relative w-full max-w-2xl transform rounded-xl bg-card shadow-2xl transition-colors"
            :class="sizeClass"
          >
            <!-- Header -->
            <div class="flex items-center justify-between border-b border-border px-6 py-4">
              <h3 class="text-xl font-semibold text-foreground">{{ title }}</h3>
              <button
                @click="close"
                class="rounded-lg p-1 text-gray-400 transition-colors hover:bg-gray-100 hover:text-muted-foreground"
              >
                <svg class="h-6 w-6" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                  <path
                    stroke-linecap="round"
                    stroke-linejoin="round"
                    stroke-width="2"
                    d="M6 18L18 6M6 6l12 12"
                  />
                </svg>
              </button>
            </div>

            <!-- Body -->
            <div class="px-6 py-4">
              <slot></slot>
            </div>

            <!-- Footer -->
            <div
              v-if="!hideFooter"
              class="flex justify-end gap-3 border-t border-border px-6 py-4"
            >
              <button
                @click="close"
                class="rounded-lg border border-gray-300 px-4 py-2 font-medium text-secondary-foreground transition-colors hover:bg-background"
              >
                {{ cancelText }}
              </button>
              <button
                v-if="!hideConfirm"
                @click="confirm"
                :disabled="confirmDisabled"
                class="rounded-lg px-4 py-2 font-medium text-white transition-colors disabled:cursor-not-allowed disabled:opacity-50"
                :class="confirmClass"
              >
                {{ confirmText }}
              </button>
            </div>
          </div>
        </div>
      </div>
    </Transition>
  </Teleport>
</template>

<script setup lang="ts">
import { computed } from 'vue'

interface Props {
  modelValue: boolean
  title: string
  size?: 'sm' | 'md' | 'lg' | 'xl'
  confirmText?: string
  cancelText?: string
  confirmVariant?: 'primary' | 'danger' | 'success'
  confirmDisabled?: boolean
  hideFooter?: boolean
  hideConfirm?: boolean
}

const props = withDefaults(defineProps<Props>(), {
  size: 'md',
  confirmText: 'Confirm',
  cancelText: 'Cancel',
  confirmVariant: 'primary',
  confirmDisabled: false,
  hideFooter: false,
  hideConfirm: false,
})

const emit = defineEmits<{
  'update:modelValue': [value: boolean]
  confirm: []
  close: []
}>()

const sizeClass = computed(() => {
  const sizes = {
    sm: 'max-w-md',
    md: 'max-w-2xl',
    lg: 'max-w-4xl',
    xl: 'max-w-6xl',
  }
  return sizes[props.size]
})

const confirmClass = computed(() => {
  const variants = {
    primary: 'bg-blue-600 hover:bg-blue-700',
    danger: 'bg-red-600 hover:bg-red-700',
    success: 'bg-green-600 hover:bg-green-700',
  }
  return variants[props.confirmVariant]
})

const close = () => {
  emit('update:modelValue', false)
  emit('close')
}

const confirm = () => {
  emit('confirm')
}
</script>

<style scoped>
.modal-enter-active,
.modal-leave-active {
  transition: opacity 0.3s ease;
}

.modal-enter-from,
.modal-leave-to {
  opacity: 0;
}

.modal-enter-active .relative,
.modal-leave-active .relative {
  transition: transform 0.3s ease;
}

.modal-enter-from .relative,
.modal-leave-to .relative {
  transform: scale(0.95);
}
</style>
