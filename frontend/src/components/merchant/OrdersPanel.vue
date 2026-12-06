<script setup>
import { onBeforeUnmount, onMounted, ref, watch } from 'vue'
import AppButton from '../AppButton.vue'
import AppCard from '../AppCard.vue'
import EmptyState from '../EmptyState.vue'
import LoadingSpinner from '../LoadingSpinner.vue'
import { useToast } from '../useToast.js'
import * as merchantApi from '../../api/merchant.js'
import { formatDate } from '../../utils/format.js'
import ConfirmDialog from './ConfirmDialog.vue'
import VerifyBox from './VerifyBox.vue'

// loaded：每次成功載入（含輪詢、手動重新整理）後通知父層同步摘要卡
const emit = defineEmits(['loaded'])
const toast = useToast()

const STATUS_TABS = [
  { key: 'reserved', label: '待取餐' },
  { key: 'completed', label: '已完成' },
  { key: 'cancelled', label: '已取消' },
]
const REFRESH_MS = 30000

const status = ref('reserved')
const orders = ref([])
const loading = ref(false)
const loadError = ref('')
const toComplete = ref(null)
const completing = ref(false)
let timer = null
let seq = 0

async function load({ silent = false } = {}) {
  const mySeq = ++seq
  if (!silent) loading.value = true
  try {
    const res = await merchantApi.listMerchantOrders(status.value)
    if (mySeq !== seq) return // 已有較新的請求
    orders.value = res.items
    loadError.value = ''
    emit('loaded', { status: status.value, items: res.items })
  } catch (e) {
    if (mySeq !== seq) return
    loadError.value = e?.message || '載入訂單失敗'
  } finally {
    if (mySeq === seq) loading.value = false
  }
}

watch(status, () => {
  orders.value = []
  load()
})

onMounted(() => {
  load()
  timer = setInterval(() => load({ silent: true }), REFRESH_MS)
})
onBeforeUnmount(() => clearInterval(timer))

async function doComplete() {
  const o = toComplete.value
  if (!o || completing.value) return
  completing.value = true
  try {
    await merchantApi.completeOrder(o.id)
    toast.success(`已完成取餐：${o.user?.display_name || '顧客'} 的 ${o.listing.title}`)
    toComplete.value = null
    await load({ silent: true })
  } catch (e) {
    toast.error(e?.status === 409 ? '此訂單已完成或已取消，已為您重新整理' : e?.message || '操作失敗')
    toComplete.value = null
    await load({ silent: true })
  } finally {
    completing.value = false
  }
}

function onVerified() {
  load({ silent: true })
}
</script>

<template>
  <div class="space-y-4">
    <VerifyBox @verified="onVerified" />

    <div class="flex flex-wrap items-center justify-between gap-2">
      <div
        class="inline-flex rounded-lg bg-stone-200 p-1"
        role="tablist"
        aria-label="訂單狀態"
      >
        <button
          v-for="t in STATUS_TABS"
          :key="t.key"
          type="button"
          role="tab"
          :aria-selected="status === t.key"
          class="rounded-md px-3 py-1.5 text-sm font-medium"
          :class="status === t.key ? 'bg-white text-brand-800 shadow-sm' : 'text-stone-600'"
          @click="status = t.key"
        >
          {{ t.label }}
        </button>
      </div>
      <AppButton
        size="sm"
        variant="secondary"
        :loading="loading"
        @click="load()"
      >
        重新整理
      </AppButton>
    </div>
    <p class="text-xs text-stone-400">
      每 30 秒自動更新
    </p>

    <p
      v-if="loadError"
      class="rounded-lg bg-red-50 px-3 py-2 text-sm text-red-700"
      role="alert"
    >
      {{ loadError }}
    </p>

    <LoadingSpinner v-if="loading && !orders.length" />
    <EmptyState
      v-else-if="!orders.length"
      icon="🧾"
      :title="status === 'reserved' ? '目前沒有待取餐訂單' : '沒有符合的訂單'"
    />
    <ul
      v-else
      class="space-y-3"
    >
      <li
        v-for="o in orders"
        :key="o.id"
      >
        <AppCard>
          <div class="flex flex-wrap items-center justify-between gap-2">
            <div>
              <p class="font-bold text-stone-800">
                {{ o.listing.title }} × {{ o.quantity }}
              </p>
              <p class="text-sm text-stone-600">
                顧客：{{ o.user?.display_name || '—' }}
              </p>
              <p class="text-xs text-stone-500">
                下單 {{ formatDate(o.created_at) }}
                <template v-if="o.completed_at">
                  ・完成 {{ formatDate(o.completed_at) }}
                </template>
              </p>
            </div>
            <div class="text-right">
              <p class="text-xs text-stone-500">
                核銷碼
              </p>
              <p class="font-mono text-lg font-bold tracking-widest text-brand-800">
                {{ o.verify_code }}
              </p>
            </div>
          </div>
          <div
            v-if="o.status === 'reserved'"
            class="mt-3"
          >
            <AppButton
              size="sm"
              @click="toComplete = o"
            >
              確認取餐
            </AppButton>
          </div>
        </AppCard>
      </li>
    </ul>

    <ConfirmDialog
      :open="Boolean(toComplete)"
      title="確認取餐"
      :message="toComplete ? `顧客「${toComplete.user?.display_name || '—'}」已領取「${toComplete.listing.title}」× ${toComplete.quantity}？\n確認後訂單將標記為已完成，無法復原。` : ''"
      confirm-text="確認取餐"
      :loading="completing"
      @confirm="doComplete"
      @cancel="toComplete = null"
    />
  </div>
</template>
