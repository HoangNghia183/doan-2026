<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { isAxiosError } from 'axios'
import api from '@/services/api'
import { AppButton } from '@/components/base'
import { Plus } from 'lucide-vue-next'
import { useAuth } from '@/composables/useAuth'
import '@/assets/tenant-tasks.css'

const dialog = ref<HTMLDialogElement>()
const enabled = ref(false)
const connectionNotice = ref('')
const emit = defineEmits<{ availability: [enabled: boolean, reason: string] }>()
const sku = ref('')
const version = ref('')
const busy = ref(false)
const notice = ref('')
const fields = ['name', 'brand', 'category', 'variant', 'description', 'image', 'badge'] as const
const labels = ['Tên', 'Thương hiệu', 'Danh mục', 'Biến thể', 'Mô tả', 'Tên tệp ảnh shop', 'Nhãn']
const categoryFields = ref<Record<string, string[]>>({})
const categoryImages = ref<Record<string, string[]>>({})
const shopImages = computed(() => categoryImages.value[product.value.category || 'Điện thoại'] || [])
const numericFields = [
  { key: 'price', label: 'Giá bán', min: 1, max: 1_000_000_000, example: '5.799.000' },
  { key: 'old_price', label: 'Giá niêm yết trước giảm', min: 0, max: 1_000_000_000, example: '6.000.000' },
  { key: 'stock', label: 'Tồn kho', min: 0, max: 100_000, example: '20' },
] as const
const numberInputs = ref({ price: '', old_price: '0', stock: '0' })
const numberFormat = new Intl.NumberFormat('vi-VN')
function readInteger(value: string) {
  const text = value.trim()
  if (!/^(?:\d+|\d{1,3}(?:\.\d{3})+|\d{1,3}(?:[ \u00a0\u202f]\d{3})+)$/.test(text)) return NaN
  return Number(text.replace(/[.\s]/g, ''))
}
const { currentOrganization, currentOrgId, currentUser } = useAuth()
const loadedShopSlug = ref('')
const shopSlug = computed(() => currentOrganization.value?.slug || loadedShopSlug.value)
const fixedCategory = computed(() => shopSlug.value === 'mach-mobile-demo' ? 'Điện thoại' : '')
function empty() {
  return {
    name: '', brand: '', category: '', variant: '', description: '', image: '', badge: '',
    price: 0, old_price: 0, stock: 0, active: true,
  }
}
type ShopProduct = ReturnType<typeof empty>
const product = ref(empty())
type Attribute = { id: string; label: string; source: string; kind: 'text' | 'number' | 'choice'; unit: string; required: boolean; choices: string[]; public?: boolean }
type ProductTemplate = { id: string; name: string; fields: Attribute[]; revision: number; archived: boolean }
type ProductDraft = { template: string; values: Record<string, string>; revision: number }
type LegacyData = { templates: ProductTemplate[]; products: Record<string, ProductDraft> }
const templateDialog = ref<HTMLDialogElement>()
const templateDraft = ref<ProductTemplate>()
const templateNotice = ref('')
const savedTemplates = ref<ProductTemplate[]>([])
const sourceKeys = ref<string[]>([])
const legacy = ref<LegacyData>()
const templatesBusy = ref(false)
const attributesOnly = ref(false)
const openingProduct = ref(false)
const attributeRevision = ref(0)
const phoneTemplateId = '40ade8ef-9196-4b4b-83ae-63d8cbbd4f28'
const savedPhoneTemplate = computed(() => fixedCategory.value
  ? savedTemplates.value.find(item => item.id === phoneTemplateId && !item.archived)
  : undefined)
const defaultTemplateId = computed(() => savedPhoneTemplate.value?.id || (sourceKeys.value.length ? 'shop' : ''))
const templates = computed<ProductTemplate[]>(() => [
  ...(sourceKeys.value.length && !savedPhoneTemplate.value ? [{
    id: 'shop', revision: 0, archived: false,
    name: fixedCategory.value || 'Thông số cửa hàng',
    fields: (categoryFields.value['Điện thoại'] || sourceKeys.value).map((key): Attribute => ({
      id: key, label: key, source: key, kind: 'text', unit: '', required: false, choices: [],
    })),
  }] : []),
  ...savedTemplates.value,
])
const storageKey = computed(() => 'product-template-preview:' + currentOrgId.value + ':' + currentUser.value?.id)
const templateId = ref('')
const sourceSpecs = ref<Record<string, string>>({})
const localValues = ref<Record<string, string>>({})
const visibleFields = computed(() => {
  const fields = templates.value.find(item => item.id === templateId.value)?.fields || []
  return [
    ...fields,
    ...Object.keys(sourceSpecs.value).filter(key => !fields.some(field => field.source === key))
      .map((key): Attribute => ({ id: key, label: key, source: key, kind: 'text', unit: '', required: false, choices: [] })),
  ]
})

async function fetchTemplates() {
  const { data } = await api.get<{ templates: ProductTemplate[]; source_fields: string[]; categories: Record<string,string[]>; images: Record<string,string[]> }>('/products/manage/templates')
  savedTemplates.value = data.templates
  sourceKeys.value = data.source_fields
  categoryFields.value = data.categories
  categoryImages.value = data.images
}

async function openTemplates() {
  templateDraft.value = undefined
  templateNotice.value = ''
  templateDialog.value?.showModal()
  templatesBusy.value = true
  try {
    await fetchTemplates()
  } catch (error) {
    templateNotice.value = errorText(error)
  } finally {
    templatesBusy.value = false
  }
}

function editTemplate(template?: ProductTemplate) {
  templateNotice.value = ''
  templateDraft.value = template
    ? { ...template, fields: template.fields.map(field => ({ ...field, choices: [...field.choices] })) }
    : { id: crypto.randomUUID(), name: '', fields: [], revision: 0, archived: false }
}

function editDefaultPhoneTemplate(template: ProductTemplate) {
  editTemplate({
    ...template,
    id: phoneTemplateId,
    fields: template.fields.map(field => ({ ...field, id: crypto.randomUUID() })),
  })
}

function copyTemplate(template: ProductTemplate) {
  templateNotice.value = ''
  templateDraft.value = {
    id: crypto.randomUUID(), name: template.name + ' - bản sao', revision: 0, archived: false,
    fields: template.fields.map(field => ({ ...field, id: crypto.randomUUID(), choices: [...field.choices] })),
  }
}

function addTemplateField() {
  templateDraft.value?.fields.push({
    id: crypto.randomUUID(), label: '', source: '', kind: 'text', unit: '', required: false, choices: [],
  })
}

function fieldIsSaved(id: string) {
  return savedTemplates.value.some(template => template.id === templateDraft.value?.id && template.fields.some(field => field.id === id))
}

async function saveTemplate() {
  const draft = templateDraft.value
  if (!draft?.name.trim() || !draft.fields.length || draft.fields.some(field => !field.label.trim())) {
    templateNotice.value = 'Nhập tên mẫu và tên cho ít nhất một thuộc tính.'
    return
  }
  templatesBusy.value = true
  try {
    await api.put('/products/manage/templates', draft)
    await fetchTemplates()
    templateDraft.value = undefined
    templateNotice.value = 'Đã lưu mẫu cho tenant.'
  } catch (error) {
    templateNotice.value = errorText(error)
  } finally {
    templatesBusy.value = false
  }
}

async function importPreviewTemplates() {
  if (!legacy.value) return
  templatesBusy.value = true
  templateNotice.value = ''
  try {
    await fetchTemplates()
    for (const item of legacy.value.templates) {
      if (savedTemplates.value.some(saved => saved.id === item.id)) continue
      await api.put('/products/manage/templates', {
        ...item, revision: 0, archived: false,
        fields: item.fields.map(field => ({ ...field, choices: [], required: false })),
      })
    }
    await fetchTemplates()
    templateNotice.value = 'Đã nhập mẫu từ bản thử. Mở và lưu từng sản phẩm để chuyển giá trị thử nghiệm lên máy chủ.'
  } catch (error) {
    templateNotice.value = errorText(error)
    await fetchTemplates().catch(() => undefined)
  } finally {
    templatesBusy.value = false
  }
}

function useProductAttributes(data: ProductDraft, id: string) {
  const previous = legacy.value?.products[id]
  const migratedTemplate = data.revision === 0 && previous
    ? templates.value.find(item => item.id === previous.template && !item.archived)
    : undefined
  attributeRevision.value = data.revision
  templateId.value = data.revision
    ? (data.template === 'shop' ? defaultTemplateId.value : data.template)
    : migratedTemplate?.id || defaultTemplateId.value
  localValues.value = migratedTemplate && previous
    ? Object.fromEntries(migratedTemplate.fields.filter(field => !field.source && field.id in previous.values)
      .map(field => [field.id, previous.values[field.id] ?? '']))
    : { ...data.values }
}

function selectProductCategory() {
  const category = product.value.category
  templateId.value = category === 'Điện thoại' ? defaultTemplateId.value : savedTemplates.value.find(item => item.name === category && !item.archived)?.id || ''
  product.value.image = shopImages.value[0] || ''
  sourceSpecs.value = Object.fromEntries((categoryFields.value[category] || []).map(key => [key, '']))
  localValues.value = {}
}

function productAttributes(): ProductDraft {
  return { revision: attributeRevision.value, template: templateId.value, values: { ...localValues.value } }
}

function attributeValue(field: Attribute) {
  return (field.source ? sourceSpecs.value[field.source] : localValues.value[field.id]) || ''
}

function updateAttribute(field: Attribute, event: Event) {
  const value = (event.target as HTMLInputElement | HTMLTextAreaElement).value
  if (field.source) sourceSpecs.value[field.source] = value
  else localValues.value[field.id] = value
}
let pending: { fingerprint: string; id: string } | undefined

async function checkConnection() {
  try {
    const [{ data }, shop] = await Promise.all([
      api.get<{ enabled: boolean; reason: string | null }>('/products/manage/capabilities'),
      currentOrganization.value ? null : api.get<{ organization: { slug: string } }>('/settings/widget').catch(() => null),
    ])
    loadedShopSlug.value = shop?.data.organization.slug || ''
    enabled.value = data.enabled
    connectionNotice.value = data.reason || ''
  } catch {
    enabled.value = false
    connectionNotice.value = 'Chưa kiểm tra được kết nối ghi của shop.'
  }
  emit('availability', enabled.value, connectionNotice.value)
}
onMounted(() => {
  try {
    const saved = localStorage.getItem(storageKey.value)
    if (saved) legacy.value = JSON.parse(saved)
  } catch {
    templateNotice.value = 'Không đọc được mẫu đã lưu trong trình duyệt.'
  }
  void checkConnection()
  void fetchTemplates().catch(() => undefined)
})

function errorText(error: unknown) {
  const detail = isAxiosError(error) ? error.response?.data?.detail : null
  if (typeof detail === 'string') return detail
  if (Array.isArray(detail)) return detail[0]?.msg || 'Dữ liệu chưa hợp lệ.'
  return 'Không thể hoàn tất thao tác. Vui lòng thử lại.'
}

function reset() {
  sku.value = ''
  version.value = ''
  product.value = empty()
  product.value.category = fixedCategory.value
  numberInputs.value = { price: '', old_price: '0', stock: '0' }
  templateId.value = defaultTemplateId.value
  attributesOnly.value = false
  attributeRevision.value = 0
  sourceSpecs.value = Object.fromEntries((categoryFields.value[product.value.category || 'Điện thoại'] || sourceKeys.value).map(key => [key, '']))
  localValues.value = {}
  notice.value = ''
  pending = undefined
}

function validSku() {
  if (!/^[A-Z0-9-]{3,40}$/.test(sku.value)) {
    notice.value = 'Nhập mã SKU gồm chữ in hoa, chữ số hoặc dấu gạch.'
    return false
  }
  return true
}

async function create() {
  if (!enabled.value || openingProduct.value) return
  openingProduct.value = true
  try {
    await fetchTemplates()
    reset()
    version.value = 'new'
    dialog.value?.showModal()
  } catch (error) {
    await openTemplates()
    templateNotice.value = errorText(error)
  } finally {
    openingProduct.value = false
  }
}

async function edit(id: string) {
  reset()
  sku.value = id
  attributesOnly.value = !enabled.value || !/^[A-Z0-9-]{3,40}$/.test(id)
  dialog.value?.showModal()
  await load()
}

defineExpose({ edit, checkConnection })

async function load() {
  if (!attributesOnly.value && !validSku()) return
  busy.value = true
  notice.value = ''
  try {
    await fetchTemplates()
    if (attributesOnly.value) {
      const { data } = await api.get<ProductDraft>('/products/manage/attributes', { params: { external_id: sku.value } })
      useProductAttributes(data, sku.value)
      version.value = 'internal'
      return
    }
    const { data } = await api.get<Omit<ShopProduct, 'active'> & { version: string; active: number; specs: Record<string, string>; catalog_attributes: ProductDraft }>(
      '/products/manage/sku/' + sku.value,
    )
    product.value = { ...data, active: Boolean(data.active) }
    for (const { key } of numericFields) numberInputs.value[key] = String(data[key] ?? '')
    sourceSpecs.value = { ...Object.fromEntries((categoryFields.value[product.value.category || 'Điện thoại'] || sourceKeys.value).map(key => [key, ''])), ...data.specs }
    useProductAttributes(data.catalog_attributes, sku.value)
    version.value = data.version
    pending = undefined
  } catch (error) {
    notice.value = errorText(error)
  } finally {
    busy.value = false
  }
}

async function save(disable = false) {
  if (attributesOnly.value) {
    busy.value = true
    try {
      const { data } = await api.put<ProductDraft>('/products/manage/attributes', productAttributes(), { params: { external_id: sku.value } })
      useProductAttributes(data, sku.value)
      notice.value = 'Đã lưu thuộc tính trên Chatbot AI.'
    } catch (error) {
      notice.value = errorText(error)
    } finally {
      busy.value = false
    }
    return
  }
  if (!validSku()) return
  let payload = null
  if (!disable) {
    const numericValues = { price: 0, old_price: 0, stock: 0 }
    for (const { key, label, min, max } of numericFields) {
      const value = readInteger(numberInputs.value[key])
      if (!Number.isSafeInteger(value) || value < min || value > max) {
        notice.value = label + ' phải là số nguyên từ ' + numberFormat.format(min) + ' đến ' + numberFormat.format(max) + '.'
        return
      }
      numericValues[key] = value
    }
    payload = { ...product.value, ...numericValues, specs: Object.fromEntries(Object.entries(sourceSpecs.value).filter(([, value]) => value.trim())) }
  }
  const attributes = disable ? undefined : productAttributes()
  const fingerprint = JSON.stringify([sku.value, version.value, payload, attributes])
  if (!pending || pending.fingerprint !== fingerprint) pending = { fingerprint, id: crypto.randomUUID() }
  busy.value = true
  try {
    const { data } = await api.post('/products/manage/sku/' + sku.value, {
      version: version.value, request_id: pending.id, product: payload, attributes,
    })
    version.value = data.product.version
    product.value.active = Boolean(data.product.active)
    if (data.product.specs) {
      sourceSpecs.value = { ...Object.fromEntries((categoryFields.value[product.value.category || 'Điện thoại'] || sourceKeys.value).map(key => [key, ''])), ...data.product.specs }
    }
    notice.value = data.sync_required ? 'Shop đã lưu. Hãy chạy Đồng bộ ngay để cập nhật danh mục.' : 'Shop đã lưu. Danh mục đang đồng bộ.'
    if (data.catalog_attributes) useProductAttributes(data.catalog_attributes, sku.value)
    pending = undefined
  } catch (error) {
    notice.value = errorText(error)
  } finally {
    busy.value = false
  }
}
</script>

<template>
  <AppButton v-if="currentOrgId" size="sm" variant="secondary" class="task-touch" @click="openTemplates">
    Mẫu sản phẩm
  </AppButton>
  <dialog ref="templateDialog" aria-labelledby="product-template-title" class="task-dialog [--task-width:40rem]">
    <header class="task-dialog-heading">
      <h2 id="product-template-title" class="text-lg font-semibold">Mẫu sản phẩm</h2>
      <p class="mt-1 text-sm text-muted-foreground">Mẫu dùng chung cho quản trị viên của tenant này.</p>
    </header>
    <form @submit.prevent="saveTemplate">
      <div class="task-dialog-body">
        <template v-if="!templateDraft">
          <div v-for="item in templates" :key="item.id" class="flex items-center justify-between gap-3 rounded-lg border p-3">
            <div>
              <p class="font-medium">{{ item.name }}</p>
              <p class="text-sm text-muted-foreground">{{ item.fields.length }} thuộc tính{{ item.archived ? ' · Đã ngừng dùng' : '' }}</p>
            </div>
            <AppButton v-if="item.id === 'shop' && fixedCategory" type="button" variant="secondary" size="sm" @click="editDefaultPhoneTemplate(item)">Sửa mẫu</AppButton>
            <AppButton v-else-if="item.id === 'shop'" type="button" variant="secondary" size="sm" @click="copyTemplate(item)">Sao chép mẫu</AppButton>
            <AppButton v-else type="button" variant="secondary" size="sm" @click="editTemplate(item)">Sửa mẫu</AppButton>
          </div>
          <AppButton v-if="legacy?.templates.some(item => !savedTemplates.some(saved => saved.id === item.id))" type="button" variant="secondary" class="justify-self-start" :loading="templatesBusy" @click="importPreviewTemplates">Nhập mẫu từ bản thử</AppButton>
          <AppButton type="button" variant="secondary" class="justify-self-start" :disabled="templatesBusy" @click="editTemplate()">
            <Plus class="size-4" />Tạo mẫu
          </AppButton>
        </template>
        <template v-else>
          <label class="task-field">Tên mẫu <input v-model="templateDraft.name" maxlength="80" required /></label>
          <label v-if="templateDraft.revision && templateDraft.id !== phoneTemplateId" class="flex items-center gap-2 text-sm">
            <input v-model="templateDraft.archived" type="checkbox" /> Ngừng dùng cho sản phẩm mới
          </label>
          <fieldset v-for="(field, index) in templateDraft.fields" :key="field.id" class="grid gap-3 rounded-lg border p-3 sm:grid-cols-2">
            <legend class="px-1 text-sm font-semibold">Thuộc tính {{ index + 1 }}</legend>
            <label class="task-field">Tên hiển thị <input v-model="field.label" maxlength="80" required /></label>
            <label class="task-field">Nơi lưu giá trị
              <select v-model="field.source" :disabled="fieldIsSaved(field.id)">
                <option value="">Lưu trên Chatbot AI</option>
                <option v-for="key in sourceKeys" :key="key" :value="key">Đồng bộ với shop · {{ key }}</option>
              </select>
            </label>
            <template v-if="!field.source">
              <label class="task-field">Kiểu dữ liệu
                <select v-model="field.kind" :disabled="fieldIsSaved(field.id)"><option value="text">Văn bản</option><option value="number">Số</option><option value="choice">Danh sách chọn</option></select>
              </label>
              <label v-if="field.kind === 'number'" class="task-field">Đơn vị <input v-model="field.unit" :disabled="fieldIsSaved(field.id)" maxlength="20" placeholder="Ví dụ GB" /></label>
              <label v-if="field.kind === 'choice'" class="task-field sm:col-span-2">Lựa chọn (mỗi dòng một mục)
                <textarea :value="field.choices.join('\n')" rows="3" @change="field.choices = ($event.target as HTMLTextAreaElement).value.split('\n').map(value => value.trim()).filter(Boolean)" />
              </label>
            </template>
            <label class="flex items-center gap-2 text-sm"><input v-model="field.required" type="checkbox" /> Bắt buộc</label>
            <label v-if="!field.source" class="flex items-center gap-2 text-sm">
              <input v-model="field.public" type="checkbox" /> Cho phép chatbot trả lời khách về thuộc tính này
            </label>
            <AppButton type="button" variant="ghost" size="sm" class="justify-self-start" @click="templateDraft.fields.splice(index, 1)">Bỏ thuộc tính</AppButton>
          </fieldset>
          <AppButton type="button" variant="secondary" class="justify-self-start" @click="addTemplateField">Thêm thuộc tính</AppButton>
        </template>
        <p v-if="templateNotice" class="task-status text-sm" role="status">{{ templateNotice }}</p>
      </div>
      <div class="task-dialog-actions">
        <AppButton v-if="templateDraft" type="button" variant="secondary" @click="templateDraft = undefined">Quay lại</AppButton>
        <AppButton v-else type="button" variant="secondary" @click="templateDialog?.close()">Đóng</AppButton>
        <AppButton v-if="templateDraft" type="submit" :loading="templatesBusy">Lưu mẫu</AppButton>
      </div>
    </form>
  </dialog>
    <AppButton v-if="enabled" size="sm" class="task-touch" :loading="openingProduct" @click="create"><Plus class="size-4" />Thêm sản phẩm</AppButton>
    <dialog ref="dialog" aria-labelledby="shop-sku-title" class="task-dialog [--task-width:40rem]">
      <header class="task-dialog-heading">
        <h2 id="shop-sku-title" class="text-lg font-semibold">{{ version === 'new' ? 'Thêm sản phẩm' : attributesOnly ? 'Thuộc tính sản phẩm' : 'Chỉnh sửa sản phẩm' }}</h2>
        <p class="mt-1 text-sm text-muted-foreground">{{ version === 'new' ? 'Sản phẩm sẽ được tạo trực tiếp tại shop.' : sku }}</p>
      </header>
      <form @submit.prevent="version ? save() : load()">
       <div class="task-dialog-body">
        <div class="grid gap-2 sm:grid-cols-[minmax(0,1fr)_auto] sm:items-end">
          <label class="task-field">Mã SKU
            <input v-model.trim="sku" :readonly="version !== 'new'" :disabled="busy" autocapitalize="characters" autocomplete="off" required />
          </label>
          <AppButton v-if="version !== 'new'" variant="secondary" size="sm" class="task-touch" :disabled="busy" @click="load()">{{ attributesOnly ? 'Tải lại thuộc tính' : 'Tải lại từ shop' }}</AppButton>
        </div>
        <template v-if="version">
          <fieldset v-if="!attributesOnly" class="grid min-w-0 gap-3 border-t pt-3 sm:grid-cols-2">
            <legend class="pr-2 text-sm font-semibold">Thông tin sản phẩm</legend>
            <label v-for="(field, i) in fields" :key="field" class="task-field" :class="{ 'sm:col-span-2': field === 'description' }">{{ labels[i] }}
              <textarea v-if="field === 'description'" v-model="product[field]" rows="2" />
              <select v-else-if="field === 'category' && fixedCategory" v-model="product.category" :disabled="version !== 'new'" @change="selectProductCategory">
                <option v-for="(_, name) in categoryFields" :key="name" :value="name">{{ name }}</option>
              </select>
              <select v-else-if="field === 'image' && fixedCategory" v-model="product.image" required>
                <option value="" disabled>Chọn ảnh có sẵn</option>
                <option v-for="image in shopImages" :key="image" :value="image">{{ image }}</option>
              </select>
              <input v-else v-model="product[field]" />
            </label>
          </fieldset>
          <fieldset v-if="!attributesOnly" class="grid min-w-0 gap-3 border-t pt-3 sm:grid-cols-2">
            <legend class="pr-2 text-sm font-semibold">Giá và tồn kho</legend>
            <label v-for="field in numericFields" :key="field.key" class="task-field">{{ field.label }}
              <input v-model="numberInputs[field.key]" type="text" inputmode="numeric" autocomplete="off"
                :placeholder="field.example" required />
            </label>
            <label class="flex min-h-11 items-center gap-2 self-end text-sm"><input v-model="product.active" type="checkbox" class="size-4 accent-primary" /> Đang bán</label>
          </fieldset>
          <fieldset class="grid min-w-0 gap-3 border-t pt-3 sm:grid-cols-2" :disabled="busy">
            <legend class="pr-2 text-sm font-semibold">Thông số sản phẩm</legend>
            <label class="task-field sm:col-span-2">Mẫu sản phẩm
              <select v-model="templateId">
                <option value="">Không chọn mẫu</option>
                <option v-for="item in templates.filter(option => !option.archived || option.id === templateId)" :key="item.id" :value="item.id">{{ item.name }}{{ item.archived ? ' · Đã ngừng dùng' : '' }}</option>
              </select>
            </label>
            <label v-for="field in visibleFields.filter(item => !attributesOnly || !item.source)" :key="field.id + ':' + field.source" class="task-field">
              <span>{{ field.label }}<template v-if="!field.source && field.kind === 'number' && field.unit"> ({{ field.unit }})</template></span>
              <select v-if="!field.source && field.kind === 'choice'" :value="attributeValue(field)" :required="field.required" @change="updateAttribute(field, $event)">
                <option value="">Chọn giá trị</option>
                <option v-if="attributeValue(field) && !field.choices.includes(attributeValue(field))" :value="attributeValue(field)">{{ attributeValue(field) }} · Giá trị cũ</option>
                <option v-for="choice in field.choices" :key="choice" :value="choice">{{ choice }}</option>
              </select>
              <textarea v-else-if="field.source === 'Bảo hành'" rows="2" maxlength="350" :required="field.required" :value="attributeValue(field)" @input="updateAttribute(field, $event)" />
              <input v-else :inputmode="!field.source && field.kind === 'number' ? 'decimal' : undefined"
                maxlength="350" :required="field.required" :value="attributeValue(field)" @input="updateAttribute(field, $event)" />
              <small class="font-normal text-muted-foreground">{{ field.source ? 'Đồng bộ với shop' : 'Lưu trên Chatbot AI' }}</small>
            </label>
          </fieldset>
        </template>
        <p v-if="notice || busy" class="task-status text-sm" role="status">{{ busy ? 'Đang gửi đến shop…' : notice }}</p>
       </div>
       <div class="task-dialog-actions">
        <AppButton v-if="version && version !== 'new' && !attributesOnly && product.active" variant="ghost" class="mr-auto !text-destructive" :disabled="busy" @click="save(true)">Ngừng bán</AppButton>
        <AppButton variant="secondary" @click="dialog?.close()">Đóng</AppButton>
        <AppButton v-if="version" type="submit" :loading="busy">{{ version === 'new' ? 'Tạo tại shop' : attributesOnly ? 'Lưu thuộc tính' : 'Lưu tại shop' }}</AppButton>
       </div>
      </form>
    </dialog>
</template>
