<script setup>
import { ref, watch } from 'vue'
import QRCode from 'qrcode'

const props = defineProps({
  code: { type: String, required: true },
  size: { type: Number, default: 512 },
})

const dataUrl = ref('')
const failed = ref(false)

watch(
  () => props.code,
  async (code) => {
    failed.value = false
    try {
      // 內容即 verify_code；高容錯率讓螢幕反光時也好掃
      dataUrl.value = await QRCode.toDataURL(code, { width: props.size, margin: 2, errorCorrectionLevel: 'H' })
    } catch {
      dataUrl.value = ''
      failed.value = true
    }
  },
  { immediate: true },
)
</script>

<template>
  <img
    v-if="dataUrl"
    :src="dataUrl"
    :alt="`核銷碼 ${code} 的 QR Code`"
    class="aspect-square w-full bg-white"
    style="image-rendering: pixelated"
  >
  <p
    v-else-if="failed"
    class="text-sm text-red-600"
  >
    QR Code 產生失敗，請改出示核銷碼
  </p>
</template>
