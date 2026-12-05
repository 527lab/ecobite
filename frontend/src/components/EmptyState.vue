<script setup>
defineProps({
  icon: { type: String, default: '🍃' },
  title: { type: String, default: '目前沒有資料' },
  description: { type: String, default: '' },
})
</script>

<template>
  <div class="flex flex-col items-center gap-2 py-12 text-center">
    <div
      class="text-4xl"
      aria-hidden="true"
    >
      {{ icon }}
    </div>
    <p class="font-medium text-stone-700">
      {{ title }}
    </p>
    <p
      v-if="description"
      class="text-sm text-stone-500"
    >
      {{ description }}
    </p>
    <div class="mt-2">
      <slot />
    </div>
  </div>
</template>
