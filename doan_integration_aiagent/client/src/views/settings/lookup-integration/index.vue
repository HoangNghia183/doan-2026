<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { ArrowRight, Copy } from 'lucide-vue-next'
import { toast } from 'vue-sonner'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import apiClient from '@/services/api'
import SettingsLayout from '../SettingsLayout.vue'

interface LookupConfig {
  enabled: boolean
  website_origin: string
  session_endpoint: string
  commerce_endpoint: string
}

interface LookupSettings extends LookupConfig {
  organization_id: string
  organization_name: string
  organization_slug: string
}

const endpoint = '/settings/lookup-integration'
const form = ref<LookupConfig>({ enabled: false, website_origin: '', session_endpoint: '', commerce_endpoint: '' })
const saved = ref<LookupSettings | null>(null)
const loading = ref(true)
const saving = ref(false)
const error = ref('')

function displayError(cause: unknown) {
  const detail = (cause as { response?: { data?: { detail?: unknown } } })?.response?.data?.detail
  if (typeof detail === 'string') return detail
  if (Array.isArray(detail) && typeof detail[0]?.msg === 'string') {
    return detail[0].msg.replace(/^Value error, /, '')
  }
  return 'Không thể tải hoặc lưu cấu hình. Vui lòng thử lại.'
}

function apply(data: LookupSettings) {
  saved.value = data
  form.value = {
    enabled: data.enabled,
    website_origin: data.website_origin,
    session_endpoint: data.session_endpoint,
    commerce_endpoint: data.commerce_endpoint,
  }
}

async function load() {
  loading.value = true
  error.value = ''
  try {
    const { data } = await apiClient.get<LookupSettings>(endpoint)
    apply(data)
  } catch (cause) {
    error.value = displayError(cause)
  } finally {
    loading.value = false
  }
}

async function save() {
  if (!saved.value || saving.value) return
  saving.value = true
  error.value = ''
  try {
    const { data } = await apiClient.put<LookupSettings>(endpoint, form.value)
    apply(data)
    toast.success('Đã lưu cấu hình tích hợp tra cứu')
  } catch (cause) {
    error.value = displayError(cause)
  } finally {
    saving.value = false
  }
}

const serialize = (value: string) => JSON.stringify(value).replace(/</g, '\\u003c')

const embedCode = computed(() => {
  const config = saved.value
  if (!config?.enabled || !config.website_origin || !config.session_endpoint || !config.commerce_endpoint) {
    return ''
  }
  return `<script>
(() => {
  let revision = 0;
  window.refreshLookupWidget = async () => {
    if (location.origin !== new URL(${serialize(config.website_origin)}).origin) return;
    const current = ++revision;
    window.ChatWidget?.destroy();
    document.getElementById('integration-lookup-widget')?.remove();
    try {
      const response = await fetch(${serialize(config.session_endpoint)}, {
        credentials: 'same-origin',
        cache: 'no-store'
      });
      if (!response.ok && response.status !== 401) throw new Error('Widget session unavailable');
      const session = response.ok ? await response.json() : null;
      if (current !== revision) return;
      if (session != null && (typeof session.chat_scope !== 'string' || !session.chat_scope)) {
        throw new Error('Invalid widget session');
      }
      const script = document.createElement('script');
      script.id = 'integration-lookup-widget';
      script.src = ${serialize(new URL('/widget.js', window.location.origin).href)};
      script.dataset.orgId = ${serialize(config.organization_slug || config.organization_id)};
      script.dataset.commerceEndpoint = ${serialize(config.commerce_endpoint)};
      script.dataset.sessionScope = session?.chat_scope || 'anonymous';
      document.body.appendChild(script);
    } catch {
      console.warn('Không thể khởi tạo phiên widget tra cứu.');
    }
  };
  void window.refreshLookupWidget();
})();
<\/script>`
})

async function copyCode() {
  if (!embedCode.value) return
  try {
    await navigator.clipboard.writeText(embedCode.value)
    toast.success('Đã sao chép mã nhúng')
  } catch {
    toast.error('Không thể sao chép. Hãy chọn mã và sao chép thủ công.')
  }
}

onMounted(load)
</script>

<template>
  <SettingsLayout wide title="Tích hợp tra cứu">
    <div v-if="loading" role="status" class="rounded-xl border border-border bg-card p-4 text-sm text-muted-foreground sm:p-6">
      Đang tải cấu hình khách thuê…
    </div>

    <div v-else-if="!saved" role="alert" class="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-destructive/30 bg-card p-4 text-sm text-destructive sm:p-6">
      <p>{{ error }}</p>
      <Button type="button" variant="outline" @click="load">Thử lại</Button>
    </div>

    <div v-else class="grid min-w-0 gap-4 lg:grid-cols-[minmax(0,3fr)_minmax(0,2fr)] lg:items-start">
      <div class="min-w-0 space-y-4">
        <form aria-labelledby="lookup-connection-title" class="rounded-xl border border-border bg-card" @submit.prevent="save">
          <header class="flex flex-wrap items-start justify-between gap-3 border-b border-border p-4 sm:px-6">
            <div>
              <h2 id="lookup-connection-title" class="text-lg font-semibold text-foreground">1. Cấu hình kết nối</h2>
              <p class="mt-1 break-words text-sm text-muted-foreground">{{ saved.organization_name }}</p>
            </div>
            <span role="status" class="rounded-md px-2 py-1 text-xs font-medium" :class="embedCode ? 'bg-accent text-accent-foreground' : 'bg-muted text-muted-foreground'">
              {{ embedCode ? 'Đã bật' : saved.enabled ? 'Thiếu cấu hình' : 'Đang tắt' }}
            </span>
          </header>

          <div class="space-y-4 p-4 sm:p-6">
            <div class="space-y-2">
              <Label for="lookup-origin">Origin website</Label>
              <Input
                id="lookup-origin"
                v-model="form.website_origin"
                type="url"
                :required="form.enabled"
                aria-describedby="lookup-origin-help"
                placeholder="https://cuahang.example.com"
                autocomplete="off"
              />
              <p id="lookup-origin-help" class="text-sm leading-5 text-muted-foreground">Nhập giao thức, tên miền và cổng nếu có. Bỏ phần đường dẫn của trang.</p>
            </div>

            <div class="space-y-2">
              <Label for="lookup-session">Đường dẫn API phiên khách</Label>
              <Input
                id="lookup-session"
                v-model="form.session_endpoint"
                :required="form.enabled"
                aria-describedby="lookup-session-help"
                placeholder="/api/shop/me"
                autocomplete="off"
              />
              <p id="lookup-session-help" class="text-sm leading-5 text-muted-foreground">Đường dẫn GET cùng origin, trả phiên của người đang đăng nhập.</p>
            </div>

            <div class="space-y-2">
              <Label for="lookup-commerce">Đường dẫn API tra cứu và đặt đơn</Label>
              <Input
                id="lookup-commerce"
                v-model="form.commerce_endpoint"
                :required="form.enabled"
                aria-describedby="lookup-commerce-help"
                placeholder="/api/shop/chat/commerce"
                autocomplete="off"
              />
              <p id="lookup-commerce-help" class="text-sm leading-5 text-muted-foreground">Đường dẫn POST cùng origin, xử lý yêu cầu tra cứu của widget.</p>
            </div>

            <label class="flex min-h-11 cursor-pointer items-start gap-3 rounded-lg border border-border bg-muted/40 px-4 py-3">
              <input v-model="form.enabled" type="checkbox" class="mt-0.5 size-4 shrink-0 accent-primary" />
              <span>
                <span class="block text-sm font-medium text-foreground">Bật tra cứu riêng qua website</span>
                <span class="mt-1 block text-sm leading-5 text-muted-foreground">Với câu hỏi về đơn riêng, chat công khai sẽ hướng khách sang website cửa hàng để đăng nhập và tra cứu.</span>
              </span>
            </label>

            <p v-if="error" role="alert" class="rounded-lg border border-destructive/30 px-3 py-2 text-sm text-destructive">{{ error }}</p>
          </div>

          <div class="flex flex-wrap items-center justify-end gap-3 border-t border-border px-4 py-3 sm:px-6">
            <Button type="submit" class="h-11 w-full sm:h-9 sm:w-auto" :disabled="saving">
              {{ saving ? 'Đang lưu…' : 'Lưu cấu hình' }}
            </Button>
          </div>
        </form>

        <section aria-labelledby="lookup-embed-title" class="min-w-0 space-y-4 rounded-xl border border-border bg-card p-4 sm:p-6">
          <div>
            <h2 id="lookup-embed-title" class="text-lg font-semibold text-foreground">2. Nhúng widget</h2>
            <p class="mt-1 text-sm leading-6 text-muted-foreground">
              Thay mã widget cũ bằng mã tra cứu ngay trước thẻ <code>&lt;/body&gt;</code> của website.
            </p>
          </div>
          <template v-if="embedCode">
            <div class="min-w-0 overflow-hidden rounded-lg border border-border">
              <div class="flex flex-wrap items-center justify-between gap-2 border-b border-border px-3 py-2 sm:px-4">
                <h3 class="text-sm font-medium text-foreground">Mã nhúng widget</h3>
                <Button type="button" variant="outline" class="h-11 sm:h-9" @click="copyCode">
                  <Copy class="size-4" :stroke-width="1.5" aria-hidden="true" />
                  Sao chép mã
                </Button>
              </div>
              <pre tabindex="0" aria-label="Mã nhúng widget" class="max-h-72 overflow-auto bg-muted/50 p-3 text-xs leading-6 text-foreground focus-visible:outline-2 focus-visible:-outline-offset-2 focus-visible:outline-ring sm:p-4"><code class="font-mono!">{{ embedCode }}</code></pre>
            </div>
            <p class="text-sm leading-6 text-muted-foreground">
              Gọi <code class="break-all">window.refreshLookupWidget()</code> sau khi khách đăng nhập, đăng xuất hoặc đổi tài khoản để widget lấy phiên mới.
            </p>
          </template>
          <p v-else class="rounded-lg border border-dashed border-border bg-muted/40 p-4 text-sm leading-6 text-muted-foreground">
            Mã nhúng sẽ xuất hiện sau khi bạn điền đủ ba trường, bật tra cứu và bấm Lưu cấu hình.
          </p>
        </section>

        <section aria-labelledby="lookup-test-title" class="space-y-3 rounded-xl border border-border bg-card p-4 sm:p-6">
          <h2 id="lookup-test-title" class="text-lg font-semibold text-foreground">3. Kiểm tra trên website</h2>
          <ol class="list-decimal space-y-2 pl-5 text-sm leading-6 text-muted-foreground">
            <li>Khi chưa đăng nhập, hỏi “Tôi có những đơn hàng nào?”. Widget cần hướng dẫn đăng nhập trước khi hiện đơn riêng.</li>
            <li>Đăng nhập bằng tài khoản có đơn hàng, hỏi lại và đối chiếu kết quả với trang đơn hàng của cửa hàng.</li>
            <li>Đổi sang tài khoản khác trên cùng tab. Kiểm tra widget hiện đơn của tài khoản mới và không trả đơn của tài khoản trước, kể cả khi hỏi bằng mã đơn.</li>
          </ol>
        </section>
      </div>

      <aside aria-labelledby="lookup-guide-title" class="min-w-0 space-y-4 rounded-xl border border-border bg-card p-4 sm:p-6">
        <div>
          <h2 id="lookup-guide-title" class="text-lg font-semibold text-foreground">Chuẩn bị phía website</h2>
          <p class="mt-1 text-sm leading-6 text-muted-foreground">Máy chủ cửa hàng xác thực phiên và kiểm tra khách có quyền xem từng đơn.</p>
        </div>

        <dl class="divide-y divide-border text-sm leading-6">
          <div class="pb-3">
            <dt class="font-semibold text-foreground">API phiên khách · GET</dt>
            <dd class="text-muted-foreground">
              Trả một <code>chat_scope</code> ổn định trong phiên đăng nhập. Khi chưa đăng nhập, trả JSON <code>null</code> hoặc HTTP <code>401</code>.
            </dd>
            <dd class="mt-2 overflow-x-auto rounded-md bg-muted/50 px-3 py-2 text-xs text-foreground"><code class="font-mono! whitespace-nowrap">{ "chat_scope": "ma-phien-mau" }</code></dd>
          </div>
          <div class="py-3">
            <dt class="font-semibold text-foreground">API tra cứu và đặt đơn · POST</dt>
            <dd class="text-muted-foreground">
              Nhận <code>content</code> và <code>scope</code> từ widget. Dựa vào cookie để xác thực và tra cứu đơn theo tài khoản đang đăng nhập.
            </dd>
            <dd class="mt-2 text-muted-foreground">
              Trả <code>{ handled: true, text }</code> khi cửa hàng đã xử lý, hoặc <code>{ handled: false }</code> để chuyển câu hỏi sang chatbot.
            </dd>
          </div>
          <div class="pt-3">
            <dt class="font-semibold text-foreground">Proxy và thanh toán</dt>
            <dd class="text-muted-foreground">
              Mã nhúng dùng <code>/api/v1</code> trên website. Chuyển tiếp đường dẫn này, gồm cả WebSocket, tới backend AI Chatbot.
            </dd>
            <dd class="mt-2 text-muted-foreground">
              Đặt đơn và thanh toán cần triển khai tại cửa hàng. Khi API trả liên kết hoặc QR, dùng <code>link: { url, label }</code> và <code>qr</code> là đường dẫn ảnh. Các URL này phải cùng origin với cửa hàng.
            </dd>
          </div>
        </dl>

        <p class="border-t border-border pt-3 text-sm leading-6 text-muted-foreground">
          Đồng bộ đơn hàng đưa dữ liệu vào bảng điều khiển. Tra cứu riêng đọc đơn qua API cửa hàng theo phiên khách.
        </p>
        <RouterLink :to="{ name: 'settings-setup-guide' }" class="inline-flex min-h-9 items-center gap-2 text-sm font-medium text-primary underline-offset-4 hover:underline">
          Hướng dẫn cài đặt chung <ArrowRight class="size-4" :stroke-width="1.5" aria-hidden="true" />
        </RouterLink>
      </aside>
    </div>
  </SettingsLayout>
</template>
