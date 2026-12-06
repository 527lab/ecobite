<script setup>
import { computed, onBeforeUnmount, onMounted, reactive, ref } from 'vue'
import { RouterLink } from 'vue-router'
import { listMyOrders, cancelOrder } from '../api/orders.js'
import { getListing } from '../api/listings.js'
import EmptyState from '../components/EmptyState.vue'
import LoadingSpinner from '../components/LoadingSpinner.vue'
import { useToast } from '../components/useToast.js'
import OrderCard from '../components/orders/OrderCard.vue'
import VoucherFullscreen from '../components/orders/VoucherFullscreen.vue'
import { ORDER_TABS, countByStatus, filterOrders } from '../utils/orders.js'

const REFRESH_MS = 30000
const toast = useToast()

const orders = ref([])
const loading = ref(true)
const loadError = ref('')
const tab = ref('reserved')
const cancellingId = ref(null)
const enlarged = ref(null)
const pickups = reactive({}) // listing_id -> { pickup_start, pickup_end }（訂單物件不含取餐時段，另查商品）

const counts = computed(() => countByStatus(orders.value))
const visible = computed(() => filterOrders(orders.value, tab.value))
const emptyText = {
  reserved: '目前沒有待取餐的訂單',
  completed: '還沒有完成取餐的訂單',
  cancelled: '沒有已取消的訂單',
}

async function loadPickups(items) {
  const ids = [...new Set(items.map((o) => o.listing.id))].filter((id) => !pickups[id])
  await Promise.all(ids.map(async (id) => {
    const src = items.find((o) => o.listing.id === id).listing
    if (src.pickup_start) {
      pickups[id] = { pickup_start: src.pickup_start, pickup_end: src.pickup_end }
      return
    }
    try {
      const l = await getListing(id)
      pickups[id] = { pickup_start: l.pickup_start, pickup_end: l.pickup_end }
    } catch {
      // 商品已下架等情況查不到時，取餐時段顯示「—」
    }
  }))
}

async function load({ silent = false } = {}) {
  if (!silent) loading.value = true
  try {
    const res = await listMyOrders()
    orders.value = res.items
    loadError.value = ''
    loadPickups(res.items)
  } catch (err) {
    // 背景輕量更新失敗不打擾使用者
    if (!silent) loadError.value = err.message
  } finally {
    loading.value = false
  }
}

async function onCancel(order) {
  cancellingId.value = order.id
  try {
    await cancelOrder(order.id)
    toast.success('已取消預訂，庫存已回補')
  } catch (err) {
    toast.error(err.message)
  } finally {
    cancellingId.value = null
    await load({ silent: true })
  }
}

let timer = null
const onVisible = () => {
  if (document.visibilityState === 'visible') load({ silent: true })
}

onMounted(() => {
  load()
  // 待取餐分頁每 30 秒輕量重新整理，商家核銷後可看到狀態變化
  timer = setInterval(() => {
    if (tab.value === 'reserved' && document.visibilityState === 'visible') load({ silent: true })
  }, REFRESH_MS)
  document.addEventListener('visibilitychange', onVisible)
})
onBeforeUnmount(() => {
  clearInterval(timer)
  document.removeEventListener('visibilitychange', onVisible)
})
</script>

<template>
  <section class="mx-auto max-w-5xl px-4 py-8">
    <div class="flex flex-wrap items-end justify-between gap-2">
      <h1 class="text-2xl font-bold text-brand-800">
        我的訂單
      </h1>
      <RouterLink
        to="/achievements"
        class="text-sm text-brand-700 underline"
      >
        查看我的成就 →
      </RouterLink>
    </div>

    <div
      class="mt-4 flex gap-1 rounded-xl bg-stone-100 p-1"
      role="tablist"
      aria-label="訂單狀態"
    >
      <button
        v-for="t in ORDER_TABS"
        :key="t.key"
        type="button"
        role="tab"
        :aria-selected="tab === t.key"
        class="flex-1 rounded-lg px-2 py-2 text-sm font-medium transition-colors"
        :class="tab === t.key ? 'bg-white text-brand-800 shadow-sm' : 'text-stone-500 hover:text-stone-700'"
        @click="tab = t.key"
      >
        {{ t.label }}（{{ counts[t.key] }}）
      </button>
    </div>

    <LoadingSpinner v-if="loading" />
    <div
      v-else-if="loadError"
      class="mt-6 rounded-lg bg-red-50 p-4 text-sm text-red-800"
      role="alert"
    >
      {{ loadError }}
      <button
        type="button"
        class="ml-2 underline"
        @click="load()"
      >
        重試
      </button>
    </div>
    <EmptyState
      v-else-if="!visible.length"
      icon="🧺"
      :title="emptyText[tab]"
      description="到地圖逛逛，找找附近的惜食好物吧！"
    >
      <RouterLink
        to="/"
        class="inline-block rounded-lg bg-brand-600 px-4 py-2.5 text-sm font-medium text-white hover:bg-brand-700"
      >
        前往地圖探索
      </RouterLink>
    </EmptyState>
    <div
      v-else
      class="mt-4 grid gap-4 md:grid-cols-2"
    >
      <OrderCard
        v-for="o in visible"
        :key="o.id"
        :order="o"
        :pickup="pickups[o.listing.id]"
        :cancelling="cancellingId === o.id"
        @cancel="onCancel"
        @enlarge="enlarged = $event"
      />
    </div>

    <VoucherFullscreen
      v-if="enlarged"
      :code="enlarged.verify_code"
      :title="`${enlarged.listing.title}・${enlarged.listing.store.name}`"
      @close="enlarged = null"
    />
  </section>
</template>
