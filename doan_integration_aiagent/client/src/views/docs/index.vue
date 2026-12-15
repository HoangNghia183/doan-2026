<template>
  <div class="min-h-full bg-background font-manrope">
    <header class="border-b border-border bg-card px-4 py-4 sm:px-6">
      <h1 class="text-2xl font-semibold text-foreground">Trung tâm tài liệu</h1>
    </header>

    <div class="mx-auto min-w-0 max-w-6xl p-4 sm:p-6">
      <section class="overflow-hidden rounded-xl border border-border bg-card divide-y divide-border" aria-label="Nhóm tài liệu">
        <article v-for="group in docGroups" :key="group.id" class="min-w-0">
          <button
            type="button"
            class="flex min-h-14 w-full items-center gap-3 px-4 py-3 text-left transition-colors hover:bg-muted/60 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-inset focus-visible:ring-ring"
            :aria-expanded="expandedGroups.includes(group.id)"
            :aria-controls="expandedGroups.includes(group.id) ? 'docs-group-' + group.id : undefined"
            @click="toggleGroup(group.id)"
          >
            <component :is="group.icon" class="size-[18px] shrink-0 text-muted-foreground" stroke-width="1.5" aria-hidden="true" />
            <span class="min-w-0 flex-1 break-words text-sm font-semibold">{{ group.label }}</span>
            <span class="shrink-0 text-xs text-muted-foreground tabular-nums" :aria-label="group.items.length + ' tài liệu'">{{ group.items.length }}</span>
            <ChevronDown
              class="size-4 shrink-0 text-muted-foreground transition-transform motion-reduce:transition-none"
              :class="{ 'rotate-180': expandedGroups.includes(group.id) }"
              aria-hidden="true"
            />
          </button>

          <ul v-if="expandedGroups.includes(group.id)" :id="'docs-group-' + group.id" class="grid min-w-0 gap-1 border-t border-border bg-muted/30 p-2 sm:grid-cols-2">
            <li v-for="item in group.items" :key="item.page" class="min-w-0">
              <button
                type="button"
                class="group flex min-h-11 w-full min-w-0 items-center gap-3 rounded-md px-3 py-2 text-left text-sm transition-colors hover:bg-accent hover:text-primary focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-inset focus-visible:ring-ring"
                @click="openDoc(item.page, item.label)"
              >
                <FileText class="size-4 shrink-0 text-muted-foreground group-hover:text-primary" stroke-width="1.5" aria-hidden="true" />
                <span class="min-w-0 break-words">{{ item.label }}</span>
              </button>
            </li>
          </ul>
        </article>
      </section>
    </div>

    <Dialog :open="dialogOpen" @update:open="dialogOpen = $event">
      <DialogContent
        class="flex h-[90dvh] w-[calc(100%-2rem)] max-w-5xl flex-col gap-0 overflow-hidden bg-card p-0 font-manrope sm:max-w-5xl"
      >
        <DialogHeader
          class="shrink-0 border-b border-border px-4 py-4 sm:px-6"
        >
          <div class="min-w-0 pr-12">
            <DialogTitle class="break-words text-lg font-semibold text-foreground">
              {{ activeDocLabel || 'Xem tài liệu' }}
            </DialogTitle>
            <DialogDescription class="sr-only">
              Nội dung tài liệu
            </DialogDescription>
          </div>
        </DialogHeader>

        <div class="min-h-0 flex-1 overflow-auto px-4 py-4 sm:px-6">
          <div v-if="loading" class="flex items-center justify-center py-20">
            <Loader2 class="h-8 w-8 animate-spin text-muted-foreground" />
          </div>
          <div v-else-if="error" class="rounded-lg border border-destructive/30 bg-destructive/5 p-4 text-destructive">
            {{ error }}
          </div>
          <div
            v-else-if="html"
            class="docs-content max-w-none"
            v-html="html"
            @click="onContentClick"
          />
          <div v-else class="py-20 text-center text-muted-foreground">
            Chưa có nội dung tài liệu.
          </div>
        </div>
      </DialogContent>
    </Dialog>
  </div>
</template>

<script setup lang="ts">
import {
  computed,
  onMounted,
  ref,
  watch,
} from 'vue';

import {
  BookOpen,
  CalendarClock,
  ChevronDown,
  FileText,
  LayoutDashboard,
  Loader2,
  Settings2,
  ShieldCheck,
  ShoppingBag,
  Users,
} from 'lucide-vue-next';
import { useRoute } from 'vue-router';

import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog';
import { renderMarkdown } from '@/composables/useMarkdown';

defineOptions({ name: 'DocsView' });

interface DocItem {
  page: string;
  label: string;
}

interface DocGroup {
  id: string;
  label: string;
  icon: unknown;


  items: DocItem[];
}

const docGroups: DocGroup[] = [
  {
    id: 'overview',
    label: 'Bảng điều khiển',
    icon: LayoutDashboard,


    items: [
      { page: 'dashboard', label: 'Bảng điều khiển' },
      { page: 'tenants', label: 'Quản lý khách thuê' },
    ],
  },
  {
    id: 'auth',
    label: 'Đăng nhập / Đăng ký',
    icon: ShieldCheck,


    items: [
      { page: 'login', label: 'Đăng nhập' },
      { page: 'register', label: 'Đăng ký' },
      { page: 'forgot-password', label: 'Quên mật khẩu' },
    ],
  },
  {
    id: 'conversations',
    label: 'Hội thoại & Khách hàng',
    icon: Users,


    items: [
      { page: 'conversations', label: 'Hội thoại' },
      { page: 'customers', label: 'Khách hàng' },
      { page: 'contacts', label: 'Liên hệ' },
    ],
  },
  {
    id: 'content',
    label: 'Sản phẩm & Kiến thức',
    icon: ShoppingBag,


    items: [
      { page: 'products', label: 'Sản phẩm' },
      { page: 'knowledge-base', label: 'Cơ sở tri thức' },
    ],
  },
  {
    id: 'reports',
    label: 'Phân tích & Báo cáo',
    icon: BookOpen,


    items: [
      { page: 'analytics', label: 'Phân tích' },
    ],
  },
  {
    id: 'staff',
    label: 'Nhân sự & Lịch',
    icon: CalendarClock,


    items: [
      { page: 'staff-calendar', label: 'Lịch nhân sự' },
      { page: 'staff-assistant', label: 'Trợ lý nhân viên' },
      { page: 'staff-live-chat', label: 'Live chat nhân viên' },
      { page: 'leave-requests', label: 'Đơn xin nghỉ' },
      { page: 'attendance', label: 'Chấm công' },
    ],
  },
  {
    id: 'admin',
    label: 'Admin & Đồng bộ',
    icon: ShieldCheck,


    items: [
      { page: 'admin-assistant', label: 'Trợ lý Admin' },
      { page: 'faq-suggestions', label: 'Gợi ý FAQ' },
    ],
  },
  {
    id: 'settings',
    label: 'Cài đặt',
    icon: Settings2,


            items: [
              { page: 'settings-api-keys', label: 'API Keys' },
              { page: 'settings-organization', label: 'Tổ chức' },
              { page: 'settings-widget', label: 'Widget' },
      { page: 'settings-prompts', label: 'Prompts' },
      { page: 'settings-canned-responses', label: 'Câu trả lời mẫu' },
      { page: 'settings-staff', label: 'Nhân sự' },
      { page: 'settings-appearance', label: 'Giao diện' },
      { page: 'settings-setup-guide', label: 'Hướng dẫn cài đặt' },
      { page: 'settings-schedules', label: 'Lịch làm việc' },
      { page: 'settings-holidays', label: 'Ngày nghỉ' },
      { page: 'settings-order-sync', label: 'Đơn hàng' },
      { page: 'facebook-fanpage-setup', label: 'Kết nối Facebook Fanpage' },
      { page: 'settings-staff-analytics', label: 'Phân tích nhân sự' },
      { page: 'settings-global-config', label: 'Cấu hình toàn cục' },
      { page: 'settings-leave-management', label: 'Quản lý đơn nghỉ' },
    ],
  },
];

const loading = ref(false);
const error = ref('');
const raw = ref('');
const dialogOpen = ref(false);
const activeDocPage = ref('');
const activeDocLabel = ref('');
const expandedGroups = ref<string[]>(['overview', 'auth']);

const html = computed(() => (raw.value ? renderMarkdown(raw.value) : ''));

const docModules = import.meta.glob<string>('./src/docs/views/*.md', {
  query: '?raw',
  import: 'default',
  eager: true,
});

const DOC_PAGES = new Set(['README', ...docGroups.flatMap((group) => group.items.map((item) => item.page))]);

function toggleGroup(groupId: string) {
  const idx = expandedGroups.value.indexOf(groupId);
  if (idx === -1) {
    expandedGroups.value.push(groupId);
  } else {
    expandedGroups.value.splice(idx, 1);
  }
}

function getDocLoader(name: string) {
  const file = `${name}.md`;
  const key = Object.keys(docModules).find((k) => {
    const normalized = k.replace(/\\/g, '/').replace(/\?.*$/, '');
    return normalized.endsWith(file);
  });
  return key ? docModules[key] : undefined;
}

async function loadDoc(name: string) {
  const loader = getDocLoader(name);
  loading.value = true;
  error.value = '';
  raw.value = '';
  try {
    if (typeof loader === 'string') {
      raw.value = loader;
      return;
    }
    if (typeof loader === 'function') {
      type Mod = string | { default?: string };
      const mod = await (loader as () => Promise<Mod>)();
      raw.value = (typeof mod === 'string' ? mod : mod?.default) ?? '';
      return;
    }
    const base = import.meta.env.BASE_URL?.replace(/\/$/, '') || '';
    const url = `${base}/docs/views/${name}.md`.replace(/\/+/g, '/');
    const res = await fetch(url);
    if (res.ok) {
      raw.value = await res.text();
      return;
    }
    error.value = 'Không tìm thấy tài liệu. Chạy `npm run copy-docs` trong thư mục client rồi khởi động lại.';
  } catch (e) {
    error.value = e instanceof Error ? e.message : 'Không tải được tài liệu.';
  } finally {
    loading.value = false;
  }
}

async function openDoc(pageName: string, label?: string) {
  activeDocPage.value = pageName;
  activeDocLabel.value = label || pageName;
  dialogOpen.value = true;
  await loadDoc(pageName);
}

function onContentClick(e: MouseEvent) {
  const a = (e.target as HTMLElement).closest('a');
  if (!a || !a.href) return;
  try {
    const url = new URL(a.href, window.location.href);
    const path = url.pathname || '';
    const base = import.meta.env.BASE_URL?.replace(/\/$/, '') || '';
    const docsBase = `${base}/dashboard/docs`.replace(/\/+/g, '/');
    if (!path.startsWith(docsBase)) return;
    const suffix = path.slice(docsBase.length).replace(/^\//, '');
    const pageName = (suffix.replace(/\.md$/i, '') || 'README').trim();
    if (!DOC_PAGES.has(pageName)) return;
    e.preventDefault();
    void openDoc(pageName, pageName === 'README' ? 'Tổng quan' : pageName);
  } catch {
    // ignore
  }
}

const route = useRoute();

function docLabelForPage(page: string): string {
  for (const g of docGroups) {
    const item = g.items.find((i) => i.page === page);
    if (item) return item.label;
  }
  return page;
}

function openDocFromRoute(): void {
  const p = route.params.page;
  const page = typeof p === 'string' ? p : Array.isArray(p) ? p[0] : undefined;
  if (!page || !DOC_PAGES.has(page)) return;
  void openDoc(page, docLabelForPage(page));
}

onMounted(() => {
  openDocFromRoute();
});

watch(
  () => route.params.page,
  () => {
    openDocFromRoute();
  },
);
</script>

<style scoped>
/* Markdown-style layout: bảng, heading, list, link — dùng CSS thuần để tránh lỗi Tailwind @apply */

.docs-content :deep(h1) {
  font-size: 1.5rem;
  font-weight: 700;
  margin: 1.5rem 0 0.75rem;
  padding-bottom: 0.5rem;
  border-bottom: 2px solid var(--border, #e5e7eb);
  color: var(--foreground, #111);
}

.docs-content :deep(h2) {
  font-size: 1.25rem;
  font-weight: 600;
  margin: 2rem 0 0.75rem;
  padding-bottom: 0.375rem;
  border-bottom: 1px solid var(--border, #e5e7eb);
  color: var(--foreground, #111);
}

.docs-content :deep(h3) {
  font-size: 1.125rem;
  font-weight: 600;
  margin: 1.5rem 0 0.5rem;
  color: var(--foreground, #111);
}

.docs-content :deep(p) {
  margin: 0.75rem 0;
  line-height: 1.6;
  color: var(--foreground, #111);
}

.docs-content :deep(ul) {
  list-style-type: disc;
  padding-left: 1.5rem;
  margin: 1rem 0;
}

.docs-content :deep(ol) {
  list-style-type: decimal;
  padding-left: 1.5rem;
  margin: 1rem 0;
}

.docs-content :deep(li) {
  margin: 0.25rem 0;
  color: var(--foreground, #111);
}

.docs-content :deep(li::marker) {
  color: var(--primary, #2563eb);
}

.docs-content :deep(a) {
  color: var(--primary, #2563eb);
  text-decoration: underline;
  text-underline-offset: 2px;
  font-weight: 500;
}

.docs-content :deep(a:hover) {
  text-decoration: none;
}

/* Bảng markdown: cột rõ ràng, link trong ô không dính nội dung */
.docs-content :deep(table) {
  width: 100%;
  border-collapse: collapse;
  margin: 1rem 0;
  font-size: 0.875rem;
}

.docs-content :deep(thead th),
.docs-content :deep(tbody td) {
  border: 1px solid var(--border, #e5e7eb);
  padding: 0.5rem 0.75rem;
  text-align: left;
  vertical-align: top;
}

.docs-content :deep(thead th) {
  background: var(--muted, #f3f4f6);
  font-weight: 600;
  color: var(--foreground, #111);
}

.docs-content :deep(tbody tr:hover td) {
  background: var(--muted, #f9fafb);
}

.docs-content :deep(hr) {
  border: none;
  border-top: 1px solid var(--border, #e5e7eb);
  margin: 1.5rem 0;
}

.docs-content :deep(strong) {
  font-weight: 600;
  color: var(--foreground, #111);
}
</style>
