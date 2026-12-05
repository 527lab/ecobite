// 訂單頁與成就頁共用的純邏輯（不依賴 DOM，方便單元測試）
export const ORDER_TABS = [
  { key: 'reserved', label: '待取餐' },
  { key: 'completed', label: '已完成' },
  { key: 'cancelled', label: '已取消' },
]

export const STATUS_META = {
  reserved: { label: '待取餐', classes: 'bg-amber-100 text-amber-800' },
  completed: { label: '已完成', classes: 'bg-brand-100 text-brand-800' },
  cancelled: { label: '已取消', classes: 'bg-stone-200 text-stone-600' },
}

export const statusMeta = (status) =>
  STATUS_META[status] || { label: status, classes: 'bg-stone-100 text-stone-700' }

export const filterOrders = (orders, status) => orders.filter((o) => o.status === status)

export const countByStatus = (orders) =>
  Object.fromEntries(ORDER_TABS.map((t) => [t.key, filterOrders(orders, t.key).length]))

export const orderTotal = (order) => order.quantity * order.unit_price

// 核銷碼 8 碼分兩段顯示（K7M2 QX9A），僅供閱讀；QR 內容仍是原始 verify_code
export const spacedCode = (code) => (code && code.length === 8 ? `${code.slice(0, 4)} ${code.slice(4)}` : code || '')

// 成就徽章：依累計成功取餐份數解鎖（純前端邏輯）
export const BADGES = [
  { key: 'first', min: 1, icon: '🌱', title: '惜食新芽', desc: '累計成功取餐 1 份' },
  { key: 'five', min: 5, icon: '🌿', title: '惜食達人', desc: '累計成功取餐 5 份' },
  { key: 'ten', min: 10, icon: '🌳', title: '地球守護者', desc: '累計成功取餐 10 份' },
]

export const badgeStates = (meals) =>
  BADGES.map((b) => ({ ...b, unlocked: (Number(meals) || 0) >= b.min }))

// 下一個尚未解鎖的徽章與還差幾份；全數解鎖回 null
export function nextBadge(meals) {
  const m = Number(meals) || 0
  const next = BADGES.find((b) => m < b.min)
  return next ? { badge: next, remaining: next.min - m } : null
}
