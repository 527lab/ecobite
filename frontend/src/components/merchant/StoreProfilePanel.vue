<script setup>
import { onMounted, reactive, ref } from 'vue'
import AppButton from '../AppButton.vue'
import AppCard from '../AppCard.vue'
import LoadingSpinner from '../LoadingSpinner.vue'
import { useToast } from '../useToast.js'
import { useAuthStore } from '../../stores/auth.js'
import * as merchantApi from '../../api/merchant.js'
import LocationPicker from './LocationPicker.vue'
import { validateStoreForm } from './merchantUtils.js'

const toast = useToast()
const auth = useAuthStore()

const form = reactive({ name: '', address: '', lat: '', lng: '', phone: '' })
const errors = ref({})
const loading = ref(true)
const saving = ref(false)
const loadError = ref('')

async function load() {
  loading.value = true
  loadError.value = ''
  try {
    Object.assign(form, await merchantApi.getMyStore())
    form.phone = form.phone || ''
  } catch (e) {
    loadError.value = e?.message || '載入店家資料失敗'
  } finally {
    loading.value = false
  }
}
onMounted(load)

async function save() {
  if (saving.value) return
  const res = validateStoreForm(form)
  errors.value = res.errors
  if (!res.payload) return
  saving.value = true
  try {
    const store = await merchantApi.updateMyStore(res.payload)
    Object.assign(form, store)
    form.phone = store.phone || ''
    auth.store = { ...(auth.store || {}), ...store }
    toast.success('已更新店家資料')
  } catch (e) {
    toast.error(e?.message || '儲存失敗，請稍後再試')
  } finally {
    saving.value = false
  }
}

const input =
  'mt-1 w-full rounded-lg border border-stone-300 px-3 py-2 text-sm focus:border-brand-600 focus:outline-none'
</script>

<template>
  <AppCard>
    <h2 class="text-lg font-bold text-stone-800">
      店家資料
    </h2>
    <LoadingSpinner v-if="loading" />
    <div
      v-else-if="loadError"
      class="mt-3 space-y-2"
    >
      <p
        class="rounded-lg bg-red-50 px-3 py-2 text-sm text-red-700"
        role="alert"
      >
        {{ loadError }}
      </p>
      <AppButton
        variant="secondary"
        size="sm"
        @click="load"
      >
        重試
      </AppButton>
    </div>
    <form
      v-else
      class="mt-3 space-y-3"
      novalidate
      @submit.prevent="save"
    >
      <label class="block text-sm font-medium text-stone-700">
        店名
        <input
          v-model="form.name"
          :class="input"
          maxlength="60"
        >
        <span
          v-if="errors.name"
          class="text-xs text-red-600"
        >{{ errors.name }}</span>
      </label>
      <label class="block text-sm font-medium text-stone-700">
        地址
        <input
          v-model="form.address"
          :class="input"
          maxlength="120"
        >
        <span
          v-if="errors.address"
          class="text-xs text-red-600"
        >{{ errors.address }}</span>
      </label>
      <label class="block text-sm font-medium text-stone-700">
        電話（選填）
        <input
          v-model="form.phone"
          :class="input"
          type="tel"
          placeholder="04-0000-0000"
        >
        <span
          v-if="errors.phone"
          class="text-xs text-red-600"
        >{{ errors.phone }}</span>
      </label>

      <div>
        <p class="text-sm font-medium text-stone-700">
          店家位置（點擊地圖選點）
        </p>
        <LocationPicker
          class="mt-1"
          :lat="form.lat"
          :lng="form.lng"
          @pick="({ lat, lng }) => { form.lat = lat; form.lng = lng }"
        />
      </div>
      <div class="grid grid-cols-2 gap-3">
        <label class="block text-sm font-medium text-stone-700">
          緯度
          <input
            v-model="form.lat"
            :class="input"
            type="number"
            step="any"
          >
          <span
            v-if="errors.lat"
            class="text-xs text-red-600"
          >{{ errors.lat }}</span>
        </label>
        <label class="block text-sm font-medium text-stone-700">
          經度
          <input
            v-model="form.lng"
            :class="input"
            type="number"
            step="any"
          >
          <span
            v-if="errors.lng"
            class="text-xs text-red-600"
          >{{ errors.lng }}</span>
        </label>
      </div>
      <div class="flex justify-end">
        <AppButton
          type="submit"
          :loading="saving"
        >
          儲存店家資料
        </AppButton>
      </div>
    </form>
  </AppCard>
</template>
