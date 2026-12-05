import { beforeEach, describe, expect, it } from 'vitest'
import { mockRequest, resetMock, setMockDelay } from '../../api/mock.js'
import { emptyListingForm, normalizeVerifyCode, validateListingForm } from './merchantUtils.js'

setMockDelay(0)
const call = (method, path, opts) => mockRequest(method, path, opts)
const login = async (email) => (await call('POST', '/auth/login', { body: { email, password: 'demo1234' } })).token

beforeEach(() => resetMock())

describe('商家流程（mock 後端）', () => {
  it('新增 → 下架／上架 → 調庫存 → 消費者預訂 → 待取餐 → 核銷', async () => {
    const merchant = await login('merchant@example.com')
    const consumer = await login('consumer@example.com')

    const { payload } = validateListingForm({
      ...emptyListingForm(new Date(Date.now() - 60 * 60 * 1000)),
      title: '測試吐司', original_price: 80, discount_price: 40, quantity: 3, weight_kg: 0.4,
      // 取餐時段需涵蓋現在，確保可預訂
      pickup_start: new Date(Date.now() - 3600e3).toISOString().slice(0, 16),
      pickup_end: new Date(Date.now() + 7200e3).toISOString().slice(0, 16),
    })
    const created = await call('POST', '/merchant/listings', { token: merchant, body: payload })
    expect(created.quantity).toBe(3)

    const off = await call('PATCH', `/merchant/listings/${created.id}`, { token: merchant, body: { is_active: false } })
    expect(off.is_active).toBe(false)
    await call('PATCH', `/merchant/listings/${created.id}`, { token: merchant, body: { is_active: true } })
    const stock = await call('PATCH', `/merchant/listings/${created.id}`, { token: merchant, body: { quantity: 4 } })
    expect(stock.quantity).toBe(4)

    const order = await call('POST', '/orders', { token: consumer, body: { listing_id: created.id, quantity: 2 } })
    const pending = await call('GET', '/merchant/orders', { token: merchant, query: { status: 'reserved' } })
    expect(pending.items.some((o) => o.id === order.id)).toBe(true)

    const done = await call('POST', '/merchant/orders/verify', {
      token: merchant, body: { verify_code: normalizeVerifyCode(` ${order.verify_code.toLowerCase()} `) },
    })
    expect(done.status).toBe('completed')
    expect(done.user.display_name).toBeTruthy()
    await expect(
      call('POST', '/merchant/orders/verify', { token: merchant, body: { verify_code: order.verify_code } }),
    ).rejects.toMatchObject({ status: 409 })
    await expect(
      call('POST', '/merchant/orders/verify', { token: merchant, body: { verify_code: 'NOPE0000' } }),
    ).rejects.toMatchObject({ status: 404 })
  })
})
