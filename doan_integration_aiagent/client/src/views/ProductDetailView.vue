<template>
  <div class="min-h-0 flex-1 overflow-auto bg-background font-manrope">
    <header class="border-b border-border bg-card px-4 py-3 sm:px-6">
      <RouterLink
        :to="{ name: 'products' }"
        class="inline-flex min-h-10 items-center gap-2 rounded-md px-2 text-sm font-medium text-primary transition-colors hover:bg-accent focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring"
      >
        <ArrowLeft class="size-4" stroke-width="1.5" aria-hidden="true" /> Sản phẩm
      </RouterLink>
    </header>

    <div class="mx-auto grid w-full min-w-0 max-w-6xl gap-4 p-4 sm:p-6" :aria-busy="loading">
      <div v-if="loading" class="flex items-center gap-2 py-10 text-sm text-muted-foreground" role="status">
        <Loader2 class="size-4 animate-spin" aria-hidden="true" /> Đang tải sản phẩm
      </div>
      <div v-else-if="!product" class="tenant-records-panel px-4 py-8">
        <h1 class="text-xl font-semibold">Không tải được sản phẩm</h1>
        <p class="mt-2 text-sm text-muted-foreground">Kiểm tra lại sản phẩm trong danh sách hoặc thử tải lại</p>
        <AppButton variant="secondary" class="mt-4" @click="loadProduct">Thử lại</AppButton>
      </div>

      <template v-else>
        <section class="tenant-records-panel grid min-w-0 gap-5 p-4 sm:p-6 lg:grid-cols-[minmax(0,2fr)_minmax(0,3fr)]" aria-labelledby="product-name">
          <div class="min-w-0 lg:col-start-2 lg:row-start-1">
            <div class="mb-2 flex flex-wrap items-center gap-x-3 gap-y-1 text-sm">
              <code class="break-all text-muted-foreground">{{ product.external_id }}</code>
              <span class="tenant-records-state" :data-tone="product.is_active ? 'success' : undefined">{{ product.is_active ? 'Đang hoạt động' : 'Ngừng hoạt động' }}</span>
            </div>
            <h1 id="product-name" class="break-words text-2xl font-semibold sm:text-3xl">{{ product.name }}</h1>
            <p v-if="product.description" class="mt-3 whitespace-pre-line break-words text-sm leading-relaxed text-muted-foreground">{{ product.description }}</p>
          </div>

          <div class="grid min-w-0 content-start gap-3 lg:col-start-1 lg:row-start-1 lg:row-span-2">
            <div class="grid aspect-[4/3] min-w-0 place-items-center overflow-hidden rounded-lg border border-border bg-muted/30">
              <img
                v-if="selectedImage"
                :src="selectedImage"
                :alt="product.name"
                class="size-full object-contain"
                @error="hideUnavailableImage(selectedImage)"
              />
              <span v-else class="grid justify-items-center gap-2 text-sm text-muted-foreground">
                <Package class="size-6" stroke-width="1.5" aria-hidden="true" /> Chưa có ảnh
              </span>
            </div>
            <ul v-if="images.length > 1" class="flex min-w-0 flex-wrap gap-2" aria-label="Ảnh sản phẩm">
              <li v-for="(image, index) in images" :key="image">
                <button type="button" :aria-label="'Xem ảnh ' + (index + 1)" :aria-pressed="image === selectedImage"
                  class="grid size-14 place-items-center overflow-hidden rounded-md border bg-muted/30 p-0.5 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring"
                  :class="image === selectedImage ? 'border-primary' : 'border-border hover:border-primary/50'" @click="imageChoice = image">
                  <img :src="image" alt="" class="size-full rounded object-contain" @error="hideUnavailableImage(image)" />
                </button>
              </li>
            </ul>
          </div>

          <div class="min-w-0 space-y-4 lg:col-start-2 lg:row-start-2 lg:self-start">
            <dl v-if="salesFields.length" class="grid grid-cols-2 gap-3 border-y border-border py-4 sm:grid-cols-3">
              <div v-for="field in salesFields" :key="field.id" class="min-w-0">
                <dt class="text-xs text-muted-foreground">{{ field.field_label || field.field_key }}</dt>
                <dd class="mt-1 break-words text-sm font-semibold tabular-nums">{{ formatFieldValue(field) }}</dd>
              </div>
            </dl>
            <dl class="space-y-1 text-sm">
              <dt class="text-xs text-muted-foreground">Đồng bộ lần cuối</dt>
              <dd class="tabular-nums">{{ product.synced_at ? formatRecordDateTime(product.synced_at) : 'Chưa đồng bộ' }}</dd>
            </dl>
          </div>
        </section>

        <section v-if="otherFields.length" class="tenant-records-panel overflow-hidden" aria-labelledby="product-fields">
          <h2 id="product-fields" class="border-b border-border px-4 py-3 text-base font-semibold sm:px-6">Thông số và biến thể</h2>
          <dl class="grid divide-y divide-border">
            <div v-for="field in otherFields" :key="field.id" class="grid min-w-0 gap-1 px-4 py-3 sm:grid-cols-[minmax(0,1fr)_minmax(0,2fr)] sm:gap-4 sm:px-6">
              <dt class="min-w-0 break-words text-sm text-muted-foreground">{{ field.field_label || field.field_key || 'Thông số' }}</dt>
              <dd class="min-w-0 whitespace-pre-line break-words text-sm tabular-nums">{{ formatFieldValue(field) }}</dd>
            </div>
          </dl>
        </section>

        <Collapsible v-if="aiContext" v-model:open="showAIContext" class="tenant-records-panel">
          <CollapsibleTrigger as-child>
            <button type="button" class="flex min-h-12 w-full items-center justify-between gap-3 rounded-xl px-4 py-3 text-left text-sm font-medium transition-colors hover:bg-muted/40 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-inset focus-visible:ring-ring sm:px-6">
              Dữ liệu dùng cho AI
              <ChevronDown class="size-4 shrink-0 text-muted-foreground transition-transform motion-reduce:transition-none" :class="{ 'rotate-180': showAIContext }" aria-hidden="true" />
            </button>
          </CollapsibleTrigger>
          <CollapsibleContent>
            <div class="border-t border-border p-4 sm:px-6">
              <pre class="max-h-96 overflow-auto whitespace-pre-wrap break-words rounded-lg bg-muted/50 p-3 text-sm text-foreground">{{ aiContext.ai_context }}</pre>
            </div>
          </CollapsibleContent>
        </Collapsible>
      </template>
    </div>
  </div>
</template>

<script setup lang="ts">
import {
  computed,
  ref,
  watch,
} from 'vue';

import {
  ArrowLeft,
  ChevronDown,
  Loader2,
  Package,
} from 'lucide-vue-next';
import {
  useRoute,
} from 'vue-router';

import {
  AppButton,
} from '@/components/base';
import {
  Collapsible,
  CollapsibleContent,
  CollapsibleTrigger,
} from '@/components/ui/collapsible';
import apiClient from '@/services/api';
import type {
  FieldValue,
  Product,
  ProductAIContext,
} from '@/types/product';
import { formatRecordDateTime } from '@/utils/format';
import '@/assets/tenant-records.css';

defineOptions({ name: 'ProductDetailView' });

const route = useRoute();

const product = ref<Product | null>(null);
const fieldValues = ref<FieldValue[]>([]);
const aiContext = ref<ProductAIContext | null>(null);
const loading = ref(true);
const showAIContext = ref(false);

const salesKeys = new Set(['price', 'sale_price', 'selling_price', 'old_price', 'regular_price', 'stock', 'inventory', 'in_stock', 'quantity']);
const imageChoice = ref('');
const brokenImages = ref<string[]>([]);
const images = computed(() => [...new Set(product.value?.images ?? [])].filter(image => image && !brokenImages.value.includes(image)));
const selectedImage = computed(() => images.value.includes(imageChoice.value) ? imageChoice.value : images.value[0]);
const salesFields = computed(() => fieldValues.value.filter(field => salesKeys.has(field.field_key ?? '')));
const otherFields = computed(() => fieldValues.value.filter(field => !salesKeys.has(field.field_key ?? '')));

function hideUnavailableImage(image: string) {
  if (!brokenImages.value.includes(image)) brokenImages.value.push(image);
}

const productId = computed(() => route.params.id as string);

const loadProduct = async () => {
  const id = productId.value;
  if (!id || id === 'new') {
    loading.value = false;
    product.value = null;
    fieldValues.value = [];
    aiContext.value = null;
    return;
  }
  loading.value = true;
  imageChoice.value = '';
  brokenImages.value = [];
  try {
    const [productRes, aiContextRes] = await Promise.all([
      apiClient.get(`/products/${id}/with-fields`),
      apiClient.get(`/products/${id}/ai-context`).catch(() => null),
    ]);
    product.value = productRes.data;
    fieldValues.value = productRes.data.field_values || [];
    aiContext.value = aiContextRes?.data || null;
    showAIContext.value = false;
  } catch {
    product.value = null;
    fieldValues.value = [];
    aiContext.value = null;
  } finally {
    loading.value = false;
  }
};

watch(productId, loadProduct, { immediate: true });

const formatFieldValue = (field: FieldValue): string => {
  const value = field.value;
  if (value === null || value === undefined) return '—';
  if (Array.isArray(value)) return value.map(item => typeof item === 'object' ? JSON.stringify(item) : String(item)).join(', ');
  if (typeof value === 'boolean') return value ? 'Có' : 'Không';
  if (typeof value === 'number') return value.toLocaleString('vi-VN', { maximumFractionDigits: 6 });
  if (typeof value === 'object') return JSON.stringify(value, null, 2);
  return String(value);
};

</script>
