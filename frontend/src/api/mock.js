// 記憶體內假後端：行為對齊 docs/API.md，供 VITE_USE_MOCK=1 時使用。
// 所有資料皆為合成假資料（假店家、假帳號）。重新整理頁面會重置資料。
import { ApiError } from './errors.js'
import { dealStatus } from '../utils/chainDeals.js'

export const CO2E_PER_KG = 2.7
const DEMO_PASSWORD = 'demo1234'
const CODE_ALPHABET = 'ABCDEFGHJKLMNPQRSTUVWXYZ23456789'
const HOUR = 3600 * 1000
const DAY = 24 * HOUR

const CATEGORIES = [
  { key: 'bakery', label: '麵包烘焙' },
  { key: 'bento', label: '便當正餐' },
  { key: 'drink', label: '飲品' },
  { key: 'snack', label: '點心小食' },
  { key: 'blindbox', label: '惜食盲盒' },
]

let db = null

const round2 = (n) => Math.round(n * 100) / 100
const iso = (ms) => new Date(ms).toISOString().replace(/\.\d{3}Z$/, 'Z')
const taipeiDate = (ms) => new Date(ms + 8 * HOUR).toISOString().slice(0, 10)

function fail(status, code, message) {
  throw new ApiError(status, code, message)
}

function makeRng(seed) {
  let s = seed
  return () => {
    s = (s * 1664525 + 1013904223) % 4294967296
    return s / 4294967296
  }
}

function genCode(rng = Math.random) {
  for (;;) {
    let code = ''
    for (let i = 0; i < 8; i++) code += CODE_ALPHABET[Math.floor(rng() * CODE_ALPHABET.length)]
    if (!db.orders.some((o) => o.verify_code === code)) return code
  }
}

function seed() {
  const now = Date.now()
  const rng = makeRng(527)
  const state = { nextId: { user: 1, store: 1, listing: 1, order: 1 }, users: [], stores: [], listings: [], orders: [] }
  db = state

  const addUser = (email, role, display_name) => {
    const user = { id: state.nextId.user++, email, password: DEMO_PASSWORD, role, display_name, total_co2_saved: 0 }
    state.users.push(user)
    return user
  }
  const addStore = (owner, name, address, lat, lng, phone) => {
    const store = { id: state.nextId.store++, owner_id: owner.id, name, address, lat, lng, phone }
    state.stores.push(store)
    return store
  }

  const c1 = addUser('consumer@example.com', 'consumer', '小明')
  const c2 = addUser('consumer2@example.com', 'consumer', '小華')
  const c3 = addUser('consumer3@example.com', 'consumer', '小美')
  const stores = [
    ['merchant@example.com', '晨光麵包坊', '台中市沙鹿區臺灣大道七段 100 號', 24.2262, 120.5801, '04-2600-0001'],
    ['merchant2@example.com', '阿財便當', '台中市沙鹿區沙田路 12 號', 24.2289, 120.5762, '04-2600-0002'],
    ['merchant3@example.com', '青草茶舖', '台中市沙鹿區中棲路 45 號', 24.2231, 120.5835, '04-2600-0003'],
    ['merchant4@example.com', '甜心點心屋', '台中市沙鹿區光華路 8 號', 24.2305, 120.5841, '04-2600-0004'],
    ['merchant5@example.com', '小林食堂', '台中市沙鹿區北勢東路 33 號', 24.2214, 120.5772, '04-2600-0005'],
    ['merchant6@example.com', '麥穗烘焙', '台中市沙鹿區鎮南路 66 號', 24.2338, 120.5798, '04-2600-0006'],
  ].map(([email, name, address, lat, lng, phone]) => {
    const owner = addUser(email, 'merchant', `${name}店長`)
    return addStore(owner, name, address, lat, lng, phone)
  })

  // [店索引, 標題, 類別, 原價, 折扣價, 數量, 重量kg, 開始(小時偏移), 結束(小時偏移), 啟用, 說明]
  const items = [
    [0, '當日鮮奶吐司', 'bakery', 80, 40, 3, 0.4, -1, 3, true, '今天現烤的鮮奶吐司，晚間打烊前取餐。'],
    [0, '麵包惜食盲盒', 'blindbox', 200, 80, 4, 0.8, 1, 4, true, '店長隨機搭配 3~4 款當日麵包。'],
    [1, '紅燒排骨便當', 'bento', 110, 60, 5, 0.6, 0, 4, true, '附三樣配菜與白飯。'],
    [1, '素食養生便當', 'bento', 100, 55, 0, 0.55, 0, 4, true, '已被搶光！'],
    [2, '無糖綠茶（大杯）', 'drink', 40, 20, 8, 0.7, -1, 5, true, '現泡無糖綠茶，請自備杯更優惠。'],
    [2, '珍珠奶茶', 'drink', 65, 35, 2, 0.6, 1, 3, true, '打烊前取餐，冰塊另計。'],
    [3, '草莓千層蛋糕', 'snack', 120, 60, 2, 0.25, 0, 2, true, '外觀略有碰損，口味不受影響。'],
    [3, '點心惜食盲盒', 'blindbox', 180, 70, 3, 0.5, 1, 4, true, '隨機組合的甜點與小點心。'],
    [4, '日式炸雞丼', 'bento', 120, 65, 4, 0.55, 0, 3, true, '附味噌湯。'],
    [4, '滷肉飯套餐', 'bento', 90, 50, 6, 0.5, 1, 4, true, '附燙青菜與滷蛋。'],
    [5, '法式可頌（3 入）', 'bakery', 105, 50, 5, 0.3, 0, 3, true, '奶油香氣十足，建議當天食用。'],
    [5, '全麥吐司（已下架）', 'bakery', 70, 35, 3, 0.4, 0, 3, false, '店家暫時下架。'],
  ]
  items.forEach(([s, title, category, op, dp, quantity, weight_kg, a, b, is_active, description]) => {
    state.listings.push({
      id: state.nextId.listing++, store_id: stores[s].id, title, description, category,
      original_price: op, discount_price: dp, quantity, weight_kg,
      pickup_start: iso(now + a * HOUR), pickup_end: iso(now + b * HOUR), is_active,
    })
  })

  // 近 8 日的歷史已完成訂單，讓儀表板趨勢有資料
  const consumers = [c1, c2, c3]
  const buyable = state.listings.filter((l) => l.is_active)
  for (let day = 7; day >= 1; day--) {
    const count = 2 + Math.floor(rng() * 4)
    for (let k = 0; k < count; k++) {
      const listing = buyable[Math.floor(rng() * buyable.length)]
      const user = consumers[Math.floor(rng() * consumers.length)]
      const quantity = 1 + Math.floor(rng() * 2)
      const created = now - day * DAY + (10 + k) * HOUR / 2
      const order = {
        id: state.nextId.order++, user_id: user.id, listing_id: listing.id, status: 'completed', quantity,
        verify_code: genCode(rng), created_at: iso(created), completed_at: iso(created + HOUR),
        unit_price: listing.discount_price, unit_original_price: listing.original_price, unit_weight_kg: listing.weight_kg,
      }
      state.orders.push(order)
      user.total_co2_saved = round2(user.total_co2_saved + quantity * listing.weight_kg * CO2E_PER_KG)
    }
  }
}

export function resetMock() {
  seed()
}

// ---------- 輔助 ----------
const publicUser = (u) => ({
  id: u.id, email: u.email, role: u.role, display_name: u.display_name, total_co2_saved: round2(u.total_co2_saved),
})
const publicStore = (s) => ({ id: s.id, name: s.name, address: s.address, lat: s.lat, lng: s.lng, phone: s.phone || null })
const storeOf = (id) => db.stores.find((s) => s.id === id)
const storeOfUser = (u) => db.stores.find((s) => s.owner_id === u.id)

function haversineKm(lat1, lng1, lat2, lng2) {
  const rad = Math.PI / 180
  const dLat = (lat2 - lat1) * rad
  const dLng = (lng2 - lng1) * rad
  const a = Math.sin(dLat / 2) ** 2 + Math.cos(lat1 * rad) * Math.cos(lat2 * rad) * Math.sin(dLng / 2) ** 2
  return 6371 * 2 * Math.asin(Math.sqrt(a))
}

function publicListing(l, origin) {
  const store = storeOf(l.store_id)
  const out = {
    id: l.id, title: l.title, description: l.description, category: l.category,
    original_price: l.original_price, discount_price: l.discount_price, quantity: l.quantity, weight_kg: l.weight_kg,
    pickup_start: l.pickup_start, pickup_end: l.pickup_end, is_active: l.is_active, store: publicStore(store),
  }
  if (origin) out.distance_km = round2(haversineKm(origin.lat, origin.lng, store.lat, store.lng))
  return out
}

function publicOrder(o, withUser = false) {
  const l = db.listings.find((x) => x.id === o.listing_id)
  const out = {
    id: o.id, status: o.status, quantity: o.quantity, verify_code: o.verify_code,
    created_at: o.created_at, completed_at: o.completed_at || null,
    unit_price: o.unit_price, unit_original_price: o.unit_original_price, unit_weight_kg: o.unit_weight_kg,
    listing: { id: l.id, title: l.title, category: l.category, store: publicStore(storeOf(l.store_id)) },
  }
  if (withUser) {
    const u = db.users.find((x) => x.id === o.user_id)
    out.user = { id: u.id, display_name: u.display_name }
  }
  return out
}

function requireUser(token, role) {
  const m = /^mock\.(\d+)$/.exec(token || '')
  const user = m && db.users.find((u) => u.id === Number(m[1]))
  if (!user) fail(401, 'unauthorized', '請先登入')
  if (role && user.role !== role) fail(403, 'forbidden', '沒有權限執行此操作')
  return user
}

function optionalUser(token) {
  const m = /^mock\.(\d+)$/.exec(token || '')
  return (m && db.users.find((u) => u.id === Number(m[1]))) || null
}

const num = (v) => (v === undefined || v === null || v === '' ? NaN : Number(v))
const isInt = (v) => Number.isInteger(v)

function toTokenResponse(user, extra) {
  return { token: `mock.${user.id}`, user: publicUser(user), ...extra }
}

// ---------- 統計 ----------
function completedOrders() {
  return db.orders.filter((o) => o.status === 'completed')
}
const weightOf = (o) => o.quantity * o.unit_weight_kg

function sumStats(orders) {
  const weight = orders.reduce((s, o) => s + weightOf(o), 0)
  return {
    meals: orders.reduce((s, o) => s + o.quantity, 0),
    weight_kg: round2(weight),
    saved_ntd: orders.reduce((s, o) => s + o.quantity * (o.unit_original_price - o.unit_price), 0),
    co2e_kg: round2(weight * CO2E_PER_KG),
  }
}

// ---------- 商品驗證 ----------
function validateListingFields(body, { partial }) {
  const out = {}
  const need = (key) => !partial || body[key] !== undefined
  if (need('title')) {
    if (typeof body.title !== 'string' || !body.title.trim()) fail(400, 'validation_error', '請輸入商品名稱')
    out.title = body.title.trim()
  }
  if (body.description !== undefined) out.description = String(body.description)
  if (need('category')) {
    if (!CATEGORIES.some((c) => c.key === body.category)) fail(400, 'validation_error', '請選擇正確的商品類別')
    out.category = body.category
  }
  for (const key of ['original_price', 'discount_price']) {
    if (need(key)) {
      const v = num(body[key])
      if (!isInt(v) || v <= 0) fail(400, 'validation_error', '價格必須為大於 0 的整數')
      out[key] = v
    }
  }
  if (need('quantity')) {
    const v = num(body.quantity)
    if (!isInt(v) || v < 0) fail(400, 'validation_error', '數量必須為不小於 0 的整數')
    out.quantity = v
  }
  if (need('weight_kg')) {
    const v = num(body.weight_kg)
    if (!(v > 0)) fail(400, 'validation_error', '每份重量必須大於 0')
    out.weight_kg = round2(v)
  }
  for (const key of ['pickup_start', 'pickup_end']) {
    if (need(key)) {
      if (Number.isNaN(Date.parse(body[key]))) fail(400, 'validation_error', '取餐時間格式錯誤')
      out[key] = body[key]
    }
  }
  if (body.is_active !== undefined) out.is_active = Boolean(body.is_active)
  return out
}

function checkListingRules(l) {
  if (!(l.discount_price > 0 && l.discount_price < l.original_price)) {
    fail(400, 'validation_error', '優惠價必須大於 0 且低於原價')
  }
  if (!(Date.parse(l.pickup_end) > Date.parse(l.pickup_start))) {
    fail(400, 'validation_error', '取餐結束時間必須晚於開始時間')
  }
}

function completeOrderInternal(order) {
  if (order.status !== 'reserved') fail(409, 'conflict', '此訂單已完成或已取消')
  order.status = 'completed'
  order.completed_at = iso(Date.now())
  const user = db.users.find((u) => u.id === order.user_id)
  user.total_co2_saved = round2(user.total_co2_saved + weightOf(order) * CO2E_PER_KG)
  return order
}

// ---------- 路由表 ----------
const created = (data) => ({ $created: data })
let delayMs = 120
export const setMockDelay = (ms) => { delayMs = ms }

const routes = []
const route = (method, pattern, handler) => {
  const regex = new RegExp(`^${pattern.replace(/:(\w+)/g, '(?<$1>[^/]+)')}$`)
  routes.push({ method, regex, handler })
}

route('GET', '/health', () => ({ status: 'ok' }))

route('POST', '/auth/register', ({ body }) => {
  const { email, password, role, display_name, store } = body || {}
  if (typeof email !== 'string' || !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) fail(400, 'validation_error', '請輸入正確的 Email')
  if (typeof password !== 'string' || password.length < 8) fail(400, 'validation_error', '密碼至少需要 8 個字元')
  if (role !== 'consumer' && role !== 'merchant') fail(400, 'validation_error', '角色必須為消費者或商家')
  if (role === 'merchant') {
    const lat = num(store && store.lat)
    const lng = num(store && store.lng)
    if (!store || !String(store.name || '').trim() || !String(store.address || '').trim() || Number.isNaN(lat) || Number.isNaN(lng)) {
      fail(400, 'validation_error', '商家註冊需填寫店名、地址與座標')
    }
  }
  if (db.users.some((u) => u.email.toLowerCase() === email.toLowerCase())) fail(409, 'conflict', '此 Email 已被註冊')
  const user = {
    id: db.nextId.user++, email, password, role,
    display_name: (display_name || '').trim() || email.split('@')[0], total_co2_saved: 0,
  }
  db.users.push(user)
  if (role === 'merchant') {
    db.stores.push({
      id: db.nextId.store++, owner_id: user.id, name: store.name.trim(), address: store.address.trim(),
      lat: Number(store.lat), lng: Number(store.lng), phone: store.phone || null,
    })
  }
  return created(toTokenResponse(user))
})

route('POST', '/auth/login', ({ body }) => {
  const { email, password } = body || {}
  const user = db.users.find((u) => u.email.toLowerCase() === String(email || '').toLowerCase())
  if (!user || user.password !== password) fail(401, 'unauthorized', 'Email 或密碼錯誤')
  return toTokenResponse(user)
})

route('GET', '/auth/me', ({ token }) => {
  const user = requireUser(token)
  const store = user.role === 'merchant' ? storeOfUser(user) : null
  return store ? { user: publicUser(user), store: publicStore(store) } : { user: publicUser(user) }
})

route('GET', '/listings', ({ query }) => {
  const lat = num(query.lat)
  const lng = num(query.lng)
  const origin = !Number.isNaN(lat) && !Number.isNaN(lng) ? { lat, lng } : null
  const cats = query.category ? [].concat(query.category).flatMap((c) => String(c).split(',')).filter(Boolean) : []
  const minP = num(query.min_price)
  const maxP = num(query.max_price)
  const radius = num(query.radius_km)
  const onlyAvailable = String(query.only_available ?? '1') !== '0'
  const now = Date.now()
  let items = db.listings.map((l) => publicListing(l, origin))
  items = items.filter((l) => {
    if (onlyAvailable && !(l.is_active && l.quantity > 0 && Date.parse(l.pickup_end) > now)) return false
    if (!onlyAvailable && !l.is_active) return false
    if (cats.length && !cats.includes(l.category)) return false
    if (!Number.isNaN(minP) && l.discount_price < minP) return false
    if (!Number.isNaN(maxP) && l.discount_price > maxP) return false
    if (origin && !Number.isNaN(radius) && l.distance_km > radius) return false
    return true
  })
  if (query.sort === 'price') items.sort((a, b) => a.discount_price - b.discount_price)
  else if (origin) items.sort((a, b) => a.distance_km - b.distance_km)
  else items.sort((a, b) => Date.parse(a.pickup_end) - Date.parse(b.pickup_end))
  const limit = Math.min(Math.max(Number(query.limit) || 50, 1), 100)
  return { items: items.slice(0, limit), total: items.length }
})

route('GET', '/listings/:id', ({ params, token }) => {
  const l = db.listings.find((x) => x.id === Number(params.id))
  if (!l) fail(404, 'not_found', '找不到此商品')
  if (!l.is_active) {
    const user = optionalUser(token)
    const own = user && user.role === 'merchant' && storeOfUser(user)?.id === l.store_id
    if (!own) fail(404, 'not_found', '找不到此商品')
  }
  return publicListing(l)
})

route('GET', '/stores', () => {
  const now = Date.now()
  return {
    items: db.stores.map((s) => {
      const open = db.listings.filter((l) => l.store_id === s.id && l.is_active && l.quantity > 0 && Date.parse(l.pickup_end) > now)
      return { ...publicStore(s), available_portions: open.reduce((n, l) => n + l.quantity, 0), listing_count: open.length }
    }),
  }
})

route('GET', '/categories', () => ({ items: CATEGORIES.map((c) => ({ ...c })) }))

// 連鎖超商：Mock 只放幾間示範門市（正式資料見後端 app/data/chain_stores.json）
const MOCK_CHAINS = {
  seven: { key: 'seven', name: '7-ELEVEN', program: 'i珍食', app: { name: 'OPEN POINT App', hint: '開啟 OPEN POINT App → i珍食，查看各門市即時品項與份數', path: '點「i珍食」查即時品項與份數', url: 'https://www.openpoint.com.tw/' }, windows: [
    { start: '10:00', end: '17:00', discount: '65折' },
    { start: '19:00', end: '20:00', discount: '8折' },
    { start: '20:00', end: '03:00', discount: '65折' },
  ] },
  family: { key: 'family', name: '全家', program: '友善食光', app: { name: '全家 App', hint: '開啟全家 App → 地圖趣 → 友善食光，查看各門市即時品項與份數', path: '點「地圖趣 → 友善食光」查即時品項與份數', url: 'https://www.family.com.tw/Marketing/zh/' }, windows: [{ start: '10:00', end: '24:00', discount: '7折' }] },
}
const MOCK_CHAIN_STORES = [
  { id: 'seven-mock-1', chain: 'seven', branch: '靜宜門市', address: '臺中市沙鹿區鎮南路二段293號', lat: 24.224789, lng: 120.568392 },
  { id: 'family-mock-1', chain: 'family', branch: '沙鹿英才店', address: '臺中市沙鹿區北勢東路530號', lat: 24.22666, lng: 120.575478 },
]
route('GET', '/chain-stores', ({ query }) => {
  const lat = query.lat === undefined ? null : Number(query.lat)
  const lng = query.lng === undefined ? null : Number(query.lng)
  const items = MOCK_CHAIN_STORES.map((s) => {
    const c = MOCK_CHAINS[s.chain]
    const distance_km = lat === null ? null : round2(haversineKm(lat, lng, s.lat, s.lng))
    return { id: s.id, chain: s.chain, chain_name: c.name, program: c.program, name: `${c.name} ${s.branch}`, address: s.address, lat: s.lat, lng: s.lng, distance_km, deal: dealStatus(c.windows), app: c.app, map_url: `https://www.google.com/maps/search/?api=1&query=${s.lat},${s.lng}` }
  })
  return { items, chains: Object.values(MOCK_CHAINS), attribution: '門市位置 © OpenStreetMap 貢獻者（ODbL）', note: 'Mock 示範資料' }
})

route('POST', '/orders', ({ token, body }) => {
  const user = requireUser(token, 'consumer')
  const listingId = num(body && body.listing_id)
  const quantity = num(body && body.quantity)
  if (!isInt(quantity) || quantity < 1 || quantity > 5) fail(400, 'validation_error', '數量必須介於 1 到 5')
  const l = db.listings.find((x) => x.id === listingId)
  if (!l) fail(404, 'not_found', '找不到此商品')
  if (!l.is_active || l.quantity < quantity || Date.parse(l.pickup_end) <= Date.now()) {
    fail(409, 'sold_out', '商品已售完、庫存不足或已過取餐時段')
  }
  l.quantity -= quantity
  const order = {
    id: db.nextId.order++, user_id: user.id, listing_id: l.id, status: 'reserved', quantity,
    verify_code: genCode(), created_at: iso(Date.now()), completed_at: null,
    unit_price: l.discount_price, unit_original_price: l.original_price, unit_weight_kg: l.weight_kg,
  }
  db.orders.push(order)
  return created(publicOrder(order))
})

route('GET', '/orders/mine', ({ token, query }) => {
  const user = requireUser(token, 'consumer')
  const items = db.orders
    .filter((o) => o.user_id === user.id && (!query.status || o.status === query.status))
    .sort((a, b) => b.id - a.id)
    .map((o) => publicOrder(o))
  return { items }
})

route('POST', '/orders/:id/cancel', ({ token, params }) => {
  const user = requireUser(token, 'consumer')
  const order = db.orders.find((o) => o.id === Number(params.id) && o.user_id === user.id)
  if (!order) fail(404, 'not_found', '找不到此訂單')
  if (order.status !== 'reserved') fail(409, 'conflict', '只有待取餐的訂單可以取消')
  order.status = 'cancelled'
  db.listings.find((l) => l.id === order.listing_id).quantity += order.quantity
  return publicOrder(order)
})

route('GET', '/stats/me', ({ token }) => {
  const user = requireUser(token, 'consumer')
  const mine = db.orders.filter((o) => o.user_id === user.id)
  const done = mine.filter((o) => o.status === 'completed')
  const { meals, weight_kg, saved_ntd, co2e_kg } = sumStats(done)
  return {
    meals, weight_kg, saved_ntd, co2e_kg,
    orders_completed: done.length, orders_reserved: mine.filter((o) => o.status === 'reserved').length,
  }
})

// 商家
const myStore = (token) => {
  const user = requireUser(token, 'merchant')
  return storeOfUser(user)
}

route('GET', '/merchant/store', ({ token }) => publicStore(myStore(token)))

route('PUT', '/merchant/store', ({ token, body }) => {
  const store = myStore(token)
  const next = { ...store }
  for (const key of ['name', 'address', 'phone']) if (body[key] !== undefined) next[key] = String(body[key]).trim()
  for (const key of ['lat', 'lng']) {
    if (body[key] !== undefined) {
      const v = num(body[key])
      if (Number.isNaN(v)) fail(400, 'validation_error', '座標格式錯誤')
      next[key] = v
    }
  }
  if (!next.name || !next.address) fail(400, 'validation_error', '店名與地址不可為空')
  Object.assign(store, next)
  return publicStore(store)
})

route('GET', '/merchant/listings', ({ token }) => {
  const store = myStore(token)
  return { items: db.listings.filter((l) => l.store_id === store.id).map((l) => publicListing(l)) }
})

route('POST', '/merchant/listings', ({ token, body }) => {
  const store = myStore(token)
  const fields = validateListingFields(body || {}, { partial: false })
  const listing = { id: db.nextId.listing++, store_id: store.id, description: '', is_active: true, ...fields }
  checkListingRules(listing)
  db.listings.push(listing)
  return created(publicListing(listing))
})

const ownListing = (store, id) => {
  const l = db.listings.find((x) => x.id === Number(id) && x.store_id === store.id)
  if (!l) fail(404, 'not_found', '找不到此商品')
  return l
}

route('PATCH', '/merchant/listings/:id', ({ token, params, body }) => {
  const store = myStore(token)
  const l = ownListing(store, params.id)
  const next = { ...l, ...validateListingFields(body || {}, { partial: true }) }
  checkListingRules(next)
  Object.assign(l, next)
  return publicListing(l)
})

route('DELETE', '/merchant/listings/:id', ({ token, params }) => {
  const store = myStore(token)
  ownListing(store, params.id).is_active = false
  return null
})

route('GET', '/merchant/orders', ({ token, query }) => {
  const store = myStore(token)
  const status = query.status || 'reserved'
  const ids = new Set(db.listings.filter((l) => l.store_id === store.id).map((l) => l.id))
  const items = db.orders
    .filter((o) => ids.has(o.listing_id) && o.status === status)
    .sort((a, b) => Date.parse(a.created_at) - Date.parse(b.created_at) || a.id - b.id)
    .map((o) => publicOrder(o, true))
  return { items }
})

route('POST', '/merchant/orders/verify', ({ token, body }) => {
  const store = myStore(token)
  const code = String((body && body.verify_code) || '').replace(/\s+/g, '').toUpperCase()
  const order = db.orders.find((o) => o.verify_code === code)
  const listing = order && db.listings.find((l) => l.id === order.listing_id)
  if (!order || listing.store_id !== store.id) fail(404, 'not_found', '查無此核銷碼')
  return publicOrder(completeOrderInternal(order), true)
})

route('POST', '/merchant/orders/:id/complete', ({ token, params }) => {
  const store = myStore(token)
  const order = db.orders.find((o) => o.id === Number(params.id))
  const listing = order && db.listings.find((l) => l.id === order.listing_id)
  if (!order || listing.store_id !== store.id) fail(404, 'not_found', '找不到此訂單')
  return publicOrder(completeOrderInternal(order), true)
})

// 公開統計
route('GET', '/stats/overview', () => ({
  ...sumStats(completedOrders()),
  stores: db.stores.length,
  factor: {
    co2e_per_kg: CO2E_PER_KG,
    source: 'Too Good To Go 官方公布的影響力計算',
    source_url: 'https://www.toogoodtogo.com/en-us/about-us/our-impact-calculation',
    assumption: '1 餐約 1 kg 食物；採國外 2024 年生命週期評估，假設台灣情境相近',
  },
}))

route('GET', '/stats/trend', ({ query }) => {
  const days = Math.min(Math.max(Math.floor(Number(query.days)) || 7, 1), 90)
  const now = Date.now()
  const items = []
  for (let i = days - 1; i >= 0; i--) {
    const date = taipeiDate(now - i * DAY)
    const orders = completedOrders().filter((o) => taipeiDate(Date.parse(o.completed_at)) === date)
    const { meals, weight_kg, co2e_kg } = sumStats(orders)
    items.push({ date, meals, weight_kg, co2e_kg })
  }
  return { items }
})

route('GET', '/stats/stores-ranking', ({ query }) => {
  const limit = Math.min(Math.max(Math.floor(Number(query.limit)) || 10, 1), 100)
  const items = db.stores
    .map((s) => {
      const ids = new Set(db.listings.filter((l) => l.store_id === s.id).map((l) => l.id))
      const { meals, weight_kg, co2e_kg } = sumStats(completedOrders().filter((o) => ids.has(o.listing_id)))
      return { store: { id: s.id, name: s.name }, meals, weight_kg, co2e_kg }
    })
    .filter((r) => r.meals > 0)
    .sort((a, b) => b.meals - a.meals)
    .slice(0, limit)
  return { items }
})

// ---------- 進入點 ----------
export async function mockRequest(method, path, { query = {}, body, token } = {}) {
  if (!db) seed()
  if (delayMs > 0) await new Promise((r) => setTimeout(r, delayMs)) // 模擬網路延遲
  const found = routes
    .map((r) => ({ r, m: r.regex.exec(path) }))
    .find(({ r, m }) => m && r.method === method)
  if (!found) fail(404, 'not_found', '找不到此 API')
  const result = found.r.handler({ query, body, token, params: found.m.groups || {} })
  // 以 deep clone 回傳，避免呼叫端改到「後端」資料
  const data = result && result.$created !== undefined ? result.$created : result
  return data === null || data === undefined ? null : JSON.parse(JSON.stringify(data))
}
