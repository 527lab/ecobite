<script setup>
import { onMounted, ref } from 'vue'
import AppButton from '../AppButton.vue'
import AppCard from '../AppCard.vue'
import * as merchantApi from '../../api/merchant.js'
import { formatPrice } from '../../utils/format.js'
import { normalizeVerifyCode } from './merchantUtils.js'

const emit = defineEmits(['verified'])

const code = ref('')
const input = ref(null)
const loading = ref(false)
const error = ref('')
const result = ref(null)

onMounted(() => input.value?.focus())

// 依 API 錯誤碼顯示明確訊息
function explain(e) {
  if (e?.status === 404) return '查無此核銷碼：核銷碼不存在，或該訂單不屬於本店。'
  if (e?.status === 409) return '此訂單已完成取餐或已取消，無法再次核銷。'
  return e?.message || '核銷失敗，請稍後再試'
}

async function submit() {
  if (loading.value) return
  const normalized = normalizeVerifyCode(code.value)
  error.value = ''
  result.value = null
  if (!normalized) {
    error.value = '請輸入核銷碼'
    input.value?.focus()
    return
  }
  loading.value = true
  try {
    result.value = await merchantApi.verifyOrder(normalized)
    code.value = ''
    emit('verified', result.value)
  } catch (e) {
    error.value = explain(e)
    input.value?.select()
  } finally {
    loading.value = false
    if (!result.value) input.value?.focus()
  }
}
</script>

<template>
  <AppCard>
    <h2 class="text-lg font-bold text-stone-800">
      核銷取餐
    </h2>
    <p class="mt-1 text-sm text-stone-500">
      請顧客出示核銷碼，輸入後按 Enter 即可完成取餐（不分大小寫）。
    </p>
    <form
      class="mt-3 flex gap-2"
      @submit.prevent="submit"
    >
      <input
        ref="input"
        v-model="code"
        class="min-w-0 flex-1 rounded-lg border border-stone-300 px-3 py-2.5 font-mono text-lg uppercase tracking-widest focus:border-brand-600 focus:outline-none"
        placeholder="例如 K7M2QX9A"
        autocomplete="off"
        autocapitalize="characters"
        aria-label="核銷碼"
      >
      <AppButton
        type="submit"
        :loading="loading"
      >
        核銷
      </AppButton>
    </form>

    <p
      v-if="error"
      class="mt-3 rounded-lg bg-red-50 px-3 py-2 text-sm text-red-700"
      role="alert"
    >
      {{ error }}
    </p>

    <div
      v-if="result"
      class="mt-3 rounded-lg bg-brand-50 p-3 text-sm text-brand-900"
      role="status"
    >
      <p class="font-bold">
        ✅ 已完成取餐
      </p>
      <p class="mt-1">
        {{ result.listing.title }} × {{ result.quantity }}
        （{{ formatPrice(result.unit_price * result.quantity) }}，到店付款）
      </p>
      <p>顧客：{{ result.user?.display_name || '—' }}</p>
    </div>
  </AppCard>
</template>
