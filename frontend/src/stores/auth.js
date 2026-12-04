import { defineStore } from 'pinia'
import { TOKEN_KEY, setUnauthorizedHandler } from '../api/client.js'
import * as authApi from '../api/auth.js'

function readToken() {
  try {
    return localStorage.getItem(TOKEN_KEY)
  } catch {
    return null
  }
}

function writeToken(token) {
  try {
    if (token) localStorage.setItem(TOKEN_KEY, token)
    else localStorage.removeItem(TOKEN_KEY)
  } catch {
    // localStorage 不可用時僅保留於記憶體
  }
}

export const useAuthStore = defineStore('auth', {
  state: () => ({
    token: readToken(),
    user: null,
    store: null,
    ready: false, // 啟動還原完成（含 fetchMe）
  }),
  getters: {
    isLoggedIn: (s) => Boolean(s.token && s.user),
    role: (s) => s.user?.role || null,
    isConsumer: (s) => s.user?.role === 'consumer',
    isMerchant: (s) => s.user?.role === 'merchant',
  },
  actions: {
    _apply({ token, user, store }) {
      if (token !== undefined) {
        this.token = token
        writeToken(token)
      }
      this.user = user || null
      this.store = store || null
    },
    async login(email, password) {
      const { token, user } = await authApi.login(email, password)
      this._apply({ token, user })
      if (user.role === 'merchant') await this.fetchMe().catch(() => {})
      return user
    },
    async register(payload) {
      const { token, user } = await authApi.register(payload)
      this._apply({ token, user })
      if (user.role === 'merchant') await this.fetchMe().catch(() => {})
      return user
    },
    logout() {
      this.token = null
      this.user = null
      this.store = null
      writeToken(null)
    },
    async fetchMe() {
      const { user, store } = await authApi.fetchMe()
      this.user = user
      this.store = store || null
      return user
    },
    // 啟動時還原：有 token 就向後端確認身分，失敗則清除
    async restore() {
      if (this.token) {
        try {
          await this.fetchMe()
        } catch {
          this.logout()
        }
      }
      this.ready = true
    },
  },
})

// 401 時自動登出（client.js 無法直接 import store，改由此處註冊）
export function registerAuthHandlers(router) {
  setUnauthorizedHandler(() => {
    const auth = useAuthStore()
    if (!auth.token) return
    auth.logout()
    const route = router.currentRoute.value
    if (route.meta.requiresAuth) {
      router.push({ name: 'login', query: { redirect: route.fullPath } })
    }
  })
}
