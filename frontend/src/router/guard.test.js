import { beforeEach, describe, expect, it, vi } from 'vitest'
import { createMemoryHistory } from 'vue-router'
import { createPinia, setActivePinia } from 'pinia'

// 測試環境（node）沒有 localStorage / document，提供最小替身
const storage = new Map()
vi.stubGlobal('localStorage', {
  getItem: (k) => (storage.has(k) ? storage.get(k) : null),
  setItem: (k, v) => storage.set(k, String(v)),
  removeItem: (k) => storage.delete(k),
})
vi.stubGlobal('document', { title: '' })

const { createAppRouter } = await import('./index.js')
const { useAuthStore } = await import('../stores/auth.js')
const { setMockDelay, resetMock } = await import('../api/mock.js')
setMockDelay(0)

async function setup() {
  setActivePinia(createPinia())
  const router = createAppRouter(createMemoryHistory())
  await router.push('/')
  await router.isReady()
  return { router, auth: useAuthStore() }
}

beforeEach(() => {
  storage.clear()
  resetMock()
})

describe('路由守衛', () => {
  it('未登入進需登入頁 → /login?redirect=', async () => {
    const { router } = await setup()
    await router.push('/orders')
    expect(router.currentRoute.value.path).toBe('/login')
    expect(router.currentRoute.value.query.redirect).toBe('/orders')
  })

  it('公開頁面可直接進入', async () => {
    const { router } = await setup()
    for (const path of ['/', '/dashboard', '/listings/1', '/login', '/register']) {
      await router.push(path)
      expect(router.currentRoute.value.path).toBe(path)
    }
  })

  it('角色不符 → 導向首頁', async () => {
    const { router, auth } = await setup()
    await auth.login('consumer@example.com', 'demo1234')
    await router.push('/merchant')
    expect(router.currentRoute.value.path).toBe('/')
    await router.push('/orders')
    expect(router.currentRoute.value.path).toBe('/orders')

    await auth.login('merchant@example.com', 'demo1234')
    await router.push('/achievements')
    expect(router.currentRoute.value.path).toBe('/')
    await router.push('/merchant')
    expect(router.currentRoute.value.path).toBe('/merchant')
    expect(auth.store.name).toBe('晨光麵包坊')
  })

  it('已登入進 /login 導回首頁；登出後回到需登入頁會被擋', async () => {
    const { router, auth } = await setup()
    await auth.login('consumer@example.com', 'demo1234')
    await router.push('/login')
    expect(router.currentRoute.value.path).toBe('/')
    auth.logout()
    expect(localStorage.getItem('ecobite_token')).toBeNull()
    await router.push('/orders')
    expect(router.currentRoute.value.path).toBe('/login')
  })
})

describe('auth store', () => {
  it('token 存 localStorage，重新啟動時還原使用者', async () => {
    const { auth } = await setup()
    await auth.login('consumer@example.com', 'demo1234')
    expect(localStorage.getItem('ecobite_token')).toBe(auth.token)

    setActivePinia(createPinia())
    const fresh = useAuthStore()
    expect(fresh.user).toBeNull()
    await fresh.restore()
    expect(fresh.isLoggedIn).toBe(true)
    expect(fresh.user.email).toBe('consumer@example.com')
  })

  it('token 失效時還原會清除登入狀態', async () => {
    storage.set('ecobite_token', 'mock.9999')
    setActivePinia(createPinia())
    const auth = useAuthStore()
    await auth.restore()
    expect(auth.isLoggedIn).toBe(false)
    expect(localStorage.getItem('ecobite_token')).toBeNull()
  })

  it('登入失敗丟出含 code 與 message 的錯誤', async () => {
    const { auth } = await setup()
    await expect(auth.login('consumer@example.com', 'bad')).rejects.toMatchObject({ code: 'unauthorized', status: 401 })
  })
})
