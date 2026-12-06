<script setup>
import { computed } from 'vue'
import { PRICE_LIMIT } from '../../composables/listingSearch.js'
import { categoryMeta } from '../../utils/categories.js'

const props = defineProps({
  categories: { type: Array, default: () => [] }, // [{key,label}]
  filters: { type: Object, required: true }, // {categories, minPrice, maxPrice, onlyAvailable}
  dirty: { type: Boolean, default: false },
})
const emit = defineEmits(['update:filters', 'reset'])

const priceText = computed(() => {
  const max = props.filters.maxPrice >= PRICE_LIMIT ? `${PRICE_LIMIT}+` : props.filters.maxPrice
  return `NT$${props.filters.minPrice} – ${max}`
})

function patch(change) {
  emit('update:filters', { ...props.filters, ...change })
}

function toggleCategory(key) {
  const set = new Set(props.filters.categories)
  if (set.has(key)) set.delete(key)
  else set.add(key)
  patch({ categories: [...set] })
}

// 兩個滑桿互相限制：最低價不超過最高價
function setMin(e) {
  const v = Math.min(Number(e.target.value), props.filters.maxPrice)
  e.target.value = String(v) // 夾限後同步 DOM，避免拖把與狀態不一致
  patch({ minPrice: v })
}
function setMax(e) {
  const v = Math.max(Number(e.target.value), props.filters.minPrice)
  e.target.value = String(v)
  patch({ maxPrice: v })
}
</script>

<template>
  <div class="space-y-3">
    <div
      class="flex flex-wrap gap-2"
      role="group"
      aria-label="品項類別（可多選）"
    >
      <button
        v-for="c in categories"
        :key="c.key"
        type="button"
        class="rounded-full border px-3 py-1 text-sm transition-colors"
        :class="filters.categories.includes(c.key)
          ? 'border-brand-600 bg-brand-600 text-white'
          : 'border-stone-300 bg-white text-stone-700 hover:bg-stone-100'"
        :aria-pressed="filters.categories.includes(c.key)"
        @click="toggleCategory(c.key)"
      >
        {{ c.label || categoryMeta(c.key).label }}
      </button>
    </div>

    <div class="flex flex-wrap items-end gap-x-6 gap-y-3">
      <div class="min-w-56 flex-1">
        <p class="text-sm font-medium text-stone-700">
          價格區間：<span class="font-normal text-stone-600">{{ priceText }}</span>
        </p>
        <div class="mt-1 grid grid-cols-2 gap-3">
          <label class="text-xs text-stone-500">
            最低
            <input
              type="range"
              min="0"
              :max="PRICE_LIMIT"
              step="10"
              :value="filters.minPrice"
              class="w-full accent-brand-600"
              aria-label="最低價格"
              @input="setMin"
            >
          </label>
          <label class="text-xs text-stone-500">
            最高
            <input
              type="range"
              min="0"
              :max="PRICE_LIMIT"
              step="10"
              :value="filters.maxPrice"
              class="w-full accent-brand-600"
              aria-label="最高價格"
              @input="setMax"
            >
          </label>
        </div>
      </div>

      <label class="flex items-center gap-2 text-sm text-stone-700">
        <input
          type="checkbox"
          class="h-4 w-4 accent-brand-600"
          :checked="filters.onlyAvailable"
          @change="patch({ onlyAvailable: $event.target.checked })"
        >
        僅顯示可預訂
      </label>

      <button
        v-if="dirty"
        type="button"
        class="text-sm text-brand-700 underline"
        @click="emit('reset')"
      >
        清除篩選
      </button>
    </div>
  </div>
</template>
