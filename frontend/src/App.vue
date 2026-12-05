<script setup>
import { computed, ref, watch } from 'vue'
import { RouterLink, RouterView, useRoute, useRouter } from 'vue-router'
import { useAuthStore } from './stores/auth.js'
import ToastHost from './components/ToastHost.vue'
import { useToast } from './components/useToast.js'

const auth = useAuthStore()
const route = useRoute()
const router = useRouter()
const toast = useToast()

const menuOpen = ref(false)
const userMenuOpen = ref(false)

const links = computed(() => {
  const list = [
    { to: '/', label: '探索' },
    { to: '/dashboard', label: '永續儀表板' },
  ]
  if (auth.isConsumer) {
    list.push({ to: '/orders', label: '我的訂單' }, { to: '/achievements', label: '我的成就' })
  }
  if (auth.isMerchant) list.push({ to: '/merchant', label: '商家後台' })
  return list
})

const roleLabel = computed(() => (auth.isMerchant ? '商家' : '消費者'))

watch(() => route.fullPath, () => {
  menuOpen.value = false
  userMenuOpen.value = false
})

function logout() {
  auth.logout()
  userMenuOpen.value = false
  menuOpen.value = false
  toast.info('已登出')
  if (route.meta.requiresAuth) router.push('/')
}

const linkClass = (active) => [
  'rounded-lg px-3 py-2 text-sm font-medium transition-colors',
  active ? 'bg-brand-100 text-brand-800' : 'text-stone-600 hover:bg-stone-100',
]
const isActive = (to) => (to === '/' ? route.path === '/' : route.path.startsWith(to))
</script>

<template>
  <div class="flex min-h-screen flex-col">
    <header class="sticky top-0 z-40 border-b border-stone-200 bg-white/95 backdrop-blur">
      <nav
        class="mx-auto flex max-w-5xl items-center justify-between gap-3 px-4 py-3"
        aria-label="主選單"
      >
        <RouterLink
          to="/"
          class="flex items-center gap-2 text-lg font-bold text-brand-700"
        >
          <span aria-hidden="true">🌿</span>續食雷達
        </RouterLink>

        <div class="hidden items-center gap-1 md:flex">
          <RouterLink
            v-for="l in links"
            :key="l.to"
            :to="l.to"
            :class="linkClass(isActive(l.to))"
          >
            {{ l.label }}
          </RouterLink>
        </div>

        <div class="hidden items-center gap-2 md:flex">
          <template v-if="auth.isLoggedIn">
            <div class="relative">
              <button
                type="button"
                class="flex items-center gap-2 rounded-lg px-3 py-2 text-sm text-stone-700 hover:bg-stone-100"
                :aria-expanded="userMenuOpen"
                @click="userMenuOpen = !userMenuOpen"
              >
                <span class="rounded-full bg-brand-100 px-2 py-0.5 text-xs text-brand-800">{{ roleLabel }}</span>
                {{ auth.user.display_name }} ▾
              </button>
              <div
                v-if="userMenuOpen"
                class="absolute right-0 mt-1 w-44 rounded-lg border border-stone-200 bg-white py-1 shadow-lg"
              >
                <p class="truncate px-4 py-2 text-xs text-stone-500">
                  {{ auth.user.email }}
                </p>
                <button
                  type="button"
                  class="w-full px-4 py-2 text-left text-sm hover:bg-stone-100"
                  @click="logout"
                >
                  登出
                </button>
              </div>
            </div>
          </template>
          <template v-else>
            <RouterLink
              to="/login"
              class="rounded-lg px-3 py-2 text-sm font-medium text-stone-700 hover:bg-stone-100"
            >
              登入
            </RouterLink>
            <RouterLink
              to="/register"
              class="rounded-lg bg-brand-600 px-4 py-2 text-sm font-medium text-white hover:bg-brand-700"
            >
              註冊
            </RouterLink>
          </template>
        </div>

        <button
          type="button"
          class="rounded-lg p-2 text-stone-700 hover:bg-stone-100 md:hidden"
          :aria-expanded="menuOpen"
          aria-label="開關選單"
          @click="menuOpen = !menuOpen"
        >
          <span class="block text-xl leading-none">{{ menuOpen ? '✕' : '☰' }}</span>
        </button>
      </nav>

      <div
        v-if="menuOpen"
        class="border-t border-stone-200 bg-white px-4 py-3 md:hidden"
      >
        <div class="flex flex-col gap-1">
          <RouterLink
            v-for="l in links"
            :key="l.to"
            :to="l.to"
            :class="linkClass(isActive(l.to))"
          >
            {{ l.label }}
          </RouterLink>
        </div>
        <div class="mt-3 border-t border-stone-100 pt-3">
          <template v-if="auth.isLoggedIn">
            <p class="px-3 pb-2 text-sm text-stone-500">
              {{ auth.user.display_name }}（{{ roleLabel }}）
            </p>
            <button
              type="button"
              class="w-full rounded-lg px-3 py-2 text-left text-sm font-medium text-stone-700 hover:bg-stone-100"
              @click="logout"
            >
              登出
            </button>
          </template>
          <div
            v-else
            class="flex gap-2"
          >
            <RouterLink
              to="/login"
              class="flex-1 rounded-lg border border-stone-300 px-3 py-2 text-center text-sm font-medium"
            >
              登入
            </RouterLink>
            <RouterLink
              to="/register"
              class="flex-1 rounded-lg bg-brand-600 px-3 py-2 text-center text-sm font-medium text-white"
            >
              註冊
            </RouterLink>
          </div>
        </div>
      </div>
    </header>

    <main class="flex-1">
      <RouterView />
    </main>

    <footer class="border-t border-stone-200 bg-white">
      <div class="mx-auto max-w-5xl space-y-1 px-4 py-6 text-xs text-stone-500">
        <p class="font-medium text-stone-600">
          續食雷達 EcoBite｜讓即期美食找到下一餐
        </p>
        <p>
          減碳量以每公斤食物 2.7 kg CO₂e 估算（參考 Too Good To Go 公布之係數），
          <RouterLink
            to="/dashboard"
            class="text-brand-700 underline"
          >
            詳見永續儀表板
          </RouterLink>。
        </p>
      </div>
    </footer>

    <ToastHost />
  </div>
</template>
