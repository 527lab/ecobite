// 商家後台的純函式：表單驗證（同後端規則）、取餐時間預設、日期轉換、核銷碼正規化

const pad = (n) => String(n).padStart(2, '0')

// Date → <input type="datetime-local"> 的值（本地時間）
export function toLocalInput(date) {
  const d = date instanceof Date ? date : new Date(date)
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}T${pad(d.getHours())}:${pad(d.getMinutes())}`
}

// datetime-local 的值 → ISO 8601 UTC 字串
export function localInputToIso(value) {
  const d = new Date(value)
  return Number.isNaN(d.getTime()) ? '' : d.toISOString()
}

// 預設取餐時段：今天打烊前（預設 21:00 打烊）。
// 開始 = 現在往後取整到 30 分鐘；若已接近／超過打烊，改為開始後 1 小時。
export function defaultPickupWindow(now = new Date(), closingHour = 21) {
  const start = new Date(now)
  start.setSeconds(0, 0)
  start.setMinutes(Math.ceil(start.getMinutes() / 30) * 30)
  const closing = new Date(now)
  closing.setHours(closingHour, 0, 0, 0)
  let end = closing
  if (closing.getTime() - start.getTime() < 30 * 60 * 1000) {
    end = new Date(start.getTime() + 60 * 60 * 1000)
  }
  return { start: toLocalInput(start), end: toLocalInput(end) }
}

export function emptyListingForm(now = new Date()) {
  const { start, end } = defaultPickupWindow(now)
  return {
    title: '',
    description: '',
    category: 'bakery',
    original_price: '',
    discount_price: '',
    quantity: 1,
    weight_kg: '',
    pickup_start: start,
    pickup_end: end,
  }
}

export function listingToForm(listing) {
  return {
    title: listing.title,
    description: listing.description || '',
    category: listing.category,
    original_price: listing.original_price,
    discount_price: listing.discount_price,
    quantity: listing.quantity,
    weight_kg: listing.weight_kg,
    pickup_start: toLocalInput(listing.pickup_start),
    pickup_end: toLocalInput(listing.pickup_end),
  }
}

const toNum = (v) => {
  if (v === null || v === undefined) return NaN
  if (typeof v === 'string' && !v.trim()) return NaN
  return Number(v)
}

// 回傳 { errors: {欄位: 訊息}, payload }；errors 為空物件才算通過
export function validateListingForm(form) {
  const errors = {}
  if (!String(form.title || '').trim()) errors.title = '請輸入商品名稱'
  if (!form.category) errors.category = '請選擇商品類別'

  const original = toNum(form.original_price)
  const discount = toNum(form.discount_price)
  if (!Number.isInteger(original) || original <= 0) errors.original_price = '原價須為大於 0 的整數'
  if (!Number.isInteger(discount) || discount <= 0) errors.discount_price = '折扣價須為大於 0 的整數'
  else if (!errors.original_price && discount >= original) errors.discount_price = '折扣價必須低於原價'

  const quantity = toNum(form.quantity)
  if (!Number.isInteger(quantity) || quantity < 0) errors.quantity = '數量須為不小於 0 的整數'

  const weight = toNum(form.weight_kg)
  const roundedWeight = Math.round(weight * 100) / 100
  if (!(Number.isFinite(weight) && roundedWeight > 0)) errors.weight_kg = '每份預估重量須大於 0 公斤'

  const start = form.pickup_start ? new Date(form.pickup_start).getTime() : NaN
  const end = form.pickup_end ? new Date(form.pickup_end).getTime() : NaN
  if (Number.isNaN(start)) errors.pickup_start = '請選擇取餐開始時間'
  if (Number.isNaN(end)) errors.pickup_end = '請選擇取餐結束時間'
  else if (!Number.isNaN(start) && end <= start) errors.pickup_end = '結束時間必須晚於開始時間'

  const payload = Object.keys(errors).length
    ? null
    : {
        title: String(form.title).trim(),
        description: String(form.description || '').trim(),
        category: form.category,
        original_price: original,
        discount_price: discount,
        quantity,
        weight_kg: roundedWeight,
        pickup_start: localInputToIso(form.pickup_start),
        pickup_end: localInputToIso(form.pickup_end),
      }
  return { errors, payload }
}

export function validateStoreForm(form) {
  const errors = {}
  if (!String(form.name || '').trim()) errors.name = '請輸入店名'
  if (!String(form.address || '').trim()) errors.address = '請輸入地址'
  const lat = toNum(form.lat)
  const lng = toNum(form.lng)
  if (!(lat >= -90 && lat <= 90)) errors.lat = '緯度須介於 -90 到 90'
  if (!(lng >= -180 && lng <= 180)) errors.lng = '經度須介於 -180 到 180'
  const phone = String(form.phone || '').trim()
  if (phone && !/^[0-9+\-()#\s]{6,20}$/.test(phone)) errors.phone = '電話格式不正確'
  const payload = Object.keys(errors).length
    ? null
    : { name: String(form.name).trim(), address: String(form.address).trim(), lat, lng, phone }
  return { errors, payload }
}

// 核銷碼：去除所有空白並轉大寫
export const normalizeVerifyCode = (raw) => String(raw || '').replace(/\s+/g, '').toUpperCase()

// 頁首摘要：待取餐筆數、上架中商品數、剩餘總份數
export function summarize(listings, reservedOrders, now = Date.now()) {
  // 口徑與商品卡片狀態一致：已下架、已售完、已過取餐時段者不計入剩餘份數
  const live = listings.filter((l) => listingStatus(l, now).key === 'on')
  return {
    pending: reservedOrders.length,
    activeListings: listings.filter((l) => l.is_active).length,
    remainingPortions: live.reduce((sum, l) => sum + l.quantity, 0),
  }
}

// 商品狀態：下架／售完／已過期／上架中
export function listingStatus(listing, now = Date.now()) {
  if (!listing.is_active) return { key: 'off', label: '已下架', classes: 'bg-stone-100 text-stone-600' }
  if (listing.quantity <= 0) return { key: 'soldout', label: '已售完', classes: 'bg-red-100 text-red-700' }
  if (Date.parse(listing.pickup_end) < now) return { key: 'expired', label: '已過取餐時段', classes: 'bg-amber-100 text-amber-800' }
  return { key: 'on', label: '上架中', classes: 'bg-brand-100 text-brand-800' }
}

export const BLINDBOX_HINT = '惜食盲盒：店家以優惠價打包當日剩餘餐點，內容依現場為準，顧客預訂時不指定品項。'
