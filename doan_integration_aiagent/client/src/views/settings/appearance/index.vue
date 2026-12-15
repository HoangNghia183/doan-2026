<template>
  <SettingsLayout title="Giao diện">
    <div class="space-y-6">
      <div class="rounded-xl border border-border bg-card p-6">
        <h2 class="text-lg font-semibold text-foreground mb-6">Cài đặt giao diện</h2>

        <div class="space-y-6">
          <!-- Theme Selection -->
          <div>
            <Label class="block text-sm font-medium text-secondary-foreground mb-3">Chế độ giao diện</Label>
            <div class="grid grid-cols-3 gap-4">
              <button
                v-for="theme in themes"
                :key="theme.value"
                type="button"
                @click="selectedTheme = theme.value"
                :class="[
                  'flex flex-col items-center gap-3 p-4 rounded-lg border-2 transition-colors',
                  selectedTheme === theme.value
                    ? 'border-[var(--app-primary)] bg-blue-50'
                    : 'border-border hover:border-gray-300',
                ]"
              >
                <div :class="['w-12 h-12 rounded-lg flex items-center justify-center', theme.bgClass]">
                  <component :is="theme.icon" :class="['w-6 h-6', theme.iconClass]" />
                </div>
                <span class="text-sm font-medium text-foreground">{{ theme.label }}</span>
              </button>
            </div>
          </div>

          <!-- Language -->
          <div class="space-y-1.5">
            <Label for="lang-select">Ngôn ngữ</Label>
            <Select v-model="selectedLanguage">
              <SelectTrigger id="lang-select" class="w-full max-w-xs">
                <SelectValue />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="vi">Tiếng Việt</SelectItem>
                <SelectItem value="en">English</SelectItem>
              </SelectContent>
            </Select>
          </div>

          <!-- Notification Settings -->
          <div>
            <h3 class="text-sm font-semibold text-foreground mb-4">Thông báo</h3>
            <div class="space-y-4">
              <div class="flex items-center justify-between">
                <div>
                  <p class="font-medium text-sm text-secondary-foreground">Âm thanh thông báo</p>
                  <p class="text-sm text-muted-foreground">Phát âm thanh khi có tin nhắn mới (giống Facebook)</p>
                </div>
                <Switch v-model:checked="soundEnabled" />
              </div>
              <div class="flex items-center justify-between">
                <div>
                  <p class="font-medium text-sm text-secondary-foreground">Thông báo trình duyệt (Push)</p>
                  <p class="text-sm text-muted-foreground">
                    Hiển thị thông báo pop-up khi có hội thoại mới
                    <span v-if="pushPermission === 'denied'" class="text-red-500"> — Đã bị chặn, cần bật lại trong cài đặt trình duyệt</span>
                    <span v-else-if="pushPermission === 'granted'" class="text-green-600"> — Đã cấp quyền</span>
                  </p>
                </div>
                <Switch v-model:checked="browserNotifications" @update:checked="onBrowserNotificationsToggle" />
              </div>
            </div>
          </div>

          <!-- Save Button -->
          <div class="flex justify-end pt-4 border-t border-border">
            <Button @click="saveSettings" :disabled="saving">
              <Loader2 v-if="saving" class="mr-2 h-4 w-4 animate-spin" />
              Lưu cài đặt
            </Button>
          </div>
        </div>
      </div>
    </div>
  </SettingsLayout>
</template>

<script setup lang="ts">
import {
  onMounted,
  onUnmounted,
  ref,
} from 'vue';

import {
  Loader2,
  Monitor,
  Moon,
  Sun,
} from 'lucide-vue-next';
import { toast } from 'vue-sonner';

import { Button } from '@/components/ui/button';
import { Label } from '@/components/ui/label';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select';
import { Switch } from '@/components/ui/switch';
import apiClient from '@/services/api';
import { applyInterfaceTheme } from '@/utils/interfaceTheme';

import SettingsLayout from '../SettingsLayout.vue';

const themes = [
  { value: 'light', label: 'Sáng', icon: Sun, bgClass: 'bg-yellow-100', iconClass: 'text-yellow-600' },
  { value: 'dark', label: 'Tối', icon: Moon, bgClass: 'bg-gray-800', iconClass: 'text-gray-200' },
  { value: 'system', label: 'Hệ thống', icon: Monitor, bgClass: 'bg-blue-100', iconClass: 'text-blue-600' },
]

const selectedTheme = ref('light')
const selectedLanguage = ref('vi')
const soundEnabled = ref(true)
const browserNotifications = ref(false)
const pushPermission = ref<NotificationPermission>('default')
const saving = ref(false)

// ── Notification sound (Facebook-style ping) ─────────────────────────────────

let audioCtx: AudioContext | null = null

function playNotificationSound() {
  try {
    if (!audioCtx) audioCtx = new AudioContext()
    const ctx = audioCtx
    const oscillator = ctx.createOscillator()
    const gainNode = ctx.createGain()
    oscillator.connect(gainNode)
    gainNode.connect(ctx.destination)
    oscillator.type = 'sine'
    oscillator.frequency.setValueAtTime(880, ctx.currentTime)
    oscillator.frequency.exponentialRampToValueAtTime(440, ctx.currentTime + 0.1)
    gainNode.gain.setValueAtTime(0.3, ctx.currentTime)
    gainNode.gain.exponentialRampToValueAtTime(0.001, ctx.currentTime + 0.4)
    oscillator.start(ctx.currentTime)
    oscillator.stop(ctx.currentTime + 0.4)
  } catch {
    // AudioContext not available
  }
}

// ── Browser Push Notification ─────────────────────────────────────────────────

async function requestPushPermission(): Promise<NotificationPermission> {
  if (!('Notification' in window)) return 'denied'
  if (Notification.permission === 'granted') return 'granted'
  if (Notification.permission === 'denied') return 'denied'
  return await Notification.requestPermission()
}

async function onBrowserNotificationsToggle(enabled: boolean) {
  if (enabled) {
    const perm = await requestPushPermission()
    pushPermission.value = perm
    if (perm !== 'granted') {
      browserNotifications.value = false
      toast.error('Trình duyệt chưa cấp quyền thông báo. Hãy cho phép trong cài đặt trình duyệt.')
    }
  }
}

function showPushNotification(title: string, body: string) {
  if (!browserNotifications.value || Notification.permission !== 'granted') return
  try {
    new Notification(title, { body, icon: '/chatbot-mark.svg' })
  } catch { /* ignore */ }
}

// ── WS event listener ─────────────────────────────────────────────────────────

function onNewMessage() {
  if (soundEnabled.value) playNotificationSound()
}

// ── DB persistence ────────────────────────────────────────────────────────────

async function loadSettings() {
  try {
    const res = await apiClient.get('/settings')
    const s = res.data?.settings || {}
    if (s.ui_theme) selectedTheme.value = s.ui_theme
    if (s.ui_language) selectedLanguage.value = s.ui_language
    if (typeof s.notification_sound === 'boolean') soundEnabled.value = s.notification_sound
    if (typeof s.push_notifications_enabled === 'boolean') browserNotifications.value = s.push_notifications_enabled
  } catch {
    // Fallback to localStorage for legacy
    const t = localStorage.getItem('theme')
    if (t) selectedTheme.value = t
    const l = localStorage.getItem('language')
    if (l) selectedLanguage.value = l
    const snd = localStorage.getItem('soundEnabled')
    if (snd !== null) soundEnabled.value = snd === 'true'
  }
}

const saveSettings = async () => {
  saving.value = true
  try {
    await apiClient.put('/settings', {
      settings: {
        ui_theme: selectedTheme.value,
        ui_language: selectedLanguage.value,
        notification_sound: soundEnabled.value,
        push_notifications_enabled: browserNotifications.value,
      },
    })
    // Mirror to localStorage for non-org contexts (widget etc.)
    localStorage.setItem('theme', selectedTheme.value)
    applyInterfaceTheme(selectedTheme.value)
    localStorage.setItem('language', selectedLanguage.value)
    toast.success('Đã lưu cài đặt giao diện')
  } catch {
    toast.error('Không thể lưu cài đặt')
  } finally {
    saving.value = false
  }
}

onMounted(async () => {
  if ('Notification' in window) {
    pushPermission.value = Notification.permission
  }
  await loadSettings()
  window.addEventListener('ws:new_message', onNewMessage)
})

onUnmounted(() => {
  window.removeEventListener('ws:new_message', onNewMessage)
})
</script>
