import { beforeEach, describe, expect, it } from 'vitest'
import { mockRequest, resetMock, setMockDelay } from '../api/mock.js'
import { DEFAULT_LOCATION, buildListingQuery, groupByStore, sortByDistance } from './listingSearch.js'

setMockDelay(0)
beforeEach(() => resetMock())

// 模擬「開地圖 → 篩選 → 點商品 → 預訂 → 核銷碼」所用到的 API 呼叫順序
describe('地圖探索流程（mock 後端）', () => {
  it('依距離排序、類別與價格篩選皆生效', async () => {
    const all = await mockRequest('GET', '/listings', { query: buildListingQuery({ location: DEFAULT_LOCATION }) })
    expect(all.items.length).toBeGreaterThan(0)
    const dists = all.items.map((l) => l.distance_km)
    expect(dists).toEqual([...dists].sort((a, b) => a - b))
    expect(sortByDistance(all.items).map((l) => l.id)).toEqual(all.items.map((l) => l.id))
    expect(groupByStore(all.items).length).toBeGreaterThan(0)

    const cat = all.items[0].category
    const byCat = await mockRequest('GET', '/listings', { query: buildListingQuery({ location: DEFAULT_LOCATION, categories: [cat] }) })
    expect(byCat.items.every((l) => l.category === cat)).toBe(true)

    const cheap = await mockRequest('GET', '/listings', { query: buildListingQuery({ location: DEFAULT_LOCATION, maxPrice: 40 }) })
    expect(cheap.items.every((l) => l.discount_price <= 40)).toBe(true)
  })

  it('預訂成功拿到核銷碼並扣庫存；超買得到 409 sold_out', async () => {
    const login = await mockRequest('POST', '/auth/login', { body: { email: 'consumer@example.com', password: 'demo1234' } })
    const { items } = await mockRequest('GET', '/listings', { query: buildListingQuery({ location: DEFAULT_LOCATION }) })
    const target = items[0]
    const detail = await mockRequest('GET', `/listings/${target.id}`)
    const order = await mockRequest('POST', '/orders', { token: login.token, body: { listing_id: detail.id, quantity: 1 } })
    expect(order.verify_code).toMatch(/^[A-Z0-9]{8}$/)
    const after = await mockRequest('GET', `/listings/${target.id}`)
    expect(after.quantity).toBe(target.quantity - 1)
    await expect(
      mockRequest('POST', '/orders', { token: login.token, body: { listing_id: target.id, quantity: 5 } }).then(
        () => mockRequest('POST', '/orders', { token: login.token, body: { listing_id: target.id, quantity: 5 } }),
      ),
    ).rejects.toMatchObject({ status: 409, code: 'sold_out' })
  })
})
