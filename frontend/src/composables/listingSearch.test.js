import { describe, expect, it } from 'vitest'
import {
  DEFAULT_LOCATION, PRICE_LIMIT, buildListingQuery, discountInfo, groupByStore,
  hasActiveFilters, markerLabel, quantityOptions, sortByDistance,
} from './listingSearch.js'

describe('buildListingQuery', () => {
  it('預設只帶座標、排序與僅可預訂', () => {
    expect(buildListingQuery({ location: DEFAULT_LOCATION })).toEqual({
      sort: 'distance', limit: 100, lat: 24.226, lng: 120.58, only_available: 1,
    })
  })
  it('帶入類別與價格區間；價格上限等於滑桿最大值時不送 max_price', () => {
    const q = buildListingQuery({ location: DEFAULT_LOCATION, categories: ['bakery', 'drink'], minPrice: 20, maxPrice: 80 })
    expect(q.category).toEqual(['bakery', 'drink'])
    expect(q.min_price).toBe(20)
    expect(q.max_price).toBe(80)
    expect(buildListingQuery({ maxPrice: PRICE_LIMIT }).max_price).toBeUndefined()
  })
  it('取消「僅顯示可預訂」會送 0；沒有座標就不送 lat/lng', () => {
    const q = buildListingQuery({ onlyAvailable: false })
    expect(q.only_available).toBe(0)
    expect(q.lat).toBeUndefined()
    expect(q.lng).toBeUndefined()
  })
})

describe('sortByDistance', () => {
  it('由近到遠，沒有距離的排最後', () => {
    const items = [{ id: 1, distance_km: 2 }, { id: 2 }, { id: 3, distance_km: 0.4 }, { id: 4, distance_km: 1 }]
    expect(sortByDistance(items).map((x) => x.id)).toEqual([3, 4, 1, 2])
  })
  it('不改動原陣列', () => {
    const items = [{ id: 1, distance_km: 2 }, { id: 2, distance_km: 1 }]
    sortByDistance(items)
    expect(items[0].id).toBe(1)
  })
})

describe('groupByStore', () => {
  it('同店商品合併並加總份數', () => {
    const s1 = { id: 1, name: 'A' }
    const s2 = { id: 2, name: 'B' }
    const groups = groupByStore([
      { id: 1, store: s1, quantity: 3 },
      { id: 2, store: s2, quantity: 1 },
      { id: 3, store: s1, quantity: 2 },
    ])
    expect(groups).toHaveLength(2)
    expect(groups[0].portions).toBe(5)
    expect(groups[0].listings.map((l) => l.id)).toEqual([1, 3])
  })
})

describe('discountInfo', () => {
  it('計算折數與省下百分比', () => {
    expect(discountInfo(80, 40)).toEqual({ percentOff: 50, fold: 5, label: '5 折（省 50%）' })
    expect(discountInfo(100, 65).fold).toBe(6.5)
  })
  it('沒有折扣時回空標籤', () => {
    expect(discountInfo(50, 50).label).toBe('')
  })
})

describe('quantityOptions', () => {
  it('1 ~ min(5, 剩餘)', () => {
    expect(quantityOptions(3)).toEqual([1, 2, 3])
    expect(quantityOptions(12)).toEqual([1, 2, 3, 4, 5])
    expect(quantityOptions(0)).toEqual([])
  })
})

describe('其他', () => {
  it('markerLabel 超過 99 顯示 99+', () => {
    expect(markerLabel(7)).toBe('7')
    expect(markerLabel(120)).toBe('99+')
  })
  it('hasActiveFilters', () => {
    expect(hasActiveFilters({})).toBe(false)
    expect(hasActiveFilters({ categories: ['bento'] })).toBe(true)
    expect(hasActiveFilters({ onlyAvailable: false })).toBe(true)
  })
})
