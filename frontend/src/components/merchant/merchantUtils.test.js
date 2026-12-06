import { describe, expect, it } from 'vitest'
import {
  defaultPickupWindow, emptyListingForm, listingStatus, normalizeVerifyCode, summarize,
  validateListingForm, validateStoreForm,
} from './merchantUtils.js'

const valid = () => ({
  ...emptyListingForm(new Date(2026, 11, 4, 14, 10)),
  title: ' 吐司 ', original_price: 80, discount_price: 40, quantity: 3, weight_kg: 0.4,
})

describe('validateListingForm', () => {
  it('合法表單回傳 payload（ISO 時間、去空白）', () => {
    const { errors, payload } = validateListingForm(valid())
    expect(errors).toEqual({})
    expect(payload.title).toBe('吐司')
    expect(payload.pickup_start).toMatch(/Z$/)
  })
  it('折扣價必須低於原價', () => {
    expect(validateListingForm({ ...valid(), discount_price: 80 }).errors.discount_price).toBeTruthy()
  })
  it('數量不可為負、重量須大於 0、結束須晚於開始', () => {
    const f = valid()
    expect(validateListingForm({ ...f, quantity: -1 }).errors.quantity).toBeTruthy()
    expect(validateListingForm({ ...f, quantity: 0 }).errors.quantity).toBeUndefined()
    expect(validateListingForm({ ...f, weight_kg: 0 }).errors.weight_kg).toBeTruthy()
    expect(validateListingForm({ ...f, pickup_end: f.pickup_start }).errors.pickup_end).toBeTruthy()
  })
  it('重量四捨五入後為 0 視為無效；純空白視為未填', () => {
    expect(validateListingForm({ ...valid(), weight_kg: 0.004 }).errors.weight_kg).toBeTruthy()
    expect(validateListingForm({ ...valid(), weight_kg: 0.01 }).errors.weight_kg).toBeUndefined()
    expect(validateListingForm({ ...valid(), quantity: '   ' }).errors.quantity).toBeTruthy()
  })
  it('必填欄位為空', () => {
    const { errors } = validateListingForm({ ...valid(), title: '  ', original_price: '' })
    expect(errors.title).toBeTruthy()
    expect(errors.original_price).toBeTruthy()
  })
})

describe('defaultPickupWindow', () => {
  it('預設今天打烊（21:00）前', () => {
    const { start, end } = defaultPickupWindow(new Date(2026, 11, 4, 14, 10))
    expect(start).toBe('2026-12-04T14:30')
    expect(end).toBe('2026-12-04T21:00')
  })
  it('已接近打烊時結束時間為開始後 1 小時', () => {
    const { start, end } = defaultPickupWindow(new Date(2026, 11, 4, 20, 50))
    expect(new Date(end) > new Date(start)).toBe(true)
  })
})

describe('其他', () => {
  it('核銷碼不分大小寫並去空白', () => {
    expect(normalizeVerifyCode(' k7m2 qx9a ')).toBe('K7M2QX9A')
  })
  it('店家表單驗證', () => {
    expect(validateStoreForm({ name: '', address: 'a', lat: 24, lng: 120 }).errors.name).toBeTruthy()
    expect(validateStoreForm({ name: 'a', address: 'a', lat: 99, lng: 120 }).errors.lat).toBeTruthy()
    expect(validateStoreForm({ name: 'a', address: 'a', lat: 24, lng: 120, phone: '04-2600-0001' }).errors).toEqual({})
  })
  it('摘要與商品狀態', () => {
    const now = Date.parse('2026-12-04T10:00:00Z')
    const ls = [
      { is_active: true, quantity: 3, pickup_end: '2026-12-04T12:00:00Z' },
      { is_active: true, quantity: 0, pickup_end: '2026-12-04T12:00:00Z' },
      { is_active: false, quantity: 5, pickup_end: '2026-12-04T12:00:00Z' },
    ]
    expect(summarize(ls, [{}, {}], now)).toEqual({ pending: 2, activeListings: 2, remainingPortions: 3 })
    expect(ls.map((l) => listingStatus(l, now).key)).toEqual(['on', 'soldout', 'off'])
    expect(listingStatus(ls[0], Date.parse('2026-12-04T13:00:00Z')).key).toBe('expired')
    expect(summarize(ls, [], Date.parse('2026-12-04T13:00:00Z')).remainingPortions).toBe(0)
  })
})
