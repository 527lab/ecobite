<script setup>
import { onBeforeUnmount, onMounted, ref, watch } from 'vue'

const props = defineProps({
  lat: { type: Number, required: true },
  lng: { type: Number, required: true },
  name: { type: String, default: '' },
})

const el = ref(null)
let L = null
let map = null
let marker = null

const pin = () => L.divIcon({
  className: '',
  html: '<div class="flex h-8 w-8 items-center justify-center rounded-full border-2 border-white bg-brand-600 text-base shadow-lg">🏪</div>',
  iconSize: [32, 32],
  iconAnchor: [16, 16],
})

onMounted(async () => {
  L = (await import('leaflet')).default
  await import('leaflet/dist/leaflet.css')
  if (!el.value) return
  map = L.map(el.value, { scrollWheelZoom: false }).setView([props.lat, props.lng], 16)
  L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
    maxZoom: 19,
    attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> 貢獻者',
  }).addTo(map)
  marker = L.marker([props.lat, props.lng], { icon: pin(), title: props.name }).addTo(map)
})

watch(() => [props.lat, props.lng], ([lat, lng]) => {
  if (!map) return
  marker.setLatLng([lat, lng])
  map.setView([lat, lng], 16)
})

onBeforeUnmount(() => {
  if (map) map.remove()
  map = null
})
</script>

<template>
  <div
    ref="el"
    class="h-48 w-full overflow-hidden rounded-lg"
    role="application"
    :aria-label="`${name}的位置`"
  />
</template>
