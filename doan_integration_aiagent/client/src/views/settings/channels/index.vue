<template>
  <SettingsLayout title="Kênh Facebook Fanpage" wide>
    <Alert v-if="!isAdmin" variant="destructive">
      <AlertCircle class="size-4" aria-hidden="true" />
      <AlertDescription>Cần quyền quản trị để cấu hình kênh Facebook Fanpage</AlertDescription>
    </Alert>
    <div v-else-if="loading" class="flex items-center justify-center gap-2 py-12 text-sm text-muted-foreground" role="status">
      <Loader2 class="size-4 animate-spin" aria-hidden="true" />
      Đang tải cấu hình
    </div>

    <div v-else class="grid min-w-0 items-start gap-4 lg:grid-cols-[minmax(0,3fr)_minmax(0,2fr)]">
      <section class="tenant-records-panel overflow-hidden" aria-labelledby="fanpage-configuration">
        <header class="flex flex-wrap items-center justify-between gap-2 border-b border-border px-4 py-3 sm:px-5">
          <h2 id="fanpage-configuration" class="flex items-center gap-2 text-base font-semibold">
            <MessageCircle class="size-4 text-muted-foreground" stroke-width="1.5" aria-hidden="true" />
            Cấu hình Messenger
          </h2>
          <span class="tenant-records-state" :data-tone="fbStatus === 'connected' ? 'success' : fbStatus === 'error' ? 'danger' : undefined">
            {{ fbStatusLabel }}
          </span>
        </header>

        <form class="grid min-w-0 gap-4 p-4 sm:p-5" @submit.prevent="saveFacebook">
          <p v-if="fbConn?.last_error" role="alert" class="break-words text-sm text-destructive">{{ fbConn.last_error }}</p>
          <div class="grid min-w-0 gap-4 sm:grid-cols-2">
            <div class="grid min-w-0 gap-1.5">
              <Label for="fb-page-id">Page ID</Label>
              <Input id="fb-page-id" v-model.trim="fbForm.channel_external_id" required autocomplete="off" class="h-11" />
            </div>
            <div class="grid min-w-0 gap-1.5">
              <Label for="fb-app-id">Meta App ID</Label>
              <Input id="fb-app-id" v-model="fbForm.channel_app_id" autocomplete="off" class="h-11" />
            </div>
          </div>

          <fieldset class="grid min-w-0 gap-4 border-t border-border pt-3">
            <legend class="pr-2 text-sm font-semibold">Xác thực</legend>
            <div class="grid min-w-0 gap-1.5">
              <Label for="fb-verify">Verify token</Label>
              <Input id="fb-verify" v-model="fbForm.verify_token" type="password" autocomplete="new-password"
                :placeholder="fbConn?.verify_token_set ? 'Đã lưu' : 'Nhập token xác minh trên Meta'" class="h-11" />
            </div>
            <div class="grid min-w-0 gap-1.5">
              <Label for="fb-page-token">Page Access Token</Label>
              <Input id="fb-page-token" v-model="fbForm.access_token" type="password" autocomplete="new-password"
                :placeholder="fbConn?.access_token_set ? 'Đã lưu' : 'Nhập token của Fanpage'" class="h-11" />
            </div>
            <div class="grid min-w-0 gap-1.5">
              <Label for="fb-app-secret">Meta App Secret</Label>
              <Input id="fb-app-secret" v-model="fbForm.app_secret" type="password" autocomplete="new-password"
                :placeholder="fbConn?.app_secret_set ? 'Đã lưu' : 'Nhập App Secret để xác thực chữ ký webhook'" class="h-11" />
            </div>
            <p v-if="fbConn?.verify_token_set || fbConn?.access_token_set || fbConn?.app_secret_set" class="text-xs text-muted-foreground">
              Để trống trường đã lưu nếu bạn muốn giữ giá trị hiện tại
            </p>
          </fieldset>

          <div class="flex flex-wrap items-center justify-between gap-3 border-t border-border pt-4">
            <p v-if="fbMsg" :role="fbErr ? 'alert' : 'status'" class="min-w-0 break-words text-sm" :class="fbErr ? 'text-destructive' : 'text-muted-foreground'">{{ fbMsg }}</p>
            <Button type="submit" class="ml-auto min-h-11" :disabled="fbSaving || !fbForm.channel_external_id.trim()">
              <Loader2 v-if="fbSaving" class="size-4 animate-spin" aria-hidden="true" />
              <Save v-else class="size-4" aria-hidden="true" />
              Lưu cấu hình
            </Button>
          </div>
        </form>
      </section>

      <section class="tenant-records-panel grid min-w-0 gap-3 p-4 sm:p-5" aria-labelledby="fanpage-webhook">
        <h2 id="fanpage-webhook" class="flex items-center gap-2 text-base font-semibold">
          <Link2 class="size-4 text-muted-foreground" stroke-width="1.5" aria-hidden="true" />
          Webhook
        </h2>
        <code class="min-w-0 break-all rounded-md border border-border bg-muted/50 px-3 py-2 text-xs text-foreground">{{ facebookWebhookUrl() }}</code>
        <p class="text-sm text-muted-foreground">Meta cần một Callback URL truy cập công khai qua HTTPS</p>
        <div class="flex flex-wrap items-center gap-3">
          <Button type="button" variant="outline" class="min-h-11" @click="copyText(facebookWebhookUrl())">
            <Copy class="size-4" aria-hidden="true" />
            Sao chép URL
          </Button>
          <RouterLink to="/dashboard/docs/facebook-fanpage-setup" class="inline-flex min-h-11 items-center gap-1 text-sm font-medium text-primary hover:underline">
            Hướng dẫn kết nối <ArrowUpRight class="size-4" aria-hidden="true" />
          </RouterLink>
        </div>
        <p v-if="copyMessage" role="status" class="text-xs text-muted-foreground">{{ copyMessage }}</p>
      </section>
    </div>
  </SettingsLayout>
</template>

<script setup lang="ts">
import {
  AlertCircle,
  ArrowUpRight,
  Link2,
  Copy,
  Loader2,
  MessageCircle,
  Save,
} from 'lucide-vue-next';
import { computed, onMounted, reactive, ref } from 'vue';

import {
  Alert,
  AlertDescription,
} from '@/components/ui/alert';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import SettingsLayout from '@/views/settings/SettingsLayout.vue';
import '@/assets/tenant-records.css';

import {
  type ChannelConnectionPublic,
  facebookWebhookUrl,
  listChannelConnections,
  putChannelConnection,
} from '@/services/channelConnections';

const isAdmin = computed(() => {
  try {
    const u = JSON.parse(localStorage.getItem('user_info') || '{}');
    return u.role === 'admin' || u.role === 'tenant_admin';
  } catch {
    return false;
  }
});

const loading = ref(true);
const connections = ref<ChannelConnectionPublic[]>([]);

const fbConn = computed(() =>
  connections.value.find((c) => c.channel === 'FACEBOOK' || c.channel === 'facebook'),
);

const fbStatus = computed(() => fbConn.value?.status?.toLowerCase() ?? '')
const fbStatusLabel = computed(() => ({
  connected: 'Đã kết nối',
  disconnected: 'Chưa kết nối',
  error: 'Lỗi kết nối',
}[fbStatus.value] ?? 'Chưa cấu hình'))
const copyMessage = ref('')

const fbForm = reactive({
  channel_external_id: '',
  verify_token: '',
  access_token: '',
  channel_app_id: '',
  app_secret: '',
});

const fbSaving = ref(false);
const fbMsg = ref('');
const fbErr = ref(false);

function applyFromList() {
  if (fbConn.value) {
    fbForm.channel_external_id = fbConn.value.channel_external_id ?? '';
    fbForm.channel_app_id = fbConn.value.channel_app_id ?? '';
    fbForm.verify_token = '';
    fbForm.access_token = '';
    fbForm.app_secret = '';
  }
}

async function load() {
  loading.value = true;
  try {
    connections.value = await listChannelConnections();
    applyFromList();
  } catch {
    connections.value = [];
  } finally {
    loading.value = false;
  }
}

async function saveFacebook() {
  fbMsg.value = '';
  fbErr.value = false;
  fbSaving.value = true;
  try {
    await putChannelConnection('facebook', {
      channel_external_id: fbForm.channel_external_id.trim(),
      ...(fbForm.verify_token.trim() ? { verify_token: fbForm.verify_token.trim() } : {}),
      ...(fbForm.access_token.trim() ? { access_token: fbForm.access_token.trim() } : {}),
      ...(fbForm.channel_app_id.trim() ? { channel_app_id: fbForm.channel_app_id.trim() } : {}),
      ...(fbForm.app_secret.trim() ? { app_secret: fbForm.app_secret.trim() } : {}),
      status: 'connected',
    });
    fbMsg.value = 'Đã lưu cấu hình Facebook.';
    await load();
  } catch (e: unknown) {
    fbErr.value = true;
    fbMsg.value =
      (e as { response?: { data?: { detail?: string } } })?.response?.data?.detail
      || (e as Error).message
      || 'Lỗi lưu';
  } finally {
    fbSaving.value = false;
  }
}

async function copyText(text: string) {
  copyMessage.value = ''
  try {
    await navigator.clipboard.writeText(text)
    copyMessage.value = 'Đã sao chép URL'
  } catch {
    copyMessage.value = 'Bạn có thể chọn và sao chép URL trực tiếp'
  }
}

onMounted(() => {
  if (isAdmin.value) {
    void load();
  }
});
</script>
