<script setup>
defineProps({
  pending: { type: Number, default: 0 },
  activeListings: { type: Number, default: 0 },
  remainingPortions: { type: Number, default: 0 },
})
</script>

<template>
  <div class="grid grid-cols-3 gap-2 sm:gap-4">
    <div class="rounded-card border border-stone-200 bg-white p-3 text-center shadow-sm sm:p-4">
      <p class="text-2xl font-bold text-brand-700 sm:text-3xl">
        {{ pending }}
      </p>
      <p class="mt-1 text-xs text-stone-500 sm:text-sm">
        今日待取餐
      </p>
    </div>
    <div class="rounded-card border border-stone-200 bg-white p-3 text-center shadow-sm sm:p-4">
      <p class="text-2xl font-bold text-brand-700 sm:text-3xl">
        {{ activeListings }}
      </p>
      <p class="mt-1 text-xs text-stone-500 sm:text-sm">
        上架中商品
      </p>
    </div>
    <div class="rounded-card border border-stone-200 bg-white p-3 text-center shadow-sm sm:p-4">
      <p class="text-2xl font-bold text-brand-700 sm:text-3xl">
        {{ remainingPortions }}
      </p>
      <p class="mt-1 text-xs text-stone-500 sm:text-sm">
        剩餘總份數
      </p>
    </div>
  </div>
</template>
