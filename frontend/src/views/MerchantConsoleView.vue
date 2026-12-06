<script setup>
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import { useToast } from '../components/useToast.js'
import { useAuthStore } from '../stores/auth.js'
import * as merchantApi from '../api/merchant.js'
import ListingsPanel from '../components/merchant/ListingsPanel.vue'
import OrdersPanel from '../components/merchant/OrdersPanel.vue'
import StoreProfilePanel from '../components/merchant/StoreProfilePanel.vue'
import SummaryCards from '../components/merchant/SummaryCards.vue'
import { summarize } from '../components/merchant/merchantUtils.js'

const auth = useAuthStore()
const toast = useToast()

const TABS = [
  { key: 'listings', label: '商品管理' },
  { key: 'orders', label: '待取餐／核銷' },
  { key: 'store', label: '店家資料' },
]
const tab = ref('listings')
const listings = ref([])
const reserved = ref([])
const loadingListings = ref(true)
let timer = null

async function refreshListings() {
  try {
    listings.value = (await merchantApi.listMerchantListings()).items
  } catch (e) {
    toast.error(e?.message || '載入商品失敗')
  } finally {
    loadingListings.value = false
  }
}

async function refreshReserved() {
  try {
    reserved.value = (await merchantApi.listMerchantOrders('reserved')).items
  } catch {
    // 摘要卡更新失敗時保留舊值，錯誤由訂單分頁顯示
  }
}

const refreshAll = () => Promise.all([refreshListings(), refreshReserved()])

// 單一輪詢：停在「待取餐／核銷」頁籤時由 OrdersPanel 自己輪詢並回報（loaded），這裡不重複請求
onMounted(() => {
  refreshAll()
  timer = setInterval(() => {
    if (tab.value !== 'orders') refreshAll()
  }, 30000)
})
onBeforeUnmount(() => clearInterval(timer))

// OrdersPanel 每次載入（輪詢、手動重新整理、操作後）都同步摘要卡：待取餐筆數與剩餘份數
function onOrdersLoaded({ status, items }) {
  if (status === 'reserved') reserved.value = items
  refreshListings()
}

// PATCH 回傳最新商品：立即原地更新，再背景重載整份清單
function onListingUpdated(updated) {
  const i = listings.value.findIndex((l) => l.id === updated.id)
  if (i >= 0) listings.value[i] = updated
  refreshListings()
}

const summary = computed(() => summarize(listings.value, reserved.value))
</script>

<template>
  <section class="mx-auto max-w-5xl space-y-4 px-4 py-6">
    <header>
      <h1 class="text-2xl font-bold text-brand-800">
        商家後台
      </h1>
      <p
        v-if="auth.store"
        class="text-sm text-stone-500"
      >
        {{ auth.store.name }}
      </p>
    </header>

    <SummaryCards v-bind="summary" />

    <div
      class="flex gap-1 overflow-x-auto border-b border-stone-200"
      role="tablist"
      aria-label="後台功能"
    >
      <button
        v-for="t in TABS"
        :key="t.key"
        type="button"
        role="tab"
        :aria-selected="tab === t.key"
        class="whitespace-nowrap border-b-2 px-4 py-2.5 text-sm font-medium"
        :class="tab === t.key ? 'border-brand-600 text-brand-800' : 'border-transparent text-stone-500 hover:text-stone-700'"
        @click="tab = t.key"
      >
        {{ t.label }}
      </button>
    </div>

    <ListingsPanel
      v-if="tab === 'listings'"
      :listings="listings"
      :loading="loadingListings"
      @changed="refreshAll"
      @updated="onListingUpdated"
    />
    <OrdersPanel
      v-else-if="tab === 'orders'"
      @loaded="onOrdersLoaded"
    />
    <StoreProfilePanel v-else />
  </section>
</template>
