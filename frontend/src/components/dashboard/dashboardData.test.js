import { beforeEach, describe, expect, it } from 'vitest'
import { resetMock, setMockDelay } from '../../api/mock.js'
import { getOverview, getStoresRanking, getTrend } from '../../api/stats.js'

setMockDelay(0)
beforeEach(() => resetMock())

describe('儀表板資料（mock）', () => {
  it('overview 與店家排行加總一致，減碳量 = 重量 × 係數', async () => {
    const ov = await getOverview()
    const { items } = await getStoresRanking(100)
    expect(items.reduce((s, r) => s + r.meals, 0)).toBe(ov.meals)
    expect(ov.co2e_kg).toBeCloseTo(ov.weight_kg * ov.factor.co2e_per_kg, 1)
    expect(ov.factor.source_url).toMatch(/^https:\/\//)
    for (let i = 1; i < items.length; i++) expect(items[i - 1].meals).toBeGreaterThanOrEqual(items[i].meals)
  })

  it('趨勢依天數回傳補 0 的連續日期，且不超過累計', async () => {
    const ov = await getOverview()
    for (const n of [7, 14, 30]) {
      const { items } = await getTrend(n)
      expect(items).toHaveLength(n)
      expect(items.reduce((s, d) => s + d.meals, 0)).toBeLessThanOrEqual(ov.meals)
    }
    const week = (await getTrend(7)).items
    expect(week.some((d) => d.meals > 0)).toBe(true)
  })
})
