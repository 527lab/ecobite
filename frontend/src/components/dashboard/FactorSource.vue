<script setup>
import AppCard from '../AppCard.vue'

defineProps({
  factor: { type: Object, required: true },
})
</script>

<template>
  <AppCard>
    <h2 class="text-lg font-bold text-brand-800">
      資料來源與假設
    </h2>
    <dl class="mt-3 space-y-3 text-sm">
      <div>
        <dt class="text-stone-500">
          減碳係數
        </dt>
        <dd class="font-semibold text-stone-800">
          {{ factor.co2e_per_kg }} kg CO₂e／kg 食物
        </dd>
      </div>
      <div>
        <dt class="text-stone-500">
          來源
        </dt>
        <dd class="text-stone-800">
          <a
            :href="factor.source_url"
            target="_blank"
            rel="noopener noreferrer"
            class="text-brand-700 underline underline-offset-2 hover:text-brand-900"
          >{{ factor.source }}</a>
        </dd>
      </div>
      <div>
        <dt class="text-stone-500">
          假設說明
        </dt>
        <dd class="text-stone-800">
          {{ factor.assumption }}。套用於台灣情境為假設，非實測數據。
        </dd>
      </div>
    </dl>
    <p class="mt-4 rounded-lg bg-amber-50 px-3 py-2 text-xs text-amber-800">
      ⚠️ 數字為示範資料，僅供專題展示。
    </p>
  </AppCard>
</template>
