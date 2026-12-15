<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { ArrowRight, Copy } from 'lucide-vue-next'

import { Button } from '@/components/ui/button'
import apiClient from '@/services/api'
import SettingsLayout from '../SettingsLayout.vue'

const sections = [
  { id: 'chuan-bi', label: 'Chuẩn bị' },
  { id: 'nhung-widget', label: 'Nhúng widget' },
  { id: 'dong-bo', label: 'Đồng bộ dữ liệu' },
  { id: 'tra-cuu', label: 'Tích hợp tra cứu' },
  { id: 'kiem-tra', label: 'Kiểm tra kết nối' },
]

const org = ref<{ id: string; name: string } | null>(null)
const loadingOrg = ref(true)
const connectionMode = ref<'direct' | 'proxy'>('direct')
const copyStatus = ref('')

const embedCode = computed(() => {
  if (!org.value) return ''
  const origin = window.location.origin
  const apiBase = new URL(apiClient.defaults.baseURL || '/api/v1', origin).href.replace(/\/$/, '')
  const configuredWs = import.meta.env.VITE_WS_BASE_URL?.trim()
  const wsBase = new URL(configuredWs || apiBase, origin).href.replace(/^http/, 'ws').replace(/\/$/, '').replace(/\/staff$/, '')
  const connection = connectionMode.value === 'direct'
    ? [`  data-api-base="${apiBase}"`, `  data-ws-base="${wsBase}"`]
    : []
  return [
    '<script',
    `  src="${origin}/widget.js"`,
    `  data-org-id="${org.value.id}"`,
    ...connection,
    '  data-position="right"',
    '  data-language="vi"',
    '></' + 'script>',
  ].join('\n')
})

async function loadOrganization() {
  loadingOrg.value = true
  try {
    const { data } = await apiClient.get<{ organization: { id: string; name: string } }>('/settings/widget')
    org.value = data.organization
  } catch {
    org.value = null
  } finally {
    loadingOrg.value = false
  }
}

async function copyCode() {
  if (!embedCode.value) return
  try {
    await navigator.clipboard.writeText(embedCode.value)
    copyStatus.value = 'Đã sao chép mã nhúng.'
  } catch {
    copyStatus.value = 'Hãy chọn đoạn mã và sao chép thủ công.'
  }
}

onMounted(loadOrganization)
</script>

<template>
  <SettingsLayout wide title="Hướng dẫn cài đặt">
    <div class="grid min-w-0 gap-6 lg:grid-cols-[minmax(0,1fr)_12rem] lg:items-start">
      <nav aria-label="Nội dung hướng dẫn" class="rounded-xl border border-border bg-card p-4 lg:sticky lg:top-0 lg:order-2">
        <h2 class="mb-2 text-sm font-semibold text-foreground">Trong trang này</h2>
        <ol class="grid grid-cols-2 gap-1 lg:grid-cols-1">
          <li v-for="section in sections" :key="section.id">
            <a :href="'#' + section.id" class="block rounded-md px-2 py-2 text-sm text-muted-foreground hover:bg-accent hover:text-accent-foreground focus-visible:outline-2 focus-visible:outline-ring">
              {{ section.label }}
            </a>
          </li>
        </ol>
      </nav>

      <div class="min-w-0 space-y-4">
        <section id="chuan-bi" aria-labelledby="chuan-bi-title" class="scroll-mt-4 space-y-3 rounded-xl border border-border bg-card p-4 sm:p-6">
          <h2 id="chuan-bi-title" class="text-lg font-semibold text-foreground">1. Chuẩn bị</h2>
          <ol class="list-decimal space-y-2 pl-5 text-sm leading-6 text-muted-foreground">
            <li>Kiểm tra tên khách thuê ở đầu bảng điều khiển. Quản trị viên hệ thống có thể đổi khách thuê từ trang <strong>Quản lý khách thuê</strong>.</li>
            <li>
              Trong <RouterLink :to="{ name: 'settings-api-keys' }" class="font-medium text-primary underline-offset-4 hover:underline">Khóa API</RouterLink>,
              thêm và kiểm tra một khóa <strong>Chat</strong>. Mô hình ở vị trí 1 được thử trước. Khóa <strong>Embedding</strong> được cấu hình riêng để tìm kiếm sản phẩm và tài liệu.
            </li>
            <li>
              Trong <RouterLink :to="{ name: 'settings-general' }" class="font-medium text-primary underline-offset-4 hover:underline">Thiết lập chung</RouterLink>,
              chỉnh giao diện và lời chào widget, sau đó lưu thay đổi.
            </li>
          </ol>
        </section>

        <section id="nhung-widget" aria-labelledby="nhung-widget-title" class="scroll-mt-4 space-y-4 rounded-xl border border-border bg-card p-4 sm:p-6">
          <div>
            <h2 id="nhung-widget-title" class="text-lg font-semibold text-foreground">2. Nhúng widget</h2>
            <p class="mt-1 text-sm leading-6 text-muted-foreground">
              Dán một đoạn mã nhúng vào mẫu trang của website, ngay trước <code class="rounded bg-muted px-1 text-foreground">&lt;/body&gt;</code>.
            </p>
          </div>

          <p v-if="loadingOrg" role="status" class="text-sm text-muted-foreground">Đang tải thông tin khách thuê…</p>
          <div v-else-if="!org" role="alert" class="flex flex-wrap items-center gap-3 rounded-lg border border-border bg-muted/40 p-3 text-sm text-foreground">
            Không tải được mã nhúng của khách thuê hiện tại.
            <Button type="button" size="sm" variant="outline" @click="loadOrganization">Thử lại</Button>
          </div>
          <template v-else>
            <fieldset class="space-y-2" @change="copyStatus = ''">
              <legend class="mb-2 text-sm font-medium text-foreground">Cách widget kết nối API</legend>
              <div class="flex flex-wrap gap-x-6 gap-y-2 text-sm text-foreground">
                <label class="flex min-h-11 cursor-pointer items-center gap-2 sm:min-h-9">
                  <input v-model="connectionMode" type="radio" name="widget-connection" value="direct" class="size-4 accent-primary" />
                  Gọi trực tiếp API
                </label>
                <label class="flex min-h-11 cursor-pointer items-center gap-2 sm:min-h-9">
                  <input v-model="connectionMode" type="radio" name="widget-connection" value="proxy" class="size-4 accent-primary" />
                  Qua proxy của website
                </label>
              </div>
              <p class="text-sm leading-6 text-muted-foreground">
                {{ connectionMode === 'direct'
                  ? 'Backend cần cho phép origin của website trong CORS. Khi triển khai công khai, dùng địa chỉ HTTPS và WSS có thể truy cập từ trình duyệt.'
                  : 'Website cần chuyển tiếp /api/v1, gồm cả WebSocket, sang backend AI Chatbot.' }}
              </p>
            </fieldset>

            <div class="overflow-hidden rounded-lg border border-border">
              <div class="flex flex-wrap items-center justify-between gap-2 border-b border-border px-3 py-2 sm:px-4">
                <div class="min-w-0">
                  <h3 class="text-sm font-semibold text-foreground">Bắt đầu nhanh</h3>
                  <p class="break-words text-xs text-muted-foreground">Mã nhúng cho {{ org.name }}</p>
                </div>
                <Button type="button" size="sm" class="h-11 sm:h-9" @click="copyCode">
                  <Copy class="size-4" :stroke-width="1.5" aria-hidden="true" />
                  Sao chép mã
                </Button>
              </div>
              <pre aria-label="Mã nhúng widget" tabindex="0" class="overflow-x-auto bg-muted/50 p-3 text-xs leading-6 text-foreground focus-visible:outline-2 focus-visible:-outline-offset-2 focus-visible:outline-ring sm:p-4 sm:text-sm"><code class="font-mono!">{{ embedCode }}</code></pre>
            </div>
            <p v-if="copyStatus" role="status" class="text-sm text-muted-foreground">{{ copyStatus }}</p>
            <p class="text-sm leading-6 text-muted-foreground">
              Đặt <code>data-position="left"</code> để chuyển widget sang trái hoặc <code>data-language="en"</code> để dùng tiếng Anh.
            </p>
            <p class="text-sm leading-6 text-muted-foreground">
              Mã nhúng dùng ID khách thuê. Giữ khóa API mô hình và token đồng bộ ở phía máy chủ.
            </p>
          </template>
        </section>

        <section id="dong-bo" aria-labelledby="dong-bo-title" class="scroll-mt-4 space-y-3 rounded-xl border border-border bg-card p-4 sm:p-6">
          <h2 id="dong-bo-title" class="text-lg font-semibold text-foreground">3. Đồng bộ dữ liệu cửa hàng</h2>
          <div class="grid gap-3 sm:grid-cols-2">
            <div class="rounded-lg border border-border p-3 sm:p-4">
              <h3 class="text-sm font-semibold text-foreground">Sản phẩm</h3>
              <p class="mt-1 text-sm leading-6 text-muted-foreground">Mở tab <strong>Đồng bộ API</strong>, nhập địa chỉ API nguồn, xác thực và đường dẫn mảng. Bấm <strong>Test kết nối</strong> rồi ánh xạ mã, tên, giá, ảnh và tồn kho.</p>
              <RouterLink :to="{ name: 'products' }" class="mt-2 inline-flex min-h-9 items-center gap-2 text-sm font-medium text-primary hover:underline">
                Mở Sản phẩm <ArrowRight class="size-4" aria-hidden="true" />
              </RouterLink>
            </div>
            <div class="rounded-lg border border-border p-3 sm:p-4">
              <h3 class="text-sm font-semibold text-foreground">Đơn hàng</h3>
              <p class="mt-1 text-sm leading-6 text-muted-foreground">Nhập endpoint danh sách đơn và kiểm tra kết nối. Ánh xạ mã đơn, khách hàng, ngày tạo, tổng tiền, trạng thái đơn và trạng thái thanh toán.</p>
              <RouterLink :to="{ name: 'orders', query: { tab: 'sync' } }" class="mt-2 inline-flex min-h-9 items-center gap-2 text-sm font-medium text-primary hover:underline">
                Mở Đơn hàng → Đồng bộ API <ArrowRight class="size-4" aria-hidden="true" />
              </RouterLink>
            </div>
          </div>
          <p class="text-sm leading-6 text-muted-foreground">Ở mỗi mục, bấm <strong>Lưu cấu hình</strong>, sau đó chọn <strong>Đồng bộ ngay</strong> và xem kết quả trong lịch sử đồng bộ.</p>
        </section>

        <section id="tra-cuu" aria-labelledby="tra-cuu-title" class="scroll-mt-4 space-y-3 rounded-xl border border-border bg-card p-4 sm:p-6">
          <h2 id="tra-cuu-title" class="text-lg font-semibold text-foreground">4. Tích hợp tra cứu theo tài khoản</h2>
          <ol class="list-decimal space-y-2 pl-5 text-sm leading-6 text-muted-foreground">
            <li>Chuẩn bị hai API trên website cửa hàng. API phiên khách trả <code>chat_scope</code> khi đã đăng nhập. API tra cứu xử lý câu hỏi, kiểm tra phiên và chỉ trả đơn thuộc tài khoản đó.</li>
            <li>Nhập origin của website và hai đường dẫn trong <strong>Tích hợp tra cứu</strong>. Chọn <strong>Bật tra cứu riêng qua website</strong> rồi lưu cấu hình.</li>
            <li>Thay mã nhúng cơ bản bằng mã ở trang tích hợp. Mã này dùng proxy <code>/api/v1</code> của website theo mặc định. Gọi <code class="break-all">window.refreshLookupWidget()</code> sau khi đăng nhập, đăng xuất hoặc đổi tài khoản.</li>
          </ol>
          <p class="text-sm leading-6 text-muted-foreground">Việc tạo đơn và thanh toán qua chat cần API cửa hàng hỗ trợ. Đồng bộ đơn hàng phục vụ dữ liệu quản trị, còn tra cứu riêng đọc dữ liệu từ website theo phiên đăng nhập.</p>
          <RouterLink :to="{ name: 'settings-lookup-integration' }" class="inline-flex min-h-9 items-center gap-2 text-sm font-medium text-primary hover:underline">
            Mở Tích hợp tra cứu <ArrowRight class="size-4" aria-hidden="true" />
          </RouterLink>
        </section>

        <section id="kiem-tra" aria-labelledby="kiem-tra-title" class="scroll-mt-4 space-y-3 rounded-xl border border-border bg-card p-4 sm:p-6">
          <h2 id="kiem-tra-title" class="text-lg font-semibold text-foreground">5. Kiểm tra trên website</h2>
          <dl class="divide-y divide-border text-sm leading-6">
            <div class="pb-3">
              <dt class="font-semibold text-foreground">Widget hiển thị và trả lời</dt>
              <dd class="text-muted-foreground">Mở cửa hàng, gửi một câu chào và kiểm tra tin nhắn trong <strong>Hội thoại</strong> của đúng khách thuê. Nếu widget không hiện hoặc không trả lời, kiểm tra tải <code>widget.js</code>, địa chỉ API, proxy hoặc CORS và khóa Chat ở vị trí 1.</dd>
            </div>
            <div class="py-3">
              <dt class="font-semibold text-foreground">Trình duyệt cho phép kết nối</dt>
              <dd class="text-muted-foreground">Nếu website áp dụng CSP, kiểm tra <code>script-src</code> cho mã widget và <code>connect-src</code> cho API và WebSocket. Website HTTPS cần các kết nối HTTPS/WSS.</dd>
            </div>
            <div class="pt-3">
              <dt class="font-semibold text-foreground">Tra cứu đúng tài khoản</dt>
              <dd class="text-muted-foreground">Thử trước khi đăng nhập, rồi thử bằng hai tài khoản khách có đơn khác nhau. Mỗi tài khoản chỉ được thấy đơn của mình. Khi đổi tài khoản, widget phải lấy phiên mới.</dd>
            </div>
          </dl>
        </section>
      </div>
    </div>
  </SettingsLayout>
</template>
