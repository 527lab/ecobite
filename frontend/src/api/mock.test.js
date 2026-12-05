import { beforeEach, describe, expect, it } from 'vitest'
import { mockRequest, resetMock, setMockDelay } from './mock.js'

setMockDelay(0)

const call = (method, path, opts) => mockRequest(method, path, opts)
async function loginAs(email) {
  const res = await call('POST', '/auth/login', { body: { email, password: 'demo1234' } })
  return res.token
}
const rejects = (p, status, code) => expect(p).rejects.toMatchObject({ status, code })

beforeEach(() => resetMock())

describe('mock 認證', () => {
  it('登入成功／失敗', async () => {
    const res = await call('POST', '/auth/login', { body: { email: 'consumer@example.com', password: 'demo1234' } })
    expect(res.user.role).toBe('consumer')
    await rejects(call('POST', '/auth/login', { body: { email: 'consumer@example.com', password: 'wrong' } }), 401, 'unauthorized')
  })

  it('註冊商家會建立店家，email 重複回 409', async () => {
    const body = {
      email: 'new@example.com', password: 'abcd1234', role: 'merchant', display_name: '新店長',
      store: { name: '新店', address: '台中市', lat: 24.22, lng: 120.58 },
    }
    const res = await call('POST', '/auth/register', { body })
    const me = await call('GET', '/auth/me', { token: res.token })
    expect(me.store.name).toBe('新店')
    await rejects(call('POST', '/auth/register', { body }), 409, 'conflict')
    await rejects(call('POST', '/auth/register', { body: { ...body, email: 'x@y.zz', store: undefined } }), 400, 'validation_error')
  })
})

describe('mock 商品查詢', () => {
  it('有座標時依距離排序，且只回可預訂商品', async () => {
    const res = await call('GET', '/listings', { query: { lat: 24.226, lng: 120.58 } })
    expect(res.items.length).toBeGreaterThan(0)
    const distances = res.items.map((l) => l.distance_km)
    expect(distances).toEqual([...distances].sort((a, b) => a - b))
    expect(res.items.every((l) => l.is_active && l.quantity > 0)).toBe(true)
  })

  it('only_available=0 含售完商品；類別與價格篩選', async () => {
    const all = await call('GET', '/listings', { query: { only_available: '0' } })
    expect(all.items.some((l) => l.quantity === 0)).toBe(true)
    const bento = await call('GET', '/listings', { query: { category: 'bento,drink', max_price: 60 } })
    expect(bento.items.every((l) => ['bento', 'drink'].includes(l.category) && l.discount_price <= 60)).toBe(true)
  })

  it('下架商品對訪客 404', async () => {
    const all = await call('GET', '/merchant/listings', { token: await loginAs('merchant6@example.com') })
    const hidden = all.items.find((l) => !l.is_active)
    await rejects(call('GET', `/listings/${hidden.id}`), 404, 'not_found')
  })
})

describe('mock 訂單流程', () => {
  it('下單扣庫存、取消加回、不可超賣', async () => {
    const token = await loginAs('consumer@example.com')
    const before = await call('GET', '/listings/1')
    const order = await call('POST', '/orders', { token, body: { listing_id: 1, quantity: 2 } })
    expect(order.status).toBe('reserved')
    expect(order.verify_code).toMatch(/^[A-HJ-NP-Z2-9]{8}$/)
    expect((await call('GET', '/listings/1')).quantity).toBe(before.quantity - 2)
    await rejects(call('POST', '/orders', { token, body: { listing_id: 1, quantity: 5 } }), 409, 'sold_out')
    await call('POST', `/orders/${order.id}/cancel`, { token })
    expect((await call('GET', '/listings/1')).quantity).toBe(before.quantity)
    await rejects(call('POST', `/orders/${order.id}/cancel`, { token }), 409, 'conflict')
  })

  it('未登入 401、商家下單 403、數量不合法 400', async () => {
    await rejects(call('POST', '/orders', { body: { listing_id: 1, quantity: 1 } }), 401, 'unauthorized')
    const m = await loginAs('merchant@example.com')
    await rejects(call('POST', '/orders', { token: m, body: { listing_id: 1, quantity: 1 } }), 403, 'forbidden')
    const c = await loginAs('consumer@example.com')
    await rejects(call('POST', '/orders', { token: c, body: { listing_id: 1, quantity: 6 } }), 400, 'validation_error')
  })

  it('核銷改狀態並累加個人與公開統計', async () => {
    const c = await loginAs('consumer@example.com')
    const m = await loginAs('merchant@example.com')
    const before = await call('GET', '/stats/overview')
    const meBefore = await call('GET', '/stats/me', { token: c })
    const order = await call('POST', '/orders', { token: c, body: { listing_id: 1, quantity: 2 } })
    const pending = await call('GET', '/merchant/orders', { token: m })
    expect(pending.items.some((o) => o.id === order.id && o.user.display_name)).toBe(true)
    const done = await call('POST', '/merchant/orders/verify', { token: m, body: { verify_code: ` ${order.verify_code.toLowerCase()} ` } })
    expect(done.status).toBe('completed')
    await rejects(call('POST', '/merchant/orders/verify', { token: m, body: { verify_code: order.verify_code } }), 409, 'conflict')
    const after = await call('GET', '/stats/overview')
    expect(after.meals).toBe(before.meals + 2)
    expect(after.weight_kg).toBeCloseTo(before.weight_kg + 0.8, 2)
    expect(after.co2e_kg).toBeCloseTo(after.weight_kg * 2.7, 1)
    const meAfter = await call('GET', '/stats/me', { token: c })
    expect(meAfter.orders_completed).toBe(meBefore.orders_completed + 1)
  })

  it('別間店的商家不能核銷', async () => {
    const c = await loginAs('consumer@example.com')
    const other = await loginAs('merchant2@example.com')
    const order = await call('POST', '/orders', { token: c, body: { listing_id: 1, quantity: 1 } })
    await rejects(call('POST', '/merchant/orders/verify', { token: other, body: { verify_code: order.verify_code } }), 404, 'not_found')
  })
})

describe('mock 商家管理', () => {
  it('新增商品驗證價格，PATCH 可下架', async () => {
    const token = await loginAs('merchant@example.com')
    const base = {
      title: '測試商品', category: 'snack', original_price: 100, discount_price: 50, quantity: 3,
      weight_kg: 0.3, pickup_start: '2026-12-04T10:00:00Z', pickup_end: '2026-12-04T12:00:00Z',
    }
    await rejects(call('POST', '/merchant/listings', { token, body: { ...base, discount_price: 100 } }), 400, 'validation_error')
    const created = await call('POST', '/merchant/listings', { token, body: base })
    const patched = await call('PATCH', `/merchant/listings/${created.id}`, { token, body: { is_active: false } })
    expect(patched.is_active).toBe(false)
    await call('DELETE', `/merchant/listings/${created.id}`, { token })
    const other = await loginAs('merchant2@example.com')
    await rejects(call('PATCH', `/merchant/listings/${created.id}`, { token: other, body: { quantity: 1 } }), 404, 'not_found')
  })
})

describe('mock 公開統計', () => {
  it('趨勢補滿天數、排行依份數降冪', async () => {
    const trend = await call('GET', '/stats/trend', { query: { days: 7 } })
    expect(trend.items).toHaveLength(7)
    const ranking = await call('GET', '/stats/stores-ranking', { query: { limit: 3 } })
    expect(ranking.items.length).toBeLessThanOrEqual(3)
    const meals = ranking.items.map((r) => r.meals)
    expect(meals).toEqual([...meals].sort((a, b) => b - a))
    const overview = await call('GET', '/stats/overview')
    expect(overview.factor.co2e_per_kg).toBe(2.7)
  })

  it('stores 與 categories', async () => {
    expect((await call('GET', '/stores')).items.length).toBe(6)
    expect((await call('GET', '/categories')).items).toHaveLength(5)
  })
})
