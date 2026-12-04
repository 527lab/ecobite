export const formatPrice = (n) => `NT$${Math.round(Number(n) || 0).toLocaleString('en-US')}`

export const formatKg = (n) => `${(Math.round((Number(n) || 0) * 100) / 100).toFixed(2).replace(/\.?0+$/, '') || '0'} 公斤`

export function formatDistance(km) {
  if (km === undefined || km === null || Number.isNaN(Number(km))) return ''
  const v = Number(km)
  if (v < 1) return `${Math.round((v * 1000) / 10) * 10} m`
  return `${v.toFixed(1)} km`
}

const pad = (n) => String(n).padStart(2, '0')
const hhmm = (d) => `${pad(d.getHours())}:${pad(d.getMinutes())}`
const ymd = (d) => `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`

function dayLabel(date, now) {
  const dayDiff = Math.round((new Date(ymd(date)) - new Date(ymd(now))) / 86400000)
  if (dayDiff === 0) return '今天'
  if (dayDiff === 1) return '明天'
  if (dayDiff === -1) return '昨天'
  return `${date.getMonth() + 1}/${date.getDate()}`
}

export function formatDate(iso, now = new Date()) {
  if (!iso) return ''
  const d = new Date(iso)
  return `${dayLabel(d, now)} ${hhmm(d)}`
}

// 取餐時段：「今天 18:30–20:00」；跨日時結束時間前加日期標籤
export function formatPickupWindow(startIso, endIso, now = new Date()) {
  const s = new Date(startIso)
  const e = new Date(endIso)
  const end = ymd(s) === ymd(e) ? hhmm(e) : `${dayLabel(e, now)} ${hhmm(e)}`
  return `${dayLabel(s, now)} ${hhmm(s)}–${end}`
}
