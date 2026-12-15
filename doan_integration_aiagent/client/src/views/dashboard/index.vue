<script setup lang="ts">
import {
  computed,
  onMounted,
  onUnmounted,
  ref,
} from 'vue';

import { LogOut, Menu } from 'lucide-vue-next';
import { useRouter } from 'vue-router';

import Sidebar from '@/components/Sidebar.vue';
import LogoutDialog from '@/components/LogoutDialog.vue';
import NotificationBell from '@/components/NotificationBell.vue';
import {
  Avatar,
  AvatarFallback,
} from '@/components/ui/avatar';
import { Button } from '@/components/ui/button';
import {
  Sheet,
  SheetContent,
  SheetTitle,
} from '@/components/ui/sheet';
import {
  Tooltip,
  TooltipContent,
  TooltipTrigger,
} from '@/components/ui/tooltip';
import { useAuth } from '@/composables/useAuth';
import { useNotifications } from '@/composables/useNotifications';
import { useWebSocket } from '@/composables/useWebSocket';

defineOptions({
  name: 'DashboardShell',
})

const router = useRouter()

const {
  currentUser,
  currentOrganization,
  displayName,
  isAdmin,
  loadOrganizations,
  loadUser,
  clearUser,
} = useAuth()
const staffId = computed(() => currentUser.value?.id || '')
const userName = computed(() => displayName.value)
const userRole = computed(() => currentUser.value?.role)
const currentTenantName = computed(() => currentOrganization.value?.name
  || (!isAdmin.value ? currentUser.value?.organization_name : null) || 'Đang tải tên khách thuê')
const userInitials = computed(() => {
  return userName.value
    .split(' ')
    .map((part) => part[0])
    .join('')
    .toUpperCase()
    .slice(0, 2)
})

const unreads = ref(0)
const mobileMenuOpen = ref(false)
const showLogoutDialog = ref(false)

const { connected: wsConnected } = useWebSocket(staffId)
const {
  notifications, unreadCount,
  connect: connectNotif, disconnect: disconnectNotif,
  markRead, markAllRead, clear: clearNotifications,
} = useNotifications()

const logout = () => {
  clearUser()
  router.push('/login')
}

const confirmLogout = () => {
  showLogoutDialog.value = false
  logout()
}

onMounted(async () => {
  await loadUser()
  if (isAdmin.value) {
    await loadOrganizations()
  }
  const token = localStorage.getItem('auth_token') || ''
  if (staffId.value && token) {
    connectNotif(staffId.value, token)
  }

  addEventListener('ws:new_message', countUnread)
})

function countUnread() {
  unreads.value++
}

onUnmounted(() => {
  disconnectNotif()
  removeEventListener('ws:new_message', countUnread)
})
</script>

<template>
  <div class="flex h-dvh overflow-hidden bg-background">
    <!-- Mobile expanded sidebar (overlay) -->
    <Sheet v-model:open="mobileMenuOpen">
      <SheetContent side="left" class="w-64 p-0 sm:max-w-64">
        <SheetTitle class="sr-only">Điều hướng AI Chatbot</SheetTitle>
        <Sidebar
          :user-role="userRole"
          :unreads="unreads"
          :mobile="true"
          @navigate="mobileMenuOpen = false"
        />
      </SheetContent>
    </Sheet>

    <!-- Desktop fixed sidebar -->
    <Sidebar
      class="hidden lg:flex"
      :user-role="userRole"
      :unreads="unreads"
    />

    <!-- Main content -->
    <main class="min-w-0 flex-1 lg:ml-[248px]">
      <div class="flex h-full flex-col">
        <header class="shrink-0 border-b border-border bg-card px-3 py-2 sm:px-6">
          <div class="flex min-h-11 items-center justify-between gap-2">
            <div class="flex min-w-0 items-center gap-2">
              <button type="button" class="grid size-11 shrink-0 place-items-center rounded-lg text-foreground hover:bg-muted lg:hidden"
                aria-label="Mở menu điều hướng" :aria-expanded="mobileMenuOpen" @click="mobileMenuOpen = true">
                <Menu class="size-[18px]" />
              </button>
              <div class="min-w-0" :title="currentTenantName">
              <p class="text-xs text-muted-foreground">
                Khách thuê hiện tại
              </p>
              <p class="truncate text-sm font-semibold text-foreground sm:text-base">
                {{ currentTenantName }}
              </p>
              </div>
            </div>

            <div class="flex items-center gap-2 sm:gap-3">
              <NotificationBell
                :notifications="notifications"
                :unread-count="unreadCount"
                @mark-read="markRead"
                @mark-all-read="markAllRead"
                @clear="clearNotifications"
              />

              <div class="hidden items-center gap-2 sm:flex">
                <Avatar class="size-8 shrink-0">
                  <AvatarFallback class="bg-accent text-accent-foreground">
                    {{ userInitials }}
                  </AvatarFallback>
                </Avatar>
                <div class="hidden min-w-0 sm:block">
                  <div class="truncate text-sm font-bold text-foreground">
                    {{ userName }}
                  </div>
                </div>
              </div>

              <Tooltip>
                <TooltipTrigger as-child>
                  <Button
                    variant="outline"
                    size="icon"
                    class="size-11 text-muted-foreground"
                    aria-label="Đăng xuất"
                    @click="showLogoutDialog = true"
                  >
                    <LogOut class="h-4 w-4" />
                  </Button>
                </TooltipTrigger>
                <TooltipContent>Đăng xuất</TooltipContent>
              </Tooltip>
            </div>
          </div>
        </header>

        <p v-if="!wsConnected" role="status" class="border-b border-border bg-muted px-4 py-1 text-xs text-muted-foreground sm:px-6">
          Đang kết nối lại cập nhật trực tiếp…
        </p>

        <div class="min-h-0 flex-1 overflow-auto">
          <router-view />
        </div>
      </div>
    </main>

    <LogoutDialog v-model:open="showLogoutDialog" @confirm="confirmLogout" />

  </div>
</template>
