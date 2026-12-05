<script setup>
import { useToast } from './useToast.js'

const { toasts, remove } = useToast()
const styles = {
  success: 'bg-brand-700 text-white',
  error: 'bg-red-600 text-white',
  info: 'bg-stone-800 text-white',
}
</script>

<template>
  <div
    class="pointer-events-none fixed inset-x-0 bottom-4 z-50 flex flex-col items-center gap-2 px-4"
    aria-live="polite"
  >
    <TransitionGroup name="toast">
      <div
        v-for="t in toasts"
        :key="t.id"
        class="pointer-events-auto flex w-full max-w-sm items-center justify-between gap-3 rounded-xl px-4 py-3 text-sm shadow-lg"
        :class="styles[t.type] || styles.info"
        role="status"
      >
        <span>{{ t.message }}</span>
        <button
          type="button"
          class="opacity-80 hover:opacity-100"
          aria-label="關閉通知"
          @click="remove(t.id)"
        >
          ✕
        </button>
      </div>
    </TransitionGroup>
  </div>
</template>

<style scoped>
.toast-enter-active,
.toast-leave-active {
  transition: all 0.2s ease;
}
.toast-enter-from,
.toast-leave-to {
  opacity: 0;
  transform: translateY(8px);
}
</style>
