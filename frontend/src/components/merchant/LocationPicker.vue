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

const valid = (lat, lng) => Number.isFinite(Number(lat)) && Number.isFinite(Number(lng)) && lat !== '' && lng !== ''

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
    emit('pick', { lat: Math.round(e.latlng.lat * 1e6) / 1e6, lng: Math.round(e.latlng.lng * 1e6) / 1e6 })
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
