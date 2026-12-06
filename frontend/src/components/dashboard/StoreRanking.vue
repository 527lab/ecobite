<script setup>
import { computed } from 'vue'
import { formatKg } from '../../utils/format.js'

const props = defineProps({
  // [{store:{id,name}, meals, weight_kg, co2e_kg}]
  items: { type: Array, default: () => [] },
})

const MEDALS = [
  { icon: '🥇', cls: 'bg-amber-100 text-amber-800 ring-amber-300' },
  { icon: '🥈', cls: 'bg-stone-200 text-stone-700 ring-stone-300' },
  { icon: '🥉', cls: 'bg-orange-100 text-orange-800 ring-orange-300' },
]

const max = computed(() => Math.max(1, ...props.items.map((i) => i.meals)))
const widthOf = (meals) => `${Math.max(4, Math.round((meals / max.value) * 100))}%`
</script>

<template>
  <ol class="space-y-3">
    <li
      v-for="(row, idx) in items"
      :key="row.store.id"
      class="flex items-center gap-3"
    >
      <span
        class="flex h-9 w-9 shrink-0 items-center justify-center rounded-full text-sm font-bold ring-1"
        :class="MEDALS[idx] ? MEDALS[idx].cls : 'bg-stone-100 text-stone-500 ring-stone-200'"
        :aria-label="`第 ${idx + 1} 名`"
      >
        {{ MEDALS[idx] ? MEDALS[idx].icon : idx + 1 }}
      </span>
      <div class="min-w-0 flex-1">
        <div class="flex items-baseline justify-between gap-2">
          <span
            class="truncate font-medium"
            :class="idx < 3 ? 'text-stone-900' : 'text-stone-700'"
          >{{ row.store.name }}</span>
          <span class="shrink-0 text-sm font-semibold text-brand-800">{{ row.meals }} 份</span>
        </div>
        <div class="mt-1 h-2 overflow-hidden rounded-full bg-stone-100">
          <div
            class="h-full rounded-full"
            :class="idx === 0 ? 'bg-amber-400' : 'bg-brand-400'"
            :style="{ width: widthOf(row.meals) }"
          />
        </div>
        <p class="mt-1 text-xs text-stone-500">
          {{ formatKg(row.weight_kg) }}・減碳 {{ row.co2e_kg }} kg CO₂e
        </p>
      </div>
    </li>
  </ol>
</template>
