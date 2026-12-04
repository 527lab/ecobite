<script setup>
import { computed, ref } from 'vue'
import AppButton from '../AppButton.vue'
import AppCard from '../AppCard.vue'
import CategoryBadge from '../CategoryBadge.vue'
import VoucherQr from './VoucherQr.vue'
import { formatDate, formatPickupWindow, formatPrice } from '../../utils/format.js'
import { orderTotal, spacedCode, statusMeta } from '../../utils/orders.js'

const props = defineProps({
  order: { type: Object, required: true },
  pickup: { type: Object, default: null }, // { pickup_start, pickup_end }，可能尚未載入
  cancelling: { type: Boolean, default: false },
})
const emit = defineEmits(['cancel', 'enlarge'])

const confirming = ref(false)
const meta = computed(() => statusMeta(props.order.status))
const store = computed(() => props.order.listing.store)
const pickupText = computed(() =>
  props.pickup && props.pickup.pickup_start
    ? formatPickupWindow(props.pickup.pickup_start, props.pickup.pickup_end)
    : '—',
)

function doCancel() {
  emit('cancel', props.order)
  confirming.value = false
}
</script>

<template>
  <AppCard>
    <div class="flex items-start justify-between gap-3">
      <div class="min-w-0">
        <h3 class="truncate text-base font-semibold text-stone-800">
          {{ order.listing.title }}
        </h3>
        <CategoryBadge
          class="mt-1"
          :category="order.listing.category"
        />
      </div>
      <span
        class="shrink-0 rounded-full px-2.5 py-0.5 text-xs font-medium"
        :class="meta.classes"
      >
        {{ meta.label }}
      </span>
    </div>

    <dl class="mt-3 space-y-1 text-sm text-stone-600">
      <div class="flex gap-2">
        <dt class="shrink-0 text-stone-400">
          店家
        </dt>
        <dd>{{ store.name }}・{{ store.address }}</dd>
      </div>
      <div class="flex gap-2">
        <dt class="shrink-0 text-stone-400">
          數量
        </dt>
        <dd>{{ order.quantity }} 份</dd>
      </div>
      <div class="flex gap-2">
        <dt class="shrink-0 text-stone-400">
          金額
        </dt>
        <dd>
          <span class="font-semibold text-stone-800">{{ formatPrice(orderTotal(order)) }}</span>
          <span class="ml-1 text-xs text-stone-400">（到店付款）</span>
        </dd>
      </div>
      <div class="flex gap-2">
        <dt class="shrink-0 text-stone-400">
          取餐時段
        </dt>
        <dd>{{ pickupText }}</dd>
      </div>
      <div
        v-if="order.status === 'completed'"
        class="flex gap-2"
      >
        <dt class="shrink-0 text-stone-400">
          完成時間
        </dt>
        <dd>{{ formatDate(order.completed_at) }}</dd>
      </div>
    </dl>

    <div
      v-if="order.status === 'reserved'"
      class="mt-4 flex flex-col items-center gap-3 rounded-xl border border-brand-200 bg-brand-50 p-4"
    >
      <p class="text-xs font-medium text-brand-800">
        取餐憑證（請向店家出示）
      </p>
      <p
        class="font-mono text-3xl font-bold tracking-widest text-brand-800 sm:text-4xl"
        data-testid="verify-code"
      >
        {{ spacedCode(order.verify_code) }}
      </p>
      <button
        type="button"
        class="w-44 max-w-full rounded-lg border border-brand-200 bg-white p-1 sm:w-52"
        aria-label="放大取餐憑證"
        @click="emit('enlarge', order)"
      >
        <VoucherQr
          :code="order.verify_code"
          :size="320"
        />
      </button>
      <AppButton
        variant="secondary"
        size="sm"
        @click="emit('enlarge', order)"
      >
        全螢幕放大
      </AppButton>
    </div>

    <div
      v-if="order.status === 'reserved'"
      class="mt-3"
    >
      <AppButton
        v-if="!confirming"
        variant="ghost"
        size="sm"
        :disabled="cancelling"
        @click="confirming = true"
      >
        取消預訂
      </AppButton>
      <div
        v-else
        class="flex flex-wrap items-center gap-2 rounded-lg bg-red-50 p-3 text-sm"
        role="alert"
      >
        <span class="text-red-800">確定要取消預訂嗎？庫存將回補給其他人。</span>
        <AppButton
          variant="danger"
          size="sm"
          :loading="cancelling"
          @click="doCancel"
        >
          確定取消
        </AppButton>
        <AppButton
          variant="ghost"
          size="sm"
          :disabled="cancelling"
          @click="confirming = false"
        >
          保留預訂
        </AppButton>
      </div>
    </div>
  </AppCard>
</template>
