import { describe, expect, it } from 'vitest'
import { dealStatus, dealText } from './chainDeals.js'

const SEVEN = [
  { start: '10:00', end: '17:00', discount: '65折' },
  { start: '19:00', end: '20:00', discount: '8折' },
  { start: '20:00', end: '03:00', discount: '65折' },
]
// 台北時間 hh:mm → Date（台北 = UTC+8）
const tpe = (hhmm) => {
  const [h, m] = hhmm.split(':').map(Number)
  return new Date(Date.UTC(2026, 11, 18, h - 8, m))
}

describe('dealStatus', () => {
  it.each([
    ['09:59', 'not_yet', '10:00'],
    ['10:00', 'active', '17:00'],
    ['17:30', 'not_yet', '19:00'],
    ['19:10', 'active', '20:00'],
    ['01:00', 'active', '03:00'],
    ['03:00', 'not_yet', '10:00'],
  ])('7-ELEVEN %s → %s', (t, status, time) => {
    const d = dealStatus(SEVEN, tpe(t))
    expect(d.status).toBe(status)
    expect(status === 'active' ? d.until : d.starts_at).toBe(time)
  })
})

describe('dealText', () => {
  it('formats both states', () => {
    expect(dealText({ status: 'active', discount: '7折', until: '24:00' })).toBe('折扣中・7折・至 24:00')
    expect(dealText({ status: 'not_yet', discount: '65折', starts_at: '10:00' })).toBe('未到時間・10:00 起 65折')
  })
})
