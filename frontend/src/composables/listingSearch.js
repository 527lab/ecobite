// 地圖探索頁的純函式：查詢參數組裝、排序、分組、折扣與數量計算（可單元測試）

// 預設位置：靜宜大學
export const DEFAULT_LOCATION = { lat: 24.226, lng: 120.58 }
export const PRICE_LIMIT = 200 // 價格滑桿上限；等於上限時視為「不設上限」
export const MAX_ORDER_QTY = 5

// 組出 GET /api/listings 的 query。空值一律省略。
export function buildListingQuery({ location, categories = [], minPrice = 0, maxPrice = PRICE_LIMIT, onlyAvailable = true } = {}) {
  const query = { sort: 'distance', limit: 100 }
  if (location && Number.isFinite(location.lat) && Number.isFinite(location.lng)) {
    query.lat = location.lat
    query.lng = location.lng
  }
  if (categories.length) query.category = [...categories]
  if (Number(minPrice) > 0) query.min_price = Math.round(Number(minPrice))
  if (Number.isFinite(Number(maxPrice)) && Number(maxPrice) >= 0 && Number(maxPrice) < PRICE_LIMIT) query.max_price = Math.round(Number(maxPrice))
  query.only_available = onlyAvailable ? 1 : 0
  return query
}

// 依距離由近到遠；沒有距離的排最後（維持原順序）
export function sortByDistance(items) {
  return items
    .map((item, index) => ({ item, index }))
    .sort((a, b) => {
      const da = a.item.distance_km
      const db = b.item.distance_km
      const hasA = da !== undefined && da !== null
      const hasB = db !== undefined && db !== null
      if (hasA && hasB && da !== db) return da - db
      if (hasA !== hasB) return hasA ? -1 : 1
      return a.index - b.index
    })
    .map((x) => x.item)
}

// 商品現在是否可預訂：上架中、有庫存、取餐時段未結束（與後端 only_available 一致）
export function isListingAvailable(l, now = Date.now()) {
  return Boolean(l.is_active) && Number(l.quantity) > 0 && Date.parse(l.pickup_end) > now
}

// 把商品依店家分組，供地圖標記使用；portions 為該店（目前結果內）剩餘份數總和
export function groupByStore(listings, now = Date.now()) {
  const map = new Map()
  for (const l of listings) {
    let g = map.get(l.store.id)
    if (!g) {
      g = { store: l.store, listings: [], portions: 0, distance_km: l.distance_km }
      map.set(l.store.id, g)
    }
    g.listings.push(l)
    if (isListingAvailable(l, now)) g.portions += Number(l.quantity) || 0
  }
  return [...map.values()]
}

// 折扣幅度：回傳「折」數（例如 5 折）與省下百分比
export function discountInfo(original, discounted) {
  const o = Number(original)
  const d = Number(discounted)
  if (!(o > 0) || !(d >= 0) || d >= o) return { percentOff: 0, fold: 10, label: '' }
  const percentOff = Math.round((1 - d / o) * 100)
  if (percentOff <= 0) return { percentOff: 0, fold: 10, label: '' }
  const fold = Math.round((d / o) * 100) / 10
  return { percentOff, fold, label: `${fold} 折（省 ${percentOff}%）` }
}

// 可選數量 1 ~ min(5, 剩餘)
export function quantityOptions(remaining) {
  const max = Math.min(MAX_ORDER_QTY, Math.max(0, Math.floor(Number(remaining) || 0)))
  return Array.from({ length: max }, (_, i) => i + 1)
}

// 標記圖示上顯示的份數文字
export const markerLabel = (portions) => (portions > 99 ? '99+' : String(portions))

// 是否已被改動成非預設篩選（用於顯示「清除篩選」）
export function hasActiveFilters({ categories = [], minPrice = 0, maxPrice = PRICE_LIMIT, onlyAvailable = true } = {}) {
  return categories.length > 0 || Number(minPrice) > 0 || Number(maxPrice) < PRICE_LIMIT || !onlyAvailable
}
