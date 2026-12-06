<script setup>
import { nextTick, ref, watch } from 'vue'
import AppButton from '../AppButton.vue'

const props = defineProps({
  open: { type: Boolean, default: false },
  title: { type: String, default: '請確認' },
  message: { type: String, default: '' },
  confirmText: { type: String, default: '確定' },
  danger: { type: Boolean, default: false },
  loading: { type: Boolean, default: false },
})
const emit = defineEmits(['confirm', 'cancel'])
const cancelBtn = ref(null)

// 請求進行中不可關閉，避免狀態錯亂
const onCancel = () => {
  if (!props.loading) emit('cancel')
}

watch(
  () => props.open,
  async (v) => {
    if (v) {
      await nextTick()
      cancelBtn.value?.focus()
    }
  },
)
</script>

<template>
  <div
    v-if="open"
    class="fixed inset-0 z-50 flex items-end justify-center bg-black/40 p-4 sm:items-center"
    role="dialog"
    aria-modal="true"
    :aria-label="title"
    @keydown.esc="onCancel"
    @click.self="onCancel"
  >
    <div class="w-full max-w-sm rounded-card bg-white p-5 shadow-xl">
      <h3 class="text-lg font-bold text-stone-800">
        {{ title }}
      </h3>
      <p class="mt-2 whitespace-pre-line text-sm text-stone-600">
        {{ message }}
      </p>
      <div class="mt-5 flex justify-end gap-2">
        <button
          ref="cancelBtn"
          type="button"
          class="rounded-lg px-4 py-2.5 text-sm font-medium text-stone-700 hover:bg-stone-100 disabled:opacity-50"
          :disabled="loading"
          @click="onCancel"
        >
          取消
        </button>
        <AppButton
          :variant="danger ? 'danger' : 'primary'"
          :loading="loading"
          @click="emit('confirm')"
        >
          {{ confirmText }}
        </AppButton>
      </div>
    </div>
  </div>
</template>
