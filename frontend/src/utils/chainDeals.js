// 連鎖超商（7-ELEVEN i珍食、全家友善食光）即期折扣狀態的顯示與計算工具。
// 正式資料與狀態由後端 GET /api/chain-stores 計算；這裡的 dealStatus 供 Mock 模式與測試使用。

const DAY = 24 * 60
const toMin = (hhmm) => {
  const [h, m] = hhmm.split(':').map(Number)
  return h * 60 + m
}

// windows: [{start:'10:00', end:'17:00', discount:'65折'}]；date 以 Asia/Taipei 計算
export function dealStatus(windows, date = new Date()) {
  const tpe = new Date(date.getTime() + 8 * 3600 * 1000)
  const now = tpe.getUTCHours() * 60 + tpe.getUTCMinutes()
  for (const w of windows) {
    const s = toMin(w.start)
    const e = toMin(w.end)
    const inside = s < e ? now >= s && now < e : now >= s || now < e
    if (inside) return { status: 'active', label: '折扣中', discount: w.discount, until: w.end, starts_at: null }
  }
  const next = [...windows].sort((a, b) => ((toMin(a.start) - now + DAY) % DAY) - ((toMin(b.start) - now + DAY) % DAY))[0]
  return { status: 'not_yet', label: '未到時間', discount: next.discount, until: null, starts_at: next.start }
}

export function dealText(deal) {
  if (!deal) return ''
  if (deal.status === 'active') return `折扣中・${deal.discount}・至 ${deal.until}`
  return `未到時間・${deal.starts_at} 起 ${deal.discount}`
}

export const CHAIN_STYLE = {
  seven: { short: '7', bg: 'bg-orange-500', text: 'text-orange-700', chip: 'bg-orange-50' },
  family: { short: '全', bg: 'bg-sky-600', text: 'text-sky-700', chip: 'bg-sky-50' },
}
