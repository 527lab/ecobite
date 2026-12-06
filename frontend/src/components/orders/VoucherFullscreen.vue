<script setup>
import { onBeforeUnmount, onMounted } from 'vue'
import VoucherQr from './VoucherQr.vue'
import { spacedCode } from '../../utils/orders.js'

defineProps({
  code: { type: String, required: true },
  title: { type: String, default: '' },
})
const emit = defineEmits(['close'])

const onKey = (e) => {
  if (e.key === 'Escape') emit('close')
}
onMounted(() => {
  window.addEventListener('keydown', onKey)
  document.body.style.overflow = 'hidden'
})
onBeforeUnmount(() => {
  window.removeEventListener('keydown', onKey)
  document.body.style.overflow = ''
})
</script>

<template>
  <div
    class="fixed inset-0 z-50 flex flex-col items-center justify-center gap-4 bg-white p-4"
    role="dialog"
    aria-modal="true"
    aria-label="取餐憑證"
    @click="emit('close')"
  >
    <p
      v-if="title"
      class="max-w-full truncate text-lg font-semibold text-stone-700"
    >
      {{ title }}
    </p>
    <div class="w-full max-w-[min(90vw,70vh)]">
      <VoucherQr :code="code" />
    </div>
    <p class="font-mono text-4xl font-bold tracking-widest text-brand-800 sm:text-5xl">
      {{ spacedCode(code) }}
    </p>
    <p class="text-sm text-stone-500">
      請向店家出示此畫面（點任意處關閉）
    </p>
    <button
      type="button"
      class="rounded-lg border border-stone-300 px-5 py-2.5 text-sm font-medium text-stone-700 hover:bg-stone-100"
      @click.stop="emit('close')"
    >
      關閉
    </button>
  </div>
</template>
