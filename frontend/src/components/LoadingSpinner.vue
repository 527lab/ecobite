<script setup>
defineProps({
  label: { type: String, default: '載入中…' },
})
</script>

<template>
  <div
    class="flex items-center justify-center gap-3 py-10 text-stone-500"
    role="status"
  >
    <span
      class="h-6 w-6 animate-spin rounded-full border-2 border-brand-600 border-t-transparent"
      aria-hidden="true"
    />
    <span class="text-sm">{{ label }}</span>
  </div>
</template>
