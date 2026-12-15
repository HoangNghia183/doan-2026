<script setup lang="ts">
import { Zap, Lock } from 'lucide-vue-next';
import { AppCard, AppInput, AppIconWrapper } from '@/components/base';

const webhookSecret = defineModel<string>('webhookSecret', { required: true });
const useHmac = defineModel<boolean>('useHmac', { required: true });
const alertWebhookUrl = defineModel<string>('alertWebhookUrl', { required: true });
const supportsDelta = defineModel<boolean>('supportsDelta', { required: false });

const props = withDefaults(defineProps<{
  webhookEndpoint?: string
  hideDelta?: boolean
}>(), {
  webhookEndpoint: '/api/v1/integrations/product-events',
  hideDelta: false
});
</script>

<template>
  <AppCard>
    <div class="flex items-center gap-3 mb-5">
      <AppIconWrapper color="indigo" size="md" rounded="lg">
        <Zap class="w-4 h-4" />
      </AppIconWrapper>
      <div>
        <h3 class="text-base font-semibold text-foreground font-manrope">Webhook & Độ bền</h3>
        <p class="text-xs text-muted-foreground">Cấu hình bảo mật webhook, cảnh báo lỗi và delta sync</p>
      </div>
    </div>

    <div class="space-y-4">
      <!-- Webhook Secret + Alert URL -->
      <div class="grid grid-cols-1 md:grid-cols-2 gap-4">
        <div class="space-y-1.5">
          <label class="text-xs font-semibold text-muted-foreground uppercase tracking-wider font-manrope flex items-center gap-1.5">
            <Lock class="w-3 h-3" />
            Webhook Secret (X-Webhook-Secret)
          </label>
          <AppInput
            :model-value="webhookSecret"
            @update:model-value="webhookSecret = $event"
            type="password"
            placeholder="your-webhook-secret"
          />
          <p class="text-[11px] text-muted-foreground">
            Hệ thống self-host phải gửi header này để xác thực. Để trống = không kiểm tra.
          </p>
        </div>
        <div class="space-y-1.5">
          <label class="text-xs font-semibold text-muted-foreground uppercase tracking-wider font-manrope">
            Alert Webhook URL (khi sync_failed)
          </label>
          <AppInput
            :model-value="alertWebhookUrl"
            @update:model-value="alertWebhookUrl = $event"
            placeholder="https://n8n.your-domain.com/webhook/..."
          />
          <p class="text-[11px] text-muted-foreground">
            URL nhận POST khi đồng bộ liên tiếp thất bại và bị tạm dừng.
          </p>
        </div>
      </div>

      <!-- Toggle options -->
      <div class="flex flex-wrap gap-6">
        <div class="flex items-center gap-3">
          <button
            type="button"
            role="switch"
            :aria-checked="useHmac"
            @click="useHmac = !useHmac"
            class="relative inline-flex h-5 w-9 shrink-0 cursor-pointer rounded-full border-2 border-transparent transition-colors focus:outline-none focus:ring-2 focus:ring-[#0D47A1]/30 focus:ring-offset-2"
            :class="useHmac ? 'bg-primary' : 'bg-slate-300'"
          >
            <span
              class="pointer-events-none inline-block h-4 w-4 transform rounded-full bg-card shadow transition duration-200"
              :class="useHmac ? 'translate-x-4' : 'translate-x-0'"
            />
          </button>
          <label class="cursor-pointer text-sm text-secondary-foreground font-manrope" @click="useHmac = !useHmac">
            Dùng HMAC-SHA256 thay vì so sánh trực tiếp
          </label>
        </div>

        <div v-if="!hideDelta" class="flex items-center gap-3">
          <button
            type="button"
            role="switch"
            :aria-checked="supportsDelta"
            @click="supportsDelta = !supportsDelta"
            class="relative inline-flex h-5 w-9 shrink-0 cursor-pointer rounded-full border-2 border-transparent transition-colors focus:outline-none focus:ring-2 focus:ring-[#0D47A1]/30 focus:ring-offset-2"
            :class="supportsDelta ? 'bg-primary' : 'bg-slate-300'"
          >
            <span
              class="pointer-events-none inline-block h-4 w-4 transform rounded-full bg-card shadow transition duration-200"
              :class="supportsDelta ? 'translate-x-4' : 'translate-x-0'"
            />
          </button>
          <label class="cursor-pointer text-sm text-secondary-foreground font-manrope" @click="supportsDelta = !supportsDelta">
            API hỗ trợ delta sync (<code class="text-xs bg-muted px-1 rounded">?updated_since=</code>)
          </label>
        </div>
      </div>

      <!-- Endpoint info -->
      <div class="rounded-lg bg-background p-3 text-xs text-muted-foreground space-y-1 border border-border">
        <p class="font-medium text-secondary-foreground">Endpoint nhận sự kiện từ self-host:</p>
        <code class="block text-[11px] font-mono font-semibold text-blue-600 bg-blue-50/50 p-1 rounded">POST {{ props.webhookEndpoint }}</code>
      </div>
    </div>
  </AppCard>
</template>
