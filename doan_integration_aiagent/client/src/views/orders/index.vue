<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { ClipboardList, RefreshCw } from 'lucide-vue-next'
import { useRoute, useRouter } from 'vue-router'
import OrderSyncSettings from '@/components/OrderSyncSettings.vue'
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs'
import { useAuth } from '@/composables/useAuth'
import OrdersList from './OrdersList.vue'
import OrderDrafts from './OrderDrafts.vue'
import '@/assets/tenant-records.css'

const route = useRoute()
const router = useRouter()
const { isTenantAdmin, currentOrgId } = useAuth()
const confirmedVersion = ref(0)
const shopWritable = ref(false)
watch(currentOrgId, () => { shopWritable.value = false })
const activeTab = computed(() => isTenantAdmin.value && route.query.tab === 'sync' ? 'sync' : 'orders')

function selectTab(tab: string | number) {
  void router.replace({ query: { ...route.query, tab: tab === 'sync' && isTenantAdmin.value ? 'sync' : undefined } })
}
</script>

<template>
  <Tabs :model-value="activeTab" class="tenant-records flex h-full flex-col overflow-hidden bg-background font-manrope" @update:model-value="selectTab">
    <header class="tenant-records-header shrink-0">
      <h1>Đơn hàng</h1>
      <TabsList class="tenant-records-tabs">
        <TabsTrigger value="orders">
          <ClipboardList class="size-4 shrink-0" />Danh sách đơn hàng
        </TabsTrigger>
        <TabsTrigger v-if="isTenantAdmin" value="sync">
          <RefreshCw class="size-4 shrink-0" />Đồng bộ API
        </TabsTrigger>
      </TabsList>
    </header>

    <TabsContent v-if="activeTab === 'orders'" value="orders" class="m-0 flex min-h-0 flex-1 flex-col overflow-auto">
      <div class="tenant-records-body">
        <OrderDrafts :key="'drafts-' + (currentOrgId || '')" @approved="confirmedVersion++" @availability="shopWritable = $event" />
        <OrdersList :key="`${currentOrgId || ''}-${confirmedVersion}`" :shop-writable="shopWritable" />
      </div>
    </TabsContent>
    <TabsContent v-if="activeTab === 'sync' && isTenantAdmin" value="sync" class="m-0 min-h-0 flex-1 overflow-auto">
      <div class="tenant-records-body">
        <OrderSyncSettings :key="currentOrgId || ''" />
      </div>
    </TabsContent>
  </Tabs>
</template>
