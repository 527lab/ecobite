import { describe, expect, it } from 'vitest'
import { badgeStates, countByStatus, filterOrders, nextBadge, orderTotal, spacedCode } from './orders.js'

const orders = [
  { id: 1, status: 'reserved', quantity: 2, unit_price: 40 },
  { id: 2, status: 'completed', quantity: 1, unit_price: 60 },
  { id: 3, status: 'reserved', quantity: 1, unit_price: 20 },
]

describe('訂單輔助', () => {
  it('依狀態篩選與計數', () => {
    expect(filterOrders(orders, 'reserved').map((o) => o.id)).toEqual([1, 3])
    expect(countByStatus(orders)).toEqual({ reserved: 2, completed: 1, cancelled: 0 })
  })
  it('金額與核銷碼格式', () => {
    expect(orderTotal(orders[0])).toBe(80)
    expect(spacedCode('K7M2QX9A')).toBe('K7M2 QX9A')
    expect(spacedCode('')).toBe('')
  })
})

describe('成就徽章', () => {
  it('1／5／10 份解鎖', () => {
    expect(badgeStates(0).filter((b) => b.unlocked)).toHaveLength(0)
    expect(badgeStates(1).filter((b) => b.unlocked)).toHaveLength(1)
    expect(badgeStates(5).filter((b) => b.unlocked)).toHaveLength(2)
    expect(badgeStates(10).filter((b) => b.unlocked)).toHaveLength(3)
  })
  it('下一個徽章', () => {
    expect(nextBadge(3).remaining).toBe(2)
    expect(nextBadge(10)).toBeNull()
  })
})

describe('mock 流程：預訂 → 憑證 → 取消 → 庫存回補', () => {
  it('取消後庫存回補；成就數字與已完成訂單一致', async () => {
    const { mockRequest, resetMock, setMockDelay } = await import('../api/mock.js')
    const QRCode = (await import('qrcode')).default
    setMockDelay(0)
    resetMock()
    const login = await mockRequest('POST', '/auth/login', { body: { email: 'consumer@example.com', password: 'demo1234' } })
    const token = login.token
    const stock = async () => (await mockRequest('GET', '/listings/1', {})).quantity

    const before = await stock()
    const order = await mockRequest('POST', '/orders', { token, body: { listing_id: 1, quantity: 2 } })
    expect(order.verify_code).toMatch(/^[A-HJ-NP-Z2-9]{8}$/)
    expect(await stock()).toBe(before - 2)
    expect(await QRCode.toDataURL(order.verify_code)).toMatch(/^data:image\/png;base64,/)

    const mine = await mockRequest('GET', '/orders/mine', { token })
    expect(filterOrders(mine.items, 'reserved').map((o) => o.id)).toContain(order.id)

    await mockRequest('POST', `/orders/${order.id}/cancel`, { token })
    expect(await stock()).toBe(before)
    const after = await mockRequest('GET', '/orders/mine', { token })
    expect(filterOrders(after.items, 'cancelled').map((o) => o.id)).toContain(order.id)

    const done = filterOrders(after.items, 'completed')
    const stats = await mockRequest('GET', '/stats/me', { token })
    expect(stats.meals).toBe(done.reduce((s, o) => s + o.quantity, 0))
    expect(stats.orders_completed).toBe(done.length)
  })
})
