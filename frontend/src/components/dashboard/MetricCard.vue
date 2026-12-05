<script setup>
import { computed, toRef } from 'vue'
import AppCard from '../AppCard.vue'
import { useCountUp } from './useCountUp.js'

const props = defineProps({
  label: { type: String, required: true },
  value: { type: Number, default: 0 },
  unit: { type: String, default: '' },
  prefix: { type: String, default: '' },
  decimals: { type: Number, default: 0 },
  icon: { type: String, default: '🍃' },
  sdg: { type: String, default: '' },
})

const animated = useCountUp(toRef(props, 'value'), { decimals: props.decimals })
const text = computed(() =>
  animated.value.toLocaleString('en-US', {
    minimumFractionDigits: props.decimals,
    maximumFractionDigits: props.decimals,
  }),
)
</script>

<template>
  <AppCard>
    <div class="flex items-start justify-between gap-2">
      <span
        class="text-2xl"
        aria-hidden="true"
      >{{ icon }}</span>
      <span
        v-if="sdg"
        class="rounded-full bg-brand-100 px-2 py-0.5 text-xs font-semibold text-brand-800"
      >{{ sdg }}</span>
    </div>
    <p class="mt-3 text-sm text-stone-500">
      {{ label }}
    </p>
    <p class="mt-1 break-words text-2xl font-bold text-brand-800 sm:text-3xl">
      <span class="sr-only">{{ prefix }}{{ value.toLocaleString('en-US', { minimumFractionDigits: decimals, maximumFractionDigits: decimals }) }} {{ unit }}</span>
      <span aria-hidden="true">{{ prefix }}{{ text }}</span>
      <span
        v-if="unit"
        class="ml-1 text-sm font-medium text-stone-500"
        aria-hidden="true"
      >{{ unit }}</span>
    </p>
  </AppCard>
</template>
