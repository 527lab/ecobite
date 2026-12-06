<script setup>
import { onBeforeUnmount, onMounted, ref, watch } from 'vue'
import 'leaflet/dist/leaflet.css'

const props = defineProps({
  lat: { type: [Number, String], default: 24.2262 },
  lng: { type: [Number, String], default: 120.5801 },
})
const emit = defineEmits(['pick'])

const el = ref(null)
let map = null
let marker = null
let disposed = false

const valid = (lat, lng) => {
  if (lat === '' || lng === '' || lat === null || lng === null) return false
  const la = Number(lat)
  const ln = Number(lng)
  return Number.isFinite(la) && Number.isFinite(ln) && la >= -90 && la <= 90 && ln >= -180 && ln <= 180
}

// Leaflet 載入時會存取 window，改為掛載後才動態載入（避免 SSR／測試環境匯入失敗）
onMounted(async () => {
  const L = (await import('leaflet')).default
  if (disposed) return
  const center = valid(props.lat, props.lng) ? [Number(props.lat), Number(props.lng)] : [24.2262, 120.5801]
  map = L.map(el.value).setView(center, 16)
  L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
    maxZoom: 19,
    attribution: '© OpenStreetMap',
  }).addTo(map)
  // 使用圓點標記，避免打包後預設圖示路徑失效
  marker = L.circleMarker(center, { radius: 9, color: '#15803d', fillColor: '#16a34a', fillOpacity: 0.9 }).addTo(map)
  map.on('click', (e) => {
    const p = e.latlng.wrap() // 跨換日線的世界副本也正規化到 [-180, 180]
    emit('pick', { lat: Math.round(p.lat * 1e6) / 1e6, lng: Math.round(p.lng * 1e6) / 1e6 })
  })
})

watch(
  () => [props.lat, props.lng],
  ([lat, lng]) => {
    if (!map || !valid(lat, lng)) return
    const p = [Number(lat), Number(lng)]
    marker.setLatLng(p)
    if (!map.getBounds().contains(p)) map.panTo(p)
  },
)

onBeforeUnmount(() => {
  disposed = true
  map?.remove()
  map = null
})
</script>

<template>
  <div
    ref="el"
    class="z-0 h-56 w-full overflow-hidden rounded-lg border border-stone-300"
    role="application"
    aria-label="點擊地圖選擇店家位置"
  />
</template>
