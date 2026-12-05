<script setup>
import { reactive, ref } from 'vue'
import { RouterLink, useRoute, useRouter } from 'vue-router'
import { useAuthStore } from '../stores/auth.js'
import AppButton from '../components/AppButton.vue'
import AppCard from '../components/AppCard.vue'
import { useToast } from '../components/useToast.js'
import { safeRedirect } from '../utils/redirect.js'

// 預設座標：靜宜大學
const DEFAULT_LAT = 24.2262
const DEFAULT_LNG = 120.5801

const auth = useAuthStore()
const route = useRoute()
const router = useRouter()
const toast = useToast()

const form = reactive({
  role: 'consumer', email: '', password: '', display_name: '',
  storeName: '', address: '', phone: '', lat: String(DEFAULT_LAT), lng: String(DEFAULT_LNG),
})
const errors = reactive({})
const submitError = ref('')
const loading = ref(false)

function validate() {
  const e = {}
  if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(form.email)) e.email = '請輸入正確的 Email'
  if (form.password.length < 8) e.password = '密碼至少需要 8 個字元'
  if (form.role === 'merchant') {
    if (!form.storeName.trim()) e.storeName = '請輸入店名'
    if (!form.address.trim()) e.address = '請輸入地址'
    const lat = Number(form.lat)
    const lng = Number(form.lng)
    if (form.lat === '' || Number.isNaN(lat) || lat < -90 || lat > 90) e.lat = '緯度需介於 -90 到 90'
    if (form.lng === '' || Number.isNaN(lng) || lng < -180 || lng > 180) e.lng = '經度需介於 -180 到 180'
  }
  Object.keys(errors).forEach((k) => delete errors[k])
  Object.assign(errors, e)
  return Object.keys(e).length === 0
}

function useMyLocation() {
  if (!navigator.geolocation) {
    toast.error('此瀏覽器不支援定位')
    return
  }
  navigator.geolocation.getCurrentPosition(
    (pos) => {
      form.lat = pos.coords.latitude.toFixed(6)
      form.lng = pos.coords.longitude.toFixed(6)
    },
    () => toast.error('無法取得定位，請手動輸入座標'),
  )
}

async function submit() {
  submitError.value = ''
  if (!validate()) return
  loading.value = true
  const payload = {
    email: form.email.trim(), password: form.password, role: form.role,
    display_name: form.display_name.trim() || undefined,
  }
  if (form.role === 'merchant') {
    payload.store = {
      name: form.storeName.trim(), address: form.address.trim(),
      lat: Number(form.lat), lng: Number(form.lng), phone: form.phone.trim() || undefined,
    }
  }
  try {
    const user = await auth.register(payload)
    toast.success('註冊成功，歡迎加入續食雷達！')
    await router.push(safeRedirect(route.query.redirect, user.role === 'merchant' ? '/merchant' : '/'))
  } catch (err) {
    submitError.value = err.message || '註冊失敗，請稍後再試'
  } finally {
    loading.value = false
  }
}

const inputClass = 'w-full rounded-lg border border-stone-300 px-3 py-2'
</script>

<template>
  <section class="mx-auto max-w-md px-4 py-8">
    <h1 class="mb-4 text-2xl font-bold text-brand-800">
      註冊
    </h1>
    <AppCard>
      <form
        class="space-y-4"
        novalidate
        @submit.prevent="submit"
      >
        <fieldset>
          <legend class="mb-1 text-sm font-medium">
            我是
          </legend>
          <div class="grid grid-cols-2 gap-2">
            <label
              v-for="r in [{ v: 'consumer', t: '消費者' }, { v: 'merchant', t: '商家' }]"
              :key="r.v"
              class="cursor-pointer rounded-lg border px-3 py-2 text-center text-sm"
              :class="form.role === r.v ? 'border-brand-600 bg-brand-50 font-medium text-brand-800' : 'border-stone-300'"
            >
              <input
                v-model="form.role"
                type="radio"
                name="role"
                :value="r.v"
                class="sr-only"
              >
              {{ r.t }}
            </label>
          </div>
        </fieldset>

        <div>
          <label
            for="email"
            class="mb-1 block text-sm font-medium"
          >Email</label>
          <input
            id="email"
            v-model="form.email"
            type="email"
            autocomplete="email"
            inputmode="email"
            :class="inputClass"
          >
          <p
            v-if="errors.email"
            class="mt-1 text-xs text-red-600"
          >
            {{ errors.email }}
          </p>
        </div>
        <div>
          <label
            for="password"
            class="mb-1 block text-sm font-medium"
          >密碼（至少 8 個字元）</label>
          <input
            id="password"
            v-model="form.password"
            type="password"
            autocomplete="new-password"
            :class="inputClass"
          >
          <p
            v-if="errors.password"
            class="mt-1 text-xs text-red-600"
          >
            {{ errors.password }}
          </p>
        </div>
        <div>
          <label
            for="display_name"
            class="mb-1 block text-sm font-medium"
          >暱稱（選填）</label>
          <input
            id="display_name"
            v-model="form.display_name"
            type="text"
            :class="inputClass"
          >
        </div>

        <template v-if="form.role === 'merchant'">
          <hr class="border-stone-200">
          <p class="text-sm font-medium text-brand-800">
            店家資料
          </p>
          <div>
            <label
              for="storeName"
              class="mb-1 block text-sm font-medium"
            >店名</label>
            <input
              id="storeName"
              v-model="form.storeName"
              type="text"
              :class="inputClass"
            >
            <p
              v-if="errors.storeName"
              class="mt-1 text-xs text-red-600"
            >
              {{ errors.storeName }}
            </p>
          </div>
          <div>
            <label
              for="address"
              class="mb-1 block text-sm font-medium"
            >地址</label>
            <input
              id="address"
              v-model="form.address"
              type="text"
              autocomplete="street-address"
              :class="inputClass"
            >
            <p
              v-if="errors.address"
              class="mt-1 text-xs text-red-600"
            >
              {{ errors.address }}
            </p>
          </div>
          <div>
            <label
              for="phone"
              class="mb-1 block text-sm font-medium"
            >電話（選填）</label>
            <input
              id="phone"
              v-model="form.phone"
              type="tel"
              autocomplete="tel"
              :class="inputClass"
            >
          </div>
          <div class="grid grid-cols-2 gap-3">
            <div>
              <label
                for="lat"
                class="mb-1 block text-sm font-medium"
              >緯度</label>
              <input
                id="lat"
                v-model="form.lat"
                type="text"
                inputmode="decimal"
                :class="inputClass"
              >
              <p
                v-if="errors.lat"
                class="mt-1 text-xs text-red-600"
              >
                {{ errors.lat }}
              </p>
            </div>
            <div>
              <label
                for="lng"
                class="mb-1 block text-sm font-medium"
              >經度</label>
              <input
                id="lng"
                v-model="form.lng"
                type="text"
                inputmode="decimal"
                :class="inputClass"
              >
              <p
                v-if="errors.lng"
                class="mt-1 text-xs text-red-600"
              >
                {{ errors.lng }}
              </p>
            </div>
          </div>
          <p class="text-xs text-stone-500">
            預設為靜宜大學座標，可手動修改或使用目前位置。
          </p>
          <AppButton
            variant="secondary"
            size="sm"
            @click="useMyLocation"
          >
            使用目前位置
          </AppButton>
        </template>

        <p
          v-if="submitError"
          class="rounded-lg bg-red-50 px-3 py-2 text-sm text-red-700"
          role="alert"
        >
          {{ submitError }}
        </p>
        <AppButton
          type="submit"
          block
          :loading="loading"
        >
          建立帳號
        </AppButton>
      </form>
      <p class="mt-4 text-center text-sm text-stone-600">
        已經有帳號？
        <RouterLink
          :to="{ name: 'login', query: route.query }"
          class="text-brand-700 underline"
        >
          前往登入
        </RouterLink>
      </p>
    </AppCard>
  </section>
</template>
