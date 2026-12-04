import { describe, expect, it } from 'vitest'
import { formatDate, formatDistance, formatKg, formatPickupWindow, formatPrice } from './format.js'

const now = new Date(2026, 11, 4, 12, 0)
const at = (day, h, m) => new Date(2026, 11, day, h, m).toISOString()

describe('formatPrice', () => {
  it('加上 NT$ 與千分位', () => {
    expect(formatPrice(40)).toBe('NT$40')
    expect(formatPrice(1200)).toBe('NT$1,200')
  })
})

describe('formatKg', () => {
  it('以公斤顯示並去除多餘 0', () => {
    expect(formatKg(0.4)).toBe('0.4 公斤')
    expect(formatKg(2)).toBe('2 公斤')
    expect(formatKg(1.236)).toBe('1.24 公斤')
    expect(formatKg(0)).toBe('0 公斤')
  })
})

describe('formatDistance', () => {
  it('小於 1 km 用公尺，否則用公里', () => {
    expect(formatDistance(0.42)).toBe('420 m')
    expect(formatDistance(1.23)).toBe('1.2 km')
    expect(formatDistance(undefined)).toBe('')
  })
})

describe('formatPickupWindow', () => {
  it('今天 18:30–20:00', () => {
    expect(formatPickupWindow(at(4, 18, 30), at(4, 20, 0), now)).toBe('今天 18:30–20:00')
  })
  it('明天與跨日', () => {
    expect(formatPickupWindow(at(5, 9, 0), at(5, 10, 0), now)).toBe('明天 09:00–10:00')
    expect(formatPickupWindow(at(4, 22, 0), at(5, 1, 0), now)).toBe('今天 22:00–明天 01:00')
  })
})

describe('formatDate', () => {
  it('今天與其他日期', () => {
    expect(formatDate(at(4, 8, 5), now)).toBe('今天 08:05')
    expect(formatDate(at(1, 8, 5), now)).toBe('12/1 08:05')
    expect(formatDate(null, now)).toBe('')
  })
})
