<script setup lang="ts">
import { computed } from 'vue';

import {
  ArrowRight,
  Box,
  DollarSign,
  DollarSign as DollarSignIcon,
  FileText,
  GitBranch,
  Image,
  Info,
  Layers,
  Package,
  Plus,
  RefreshCw,
  Save,
  Search,
  Star,
  Tag,
  Trash2,
  Truck,
  User,
  Zap,
} from 'lucide-vue-next';

import {
  AppButton,
  AppCard,
  AppIconWrapper,
  AppInput,
  AppSelect,
} from '@/components/base';
import {
  Tooltip,
  TooltipContent,
  TooltipProvider,
  TooltipTrigger,
} from '@/components/ui/tooltip';

const props = withDefaults(defineProps<{
  mappings: Record<string, Record<string, any>>
  isSuggesting?: boolean
  disableSuggest?: boolean
  isSaving?: boolean
  isSyncing?: boolean
  disableActions?: boolean
  disableSync?: boolean
  hideSyncAction?: boolean
  mappingType?: 'product' | 'order'
}>(), {
  mappingType: 'product',
  disableSync: false,
});

const emit = defineEmits<{
  'update:value': [group: string, field: string, value: string]
  'update:custom-fields': [fields: { caption: string; field: string }[]]
  suggest: []
  save: []
  sync: []
}>();

function getValue(group: string, field: string): string {
  const g = props.mappings?.[group];
  if (!g) return '';
  const val = g[field];
  return val == null ? '' : String(val);
}

function handleUpdate(group: string, field: string, value: string) {
  emit('update:value', group, field, value);
}

// Custom Fields Management
function getCustomFields() {
  const arr = props.mappingType === 'order'
    ? props.mappings?.extra?._custom
    : props.mappings?.custom_fields;
  return Array.isArray(arr) ? arr : [];
}

function addCustomField() {
  const arr = [...getCustomFields()];
  arr.push({ caption: '', field: '' });
  emit('update:custom-fields', arr);
}

function updateCustomField(index: number, key: 'caption' | 'field', val: string) {
  const arr = [...getCustomFields()];
  arr[index] = { ...arr[index], [key]: val };
  emit('update:custom-fields', arr);
}

function removeCustomField(index: number) {
  const arr = [...getCustomFields()];
  arr.splice(index, 1);
  emit('update:custom-fields', arr);
}

interface FieldRow {
  systemField: string
  apiKeyPlaceholder: string
  field: string
}

interface MappingSection {
  id: string
  title: string
  icon: any
  color: 'blue' | 'green' | 'orange' | 'indigo' | 'red' | 'slate' | 'yellow'
  group: string
  fields: FieldRow[]
  selectField?: {
    field: string
    label: string
    options: { value: string; label: string }[]
  }
}

const productSections: MappingSection[] = [
  {
    id: 'search',
    title: 'Tìm kiếm',
    icon: Search,
    color: 'blue',
    group: 'search',
    fields: [
      { systemField: 'Tên sản phẩm', apiKeyPlaceholder: 'name / title', field: 'name' },
      { systemField: 'Mô tả', apiKeyPlaceholder: 'description / body_html', field: 'description' },
      { systemField: 'Thương hiệu', apiKeyPlaceholder: 'brand / vendor', field: 'brand' },
      { systemField: 'Thẻ/Tags', apiKeyPlaceholder: 'tags', field: 'tags' },
    ],
  },
  {
    id: 'media',
    title: 'Hình ảnh',
    icon: Image,
    color: 'green',
    group: 'media',
    fields: [
      { systemField: 'Ảnh đại diện', apiKeyPlaceholder: 'thumbnail url path', field: 'thumbnail' },
      { systemField: 'Bộ ảnh', apiKeyPlaceholder: 'images path', field: 'images' },
    ],
  },
  {
    id: 'category',
    title: 'Danh mục',
    icon: Layers,
    color: 'orange',
    group: 'category',
    fields: [
      { systemField: 'Tên danh mục', apiKeyPlaceholder: 'category_name path', field: 'category_name' },
      { systemField: 'Đường dẫn object', apiKeyPlaceholder: 'object_path (nested_object)', field: 'object_path' },
      { systemField: 'Đường dẫn mảng', apiKeyPlaceholder: 'array_path (breadcrumb)', field: 'array_path' },
    ],
    selectField: {
      field: 'strategy',
      label: 'Chiến lược',
      options: [
        { value: 'flat_string', label: 'Chuỗi đơn giản' },
        { value: 'nested_object', label: 'Object lồng nhau' },
        { value: 'breadcrumb_array', label: 'Mảng breadcrumb' },
      ],
    },
  },
  {
    id: 'variants',
    title: 'Biến thể',
    icon: GitBranch,
    color: 'indigo',
    group: 'variants',
    fields: [
      { systemField: 'Đường dẫn mảng', apiKeyPlaceholder: 'variants array path', field: 'array_path' },
      { systemField: 'Mã SKU', apiKeyPlaceholder: 'sku path/field', field: 'sku' },
      { systemField: 'Giá', apiKeyPlaceholder: 'price path/field', field: 'price' },
      { systemField: 'Tồn kho', apiKeyPlaceholder: 'stock path/field', field: 'stock' },
      { systemField: 'Thuộc tính', apiKeyPlaceholder: 'attributes path', field: 'attributes' },
    ],
    selectField: {
      field: 'strategy',
      label: 'Chiến lược',
      options: [
        { value: 'from_product', label: 'Từ sản phẩm' },
        { value: 'from_array', label: 'Từ mảng riêng' },
      ],
    },
  },
  {
    id: 'pricing',
    title: 'Giá cả',
    icon: DollarSign,
    color: 'red',
    group: 'pricing',
    fields: [
      { systemField: 'Giá gốc', apiKeyPlaceholder: 'base_price path', field: 'base_price' },
      { systemField: 'Giá khuyến mại', apiKeyPlaceholder: 'sale_price path', field: 'sale_price' },
      { systemField: 'Giảm giá', apiKeyPlaceholder: 'discount path', field: 'discount' },
      { systemField: 'Tồn kho', apiKeyPlaceholder: 'stock path', field: 'stock' },
      { systemField: 'Tình trạng', apiKeyPlaceholder: 'availability path', field: 'availability' },
      { systemField: 'SL đặt tối thiểu', apiKeyPlaceholder: 'min_order_qty path', field: 'min_order_qty' },
    ],
  },
  {
    id: 'detail',
    title: 'Chi tiết',
    icon: FileText,
    color: 'slate',
    group: 'detail',
    fields: [
      { systemField: 'Bảo hành', apiKeyPlaceholder: 'warranty path', field: 'warranty' },
      { systemField: 'Vận chuyển', apiKeyPlaceholder: 'shipping path', field: 'shipping' },
      { systemField: 'Đổi trả', apiKeyPlaceholder: 'return_policy path', field: 'return_policy' },
      { systemField: 'Thông số KT', apiKeyPlaceholder: 'specs path', field: 'specs' },
      { systemField: 'Cân nặng', apiKeyPlaceholder: 'weight path', field: 'weight' },
      { systemField: 'Kích thước', apiKeyPlaceholder: 'dimensions path', field: 'dimensions' },
    ],
  },
  {
    id: 'reviews',
    title: 'Đánh giá',
    icon: Star,
    color: 'yellow',
    group: 'reviews',
    fields: [
      { systemField: 'Đánh giá', apiKeyPlaceholder: 'reviews array path', field: 'reviews' },
      { systemField: 'Điểm TB', apiKeyPlaceholder: 'average_rating path', field: 'average_rating' },
    ],
  },
];

const orderSections: MappingSection[] = [
  {
    id: 'identify',
    title: 'Định danh đơn',
    icon: Tag,
    color: 'blue',
    group: 'identify',
    fields: [
      { systemField: 'Mã đơn hàng', apiKeyPlaceholder: 'id / name', field: 'external_order_id' },
      { systemField: 'Ngày tạo', apiKeyPlaceholder: 'created_at', field: 'created_at' },
    ],
  },
  {
    id: 'customer',
    title: 'Khách hàng',
    icon: User,
    color: 'indigo',
    group: 'customer',
    fields: [
      { systemField: 'Số điện thoại', apiKeyPlaceholder: 'phone', field: 'phone' },
      { systemField: 'Họ tên', apiKeyPlaceholder: 'name', field: 'name' },
      { systemField: 'Email', apiKeyPlaceholder: 'email', field: 'email' },
      { systemField: 'Địa chỉ', apiKeyPlaceholder: 'shipping_address', field: 'address' },
    ],
  },
  {
    id: 'financials',
    title: 'Tài chính',
    icon: DollarSignIcon,
    color: 'green',
    group: 'financials',
    fields: [
      { systemField: 'Tổng tiền', apiKeyPlaceholder: 'total_price', field: 'total_amount' },
      { systemField: 'Tạm tính', apiKeyPlaceholder: 'subtotal_price', field: 'subtotal' },
      { systemField: 'Tiền giảm giá', apiKeyPlaceholder: 'total_discounts', field: 'discount_amount' },
      { systemField: 'Phí ship', apiKeyPlaceholder: 'total_shipping', field: 'shipping_fee' },
      { systemField: 'Loại tiền', apiKeyPlaceholder: 'currency (VND)', field: 'currency' },
      { systemField: 'TT thanh toán', apiKeyPlaceholder: 'financial_status', field: 'payment_status' },
    ],
  },
  {
    id: 'status',
    title: 'Trạng thái',
    icon: Truck,
    color: 'orange',
    group: 'status',
    fields: [
      { systemField: 'Trạng thái đơn', apiKeyPlaceholder: 'fulfillment_status', field: 'status' },
      { systemField: 'Mã vận đơn', apiKeyPlaceholder: 'tracking_number', field: 'tracking_code' },
      { systemField: 'Hãng vận chuyển', apiKeyPlaceholder: 'shipping_company', field: 'carrier' },
      { systemField: 'Link theo dõi', apiKeyPlaceholder: 'tracking_url', field: 'tracking_url' },
    ],
  },
  {
    id: 'items',
    title: 'Sản phẩm trong đơn',
    icon: Package,
    color: 'red',
    group: 'items',
    fields: [
      { systemField: 'Đường dẫn mảng', apiKeyPlaceholder: 'line_items', field: 'array_path' },
      { systemField: 'Mã sản phẩm', apiKeyPlaceholder: 'product_id', field: 'product_id' },
      { systemField: 'Tên sản phẩm', apiKeyPlaceholder: 'title / name', field: 'name' },
      { systemField: 'Số lượng', apiKeyPlaceholder: 'quantity', field: 'quantity' },
      { systemField: 'Đơn giá', apiKeyPlaceholder: 'price', field: 'price' },
    ],
  },
  {
    id: 'extra',
    title: 'Dữ liệu thêm',
    icon: Box,
    color: 'slate',
    group: 'extra',
    fields: [
      { systemField: 'Ghi chú', apiKeyPlaceholder: 'note', field: 'notes' },
    ],
  },
];

const activeSections = computed(() => props.mappingType === 'order' ? orderSections : productSections);
</script>

<template>
  <div class="space-y-4">
    <!-- Section header with AI suggestion button -->
    <div class="flex items-center justify-between">
      <h3 class="text-sm font-semibold text-foreground font-manrope">Mapping trường dữ liệu — 7 nhóm cố định</h3>
      <AppButton
        variant="primary"
        size="sm"
        :loading="isSuggesting"
        :disabled="disableSuggest"
        @click="emit('suggest')"
      >
        <Zap v-if="!isSuggesting" class="w-3.5 h-3.5" />
        Gợi ý Mapping AI
      </AppButton>
    </div>

    <!-- Cards grid -->
    <div class="grid grid-cols-1 lg:grid-cols-2 gap-4">
      <AppCard v-for="section in activeSections" :key="section.id">
        <!-- Section header -->
        <div class="flex items-center gap-3 mb-4">
          <AppIconWrapper :color="section.color" size="sm" rounded="lg">
            <component :is="section.icon" class="w-3.5 h-3.5" />
          </AppIconWrapper>
          <h4 class="text-sm font-semibold text-foreground font-manrope">{{ section.title }}</h4>
        </div>

        <!-- Strategy selector -->
        <div v-if="section.selectField" class="mb-3">
          <label class="text-[11px] font-medium text-muted-foreground uppercase tracking-wider mb-1 block">
            {{ section.selectField.label }}
          </label>
          <AppSelect
            :model-value="getValue(section.group, section.selectField.field)"
            @update:model-value="handleUpdate(section.group, section.selectField.field, $event)"
            class="text-xs h-9"
          >
            <option
              v-for="opt in section.selectField.options"
              :key="opt.value"
              :value="opt.value"
            >
              {{ opt.label }}
            </option>
          </AppSelect>
        </div>

        <!-- Field mapping rows -->
        <div class="space-y-2.5">
          <div
            v-for="row in section.fields"
            :key="row.field"
            class="flex items-center gap-2 group"
          >
            <!-- System field label -->
            <div class="flex-shrink-0 w-32">
              <span class="text-xs font-medium text-muted-foreground bg-background px-2 h-9 flex items-center rounded-md border border-border truncate">
                {{ row.systemField }}
              </span>
            </div>

            <!-- Arrow -->
            <ArrowRight class="w-3.5 h-3.5 text-slate-300 shrink-0 group-hover:text-blue-400 transition-colors" />

            <!-- API Key input -->
            <div class="flex-1 min-w-0">
              <AppInput
                :model-value="getValue(section.group, row.field)"
                @update:model-value="handleUpdate(section.group, row.field, $event)"
                :placeholder="row.apiKeyPlaceholder"
                class="text-xs h-9"
              />
            </div>
          </div>
        </div>
      </AppCard>
    </div>

    <!-- Custom Fields section -->
    <AppCard>
      <div class="flex items-center justify-between mb-4">
        <div class="flex items-center gap-3">
          <AppIconWrapper color="slate" size="sm" rounded="lg">
            <Layers class="w-3.5 h-3.5" />
          </AppIconWrapper>
          <h4 class="text-sm font-semibold text-foreground font-manrope">Trường tuỳ chỉnh bổ sung</h4>
        </div>
        <AppButton variant="secondary" size="sm" @click="addCustomField" :disabled="disableActions">
          <Plus class="w-3.5 h-3.5" />
          Thêm trường
        </AppButton>
      </div>

      <div v-if="getCustomFields().length === 0" class="text-xs text-muted-foreground py-4 text-center border border-dashed border-border rounded-lg">
        Chưa có trường tuỳ chỉnh nào. Bấm "Thêm trường" để định nghĩa thêm các dữ liệu đặc thù.
      </div>

      <div v-else class="space-y-2.5">
        <div
          v-for="(cf, idx) in getCustomFields()"
          :key="idx"
          class="flex items-center gap-2 group"
        >
          <div class="flex-shrink-0 w-48">
            <AppInput
              :model-value="cf.caption"
              @update:model-value="updateCustomField(idx, 'caption', $event)"
              placeholder="Tên hiển thị (VD: Chất liệu)"
              class="text-xs h-9"
            />
          </div>

          <ArrowRight class="w-3.5 h-3.5 text-slate-300 shrink-0 group-hover:text-blue-400 transition-colors" />

          <div class="flex-1 min-w-0">
            <AppInput
              :model-value="cf.field"
              @update:model-value="updateCustomField(idx, 'field', $event)"
              placeholder="JMESPath (VD: attributes.material)"
              class="text-xs h-9"
            />
          </div>

          <button
            @click="removeCustomField(idx)"
            class="text-muted-foreground hover:text-red-500 p-1.5 transition-colors shrink-0"
            title="Xoá trường này"
            :disabled="disableActions"
          >
            <Trash2 class="w-4 h-4" />
          </button>
        </div>
      </div>

      <!-- Spread out guide cases -->
      <div class="mt-6 pt-4 border-t border-border">
        <div class="flex items-center gap-2 mb-3">
          <Info class="w-4 h-4 text-muted-foreground" />
          <span class="text-xs font-semibold text-secondary-foreground">Gợi ý cách viết JMESPath:</span>
        </div>
        <div class="grid grid-cols-1 md:grid-cols-3 gap-3">
          <!-- Case 1: Nested Object -->
          <div class="p-2.5 border border-border rounded-lg bg-slate-50/50">
            <div class="flex items-center justify-between mb-1.5">
              <span class="text-[11px] font-medium text-secondary-foreground">1. Lấy từ Object con</span>
              <TooltipProvider>
                <Tooltip>
                  <TooltipTrigger>
                    <Info class="w-3.5 h-3.5 text-blue-400 hover:text-blue-600 transition-colors" />
                  </TooltipTrigger>
                  <TooltipContent side="top" class="p-3 max-w-[250px]">
                    <p class="text-[11px] text-muted-foreground mb-1.5">Dữ liệu mẫu:</p>
                    <pre class="text-[10px] bg-slate-900 text-green-300 p-2 rounded mb-2"><code>{
  "attributes": {
    "material": "Cotton"
  }
}</code></pre>
                    <p class="text-[11px] text-muted-foreground">Sử dụng dấu chấm <code class="bg-muted px-1 rounded text-blue-600">.</code> để đi vào object con.</p>
                  </TooltipContent>
                </Tooltip>
              </TooltipProvider>
            </div>
            <code class="text-[10px] text-blue-600 font-mono bg-blue-50 border border-blue-100 px-1.5 py-0.5 rounded block text-center">attributes.material</code>
          </div>

          <!-- Case 2: Array elements -->
          <div class="p-2.5 border border-border rounded-lg bg-slate-50/50">
            <div class="flex items-center justify-between mb-1.5">
              <span class="text-[11px] font-medium text-secondary-foreground">2. Lấy 1 trường từ Mảng</span>
              <TooltipProvider>
                <Tooltip>
                  <TooltipTrigger>
                    <Info class="w-3.5 h-3.5 text-orange-400 hover:text-orange-600 transition-colors" />
                  </TooltipTrigger>
                  <TooltipContent side="top" class="p-3 max-w-[250px]">
                    <p class="text-[11px] text-muted-foreground mb-1.5">Dữ liệu mẫu:</p>
                    <pre class="text-[10px] bg-slate-900 text-orange-300 p-2 rounded mb-2"><code>{
  "reviews": [
    { "source": "Google" },
    { "source": "Tiki" }
  ]
}</code></pre>
                    <p class="text-[11px] text-muted-foreground">Sử dụng <code class="bg-muted px-1 rounded text-orange-600">[*]</code> để duyệt qua tất cả phần tử trong mảng.</p>
                  </TooltipContent>
                </Tooltip>
              </TooltipProvider>
            </div>
            <code class="text-[10px] text-orange-600 font-mono bg-orange-50 border border-orange-100 px-1.5 py-0.5 rounded block text-center">reviews[*].source</code>
          </div>

          <!-- Case 3: First Array element -->
          <div class="p-2.5 border border-border rounded-lg bg-slate-50/50">
            <div class="flex items-center justify-between mb-1.5">
              <span class="text-[11px] font-medium text-secondary-foreground">3. Lấy phần tử cụ thể</span>
              <TooltipProvider>
                <Tooltip>
                  <TooltipTrigger>
                    <Info class="w-3.5 h-3.5 text-emerald-400 hover:text-emerald-600 transition-colors" />
                  </TooltipTrigger>
                  <TooltipContent side="top" class="p-3 max-w-[250px]">
                    <p class="text-[11px] text-muted-foreground mb-1.5">Dữ liệu mẫu:</p>
                    <pre class="text-[10px] bg-slate-900 text-emerald-300 p-2 rounded mb-2"><code>{
  "images": [
    { "url": "anh1.jpg" },
    { "url": "anh2.jpg" }
  ]
}</code></pre>
                    <p class="text-[11px] text-muted-foreground">Sử dụng chỉ mục số như <code class="bg-muted px-1 rounded text-emerald-600">[0]</code> để lấy phần tử đầu tiên.</p>
                  </TooltipContent>
                </Tooltip>
              </TooltipProvider>
            </div>
            <code class="text-[10px] text-emerald-600 font-mono bg-emerald-50 border border-emerald-100 px-1.5 py-0.5 rounded block text-center">images[0].url</code>
          </div>
        </div>
      </div>
    </AppCard>

    <!-- Save & Sync inline -->
    <div class="flex gap-3 justify-end">
      <AppButton variant="secondary" :loading="isSaving" :disabled="disableActions" @click="emit('save')">
        <Save v-if="!isSaving" class="w-4 h-4" />
        Lưu cấu hình
      </AppButton>
      <AppButton
        v-if="!hideSyncAction"
        variant="primary"
        :loading="isSyncing"
        :disabled="disableActions || disableSync"
        @click="emit('sync')"
      >
        <RefreshCw v-if="!isSyncing" class="w-4 h-4" />
        Đồng bộ ngay
      </AppButton>
    </div>
  </div>
</template>
