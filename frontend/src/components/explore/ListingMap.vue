<script setup>
import { onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { DEFAULT_LOCATION, markerLabel } from '../../composables/listingSearch.js'
import { formatPrice } from '../../utils/format.js'

const props = defineProps({
  groups: { type: Array, default: () => [] }, // groupByStore() 的結果
  userLocation: { type: Object, default: () => ({ ...DEFAULT_LOCATION }) },
  isFallback: { type: Boolean, default: true },
  activeStoreId: { type: Number, default: null },
})
const emit = defineEmits(['select-store', 'open-listing'])

const el = ref(null)
// Leaflet 於掛載時才動態載入（需要 window；也讓路由測試不必載入它）
let L = null
let map = null
let storeLayer = null
let userMarker = null
const markers = new Map() // storeId -> { marker, portions }
let resizeObserver = null

function storeIcon(portions, active) {
  const ring = active ? 'ring-4 ring-amber-300 scale-110' : ''
  const tone = portions > 0 ? 'bg-brand-600' : 'bg-stone-400'
  return L.divIcon({
    className: '',
    html: `<div class="flex h-9 w-9 items-center justify-center rounded-full border-2 border-white text-sm font-bold text-white shadow-lg ${tone} ${ring}" aria-label="剩餘 ${portions} 份">${markerLabel(portions)}</div>`,
    iconSize: [36, 36],
    iconAnchor: [18, 18],
    popupAnchor: [0, -18],
  })
}

function userIcon() {
  return L.divIcon({
    className: '',
    html: '<div class="h-4 w-4 rounded-full border-2 border-white bg-blue-600 shadow-lg ring-4 ring-blue-300/50"></div>',
    iconSize: [16, 16],
    iconAnchor: [8, 8],
  })
}

// 以 DOM API 組彈窗內容（店名等資料用 textContent，避免注入）
function buildPopup(group) {
  const root = document.createElement('div')
  root.className = 'min-w-44 text-sm'
  const name = document.createElement('p')
  name.className = 'font-bold text-stone-800'
  name.textContent = group.store.name
  root.appendChild(name)
  const sub = document.createElement('p')
  sub.className = 'mb-1 text-xs text-stone-500'
  sub.textContent = `剩餘 ${group.portions} 份`
  root.appendChild(sub)
  for (const l of group.listings.slice(0, 4)) {
    const a = document.createElement('a')
    a.href = `/listings/${l.id}`
    a.className = 'block py-0.5 text-brand-700 underline'
    a.textContent = `${l.title} ${formatPrice(l.discount_price)}・剩 ${l.quantity} 份`
    a.addEventListener('click', (e) => {
      e.preventDefault()
      emit('open-listing', l.id)
    })
    root.appendChild(a)
  }
  if (group.listings.length > 4) {
    const more = document.createElement('p')
    more.className = 'text-xs text-stone-500'
    more.textContent = `還有 ${group.listings.length - 4} 項商品`
    root.appendChild(more)
  }
  return root
}

function renderMarkers() {
  if (!map) return
  storeLayer.clearLayers()
  markers.clear()
  for (const g of props.groups) {
    const marker = L.marker([g.store.lat, g.store.lng], {
      icon: storeIcon(g.portions, g.store.id === props.activeStoreId),
      title: `${g.store.name}（剩餘 ${g.portions} 份）`,
      keyboard: true,
    })
    marker.bindPopup(() => buildPopup(g))
    marker.on('click', () => emit('select-store', g.store.id))
    marker.addTo(storeLayer)
    markers.set(g.store.id, { marker, portions: g.portions })
  }
}

// 只換圖示樣式（選取高亮）：保留標記實例，開啟中的彈窗才不會被關掉
function refreshActive() {
  for (const [storeId, m] of markers) {
    m.marker.setIcon(storeIcon(m.portions, storeId === props.activeStoreId))
  }
}

function renderUser() {
  if (!map) return
  const { lat, lng } = props.userLocation
  if (!userMarker) {
    userMarker = L.marker([lat, lng], { icon: userIcon(), interactive: true, zIndexOffset: -100 }).addTo(map)
  } else {
    userMarker.setLatLng([lat, lng])
  }
  userMarker.bindTooltip(props.isFallback ? '預設位置：靜宜大學' : '我的位置')
}

// 提供給父層：移到某間店並開啟彈窗
function focusStore(storeId) {
  const marker = markers.get(storeId)?.marker
  if (!map || !marker) return
  map.flyTo(marker.getLatLng(), Math.max(map.getZoom(), 16), { duration: 0.6 })
  marker.openPopup()
}

function recenter() {
  if (!map) return
  const { lat, lng } = props.userLocation
  map.flyTo([lat, lng], 15, { duration: 0.6 })
}

defineExpose({ focusStore, recenter })

onMounted(async () => {
  L = (await import('leaflet')).default
  await import('leaflet/dist/leaflet.css')
  if (!el.value) return // 載入期間已離開頁面
  map = L.map(el.value, { zoomControl: true }).setView([props.userLocation.lat, props.userLocation.lng], 15)
  L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
    maxZoom: 19,
    attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> 貢獻者',
  }).addTo(map)
  storeLayer = L.layerGroup().addTo(map)
  renderMarkers()
  renderUser()
  resizeObserver = new ResizeObserver(() => map && map.invalidateSize())
  resizeObserver.observe(el.value)
})

onBeforeUnmount(() => {
  if (resizeObserver) resizeObserver.disconnect()
  if (map) map.remove()
  map = null
})

watch(() => props.groups, renderMarkers)
watch(() => props.activeStoreId, refreshActive)
watch(() => [props.userLocation.lat, props.userLocation.lng, props.isFallback], () => {
  renderUser()
  recenter()
})
</script>

<template>
  <div
    ref="el"
    class="h-full w-full"
    role="application"
    aria-label="附近店家地圖"
  />
</template>
