<script setup>
import CategoryBadge from '../CategoryBadge.vue'
import { formatDistance, formatPickupWindow, formatPrice } from '../../utils/format.js'
import { discountInfo, isListingAvailable } from '../../composables/listingSearch.js'

defineProps({
  listing: { type: Object, required: true },
  active: { type: Boolean, default: false },
})
defineEmits(['focus', 'open'])
</script>

<template>
  <article
    class="cursor-pointer rounded-card border bg-white p-4 shadow-sm transition-shadow hover:shadow-md"
    :class="active ? 'border-brand-500 ring-2 ring-brand-200' : 'border-stone-200'"
    @click="$emit('focus', listing)"
  >
    <div class="flex items-start justify-between gap-2">
      <div class="min-w-0">
        <p class="truncate text-xs text-stone-500">
          {{ listing.store.name }}
        </p>
        <h3 class="mt-0.5 font-bold text-stone-800">
          {{ listing.title }}
        </h3>
      </div>
      <CategoryBadge :category="listing.category" />
    </div>

    <div class="mt-2 flex items-baseline gap-2">
      <span class="text-lg font-bold text-brand-700">{{ formatPrice(listing.discount_price) }}</span>
      <span class="text-sm text-stone-400 line-through">{{ formatPrice(listing.original_price) }}</span>
      <span
        v-if="discountInfo(listing.original_price, listing.discount_price).label"
        class="rounded bg-amber-100 px-1.5 py-0.5 text-xs font-medium text-amber-800"
      >
        {{ discountInfo(listing.original_price, listing.discount_price).fold }} 折
      </span>
    </div>

    <dl class="mt-2 grid grid-cols-2 gap-x-3 gap-y-1 text-sm text-stone-600">
      <div>
        <dt class="sr-only">
          剩餘份數
        </dt>
        <dd :class="isListingAvailable(listing) ? 'font-medium text-stone-800' : 'font-medium text-red-600'">
          {{ isListingAvailable(listing) ? `剩餘 ${listing.quantity} 份` : (listing.quantity > 0 ? '已過取餐時段' : '已售完') }}
        </dd>
      </div>
      <div class="text-right">
        <dt class="sr-only">
          距離
        </dt>
        <dd v-if="listing.distance_km !== undefined">
          📍 {{ formatDistance(listing.distance_km) }}
        </dd>
      </div>
      <div class="col-span-2">
        <dt class="sr-only">
          取餐時段
        </dt>
        <dd>🕒 取餐 {{ formatPickupWindow(listing.pickup_start, listing.pickup_end) }}</dd>
      </div>
    </dl>

    <div class="mt-3">
      <button
        type="button"
        class="w-full rounded-lg border border-brand-600 px-3 py-1.5 text-sm font-medium text-brand-700 hover:bg-brand-50"
        @click.stop="$emit('open', listing)"
      >
        查看詳情與預訂
      </button>
    </div>
  </article>
</template>
