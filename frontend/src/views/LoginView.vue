<script setup>
import { reactive, ref } from 'vue'
import { RouterLink, useRoute, useRouter } from 'vue-router'
import { useAuthStore } from '../stores/auth.js'
import AppButton from '../components/AppButton.vue'
import AppCard from '../components/AppCard.vue'
import { useToast } from '../components/useToast.js'
import { safeRedirect } from '../utils/redirect.js'
import { USE_MOCK } from '../api/client.js'

const auth = useAuthStore()
const route = useRoute()
const router = useRouter()
const toast = useToast()

const form = reactive({ email: '', password: '' })
const errors = reactive({ email: '', password: '' })
const submitError = ref('')
const loading = ref(false)

function validate() {
  errors.email = /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(form.email) ? '' : '請輸入正確的 Email'
  errors.password = form.password ? '' : '請輸入密碼'
  return !errors.email && !errors.password
}

async function submit() {
  submitError.value = ''
  if (!validate()) return
  loading.value = true
  try {
    const user = await auth.login(form.email.trim(), form.password)
    toast.success(`歡迎回來，${user.display_name}`)
    await router.push(safeRedirect(route.query.redirect, user.role === 'merchant' ? '/merchant' : '/'))
  } catch (err) {
    submitError.value = err.message || '登入失敗，請稍後再試'
  } finally {
    loading.value = false
  }
}

// 示範帳號：真後端（flask seed）與 Mock 模式的帳號不同，依模式顯示
const DEMO_ACCOUNTS = USE_MOCK
  ? { consumer: 'consumer@example.com', merchant: 'merchant@example.com' }
  : { consumer: 'consumer1@example.com', merchant: 'merchant1@example.com' }

function fillDemo(email) {
  form.email = email
  form.password = 'demo1234'
}
</script>

<template>
  <section class="mx-auto max-w-md px-4 py-8">
    <h1 class="mb-4 text-2xl font-bold text-brand-800">
      登入
    </h1>
    <AppCard>
      <form
        class="space-y-4"
        novalidate
        @submit.prevent="submit"
      >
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
            class="w-full rounded-lg border border-stone-300 px-3 py-2"
            :aria-invalid="Boolean(errors.email)"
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
          >密碼</label>
          <input
            id="password"
            v-model="form.password"
            type="password"
            autocomplete="current-password"
            class="w-full rounded-lg border border-stone-300 px-3 py-2"
            :aria-invalid="Boolean(errors.password)"
          >
          <p
            v-if="errors.password"
            class="mt-1 text-xs text-red-600"
          >
            {{ errors.password }}
          </p>
        </div>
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
          登入
        </AppButton>
      </form>
      <p class="mt-4 text-center text-sm text-stone-600">
        還沒有帳號？
        <RouterLink
          :to="{ name: 'register', query: route.query }"
          class="text-brand-700 underline"
        >
          立即註冊
        </RouterLink>
      </p>
    </AppCard>

    <div class="mt-4 rounded-card border border-brand-200 bg-brand-50 p-4 text-sm text-brand-900">
      <p class="font-medium">
        示範帳號（密碼皆為 demo1234）
      </p>
      <ul class="mt-2 space-y-1">
        <li>
          消費者：
          <button
            type="button"
            class="underline"
            @click="fillDemo(DEMO_ACCOUNTS.consumer)"
          >
            {{ DEMO_ACCOUNTS.consumer }}
          </button>
        </li>
        <li>
          商家：
          <button
            type="button"
            class="underline"
            @click="fillDemo(DEMO_ACCOUNTS.merchant)"
          >
            {{ DEMO_ACCOUNTS.merchant }}
          </button>
        </li>
      </ul>
    </div>
  </section>
</template>
