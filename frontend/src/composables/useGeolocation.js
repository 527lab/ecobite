import { ref } from 'vue'
import { DEFAULT_LOCATION } from './listingSearch.js'

// 取得使用者位置；被拒絕、逾時或不支援時退回靜宜大學並設定提示訊息
export function useGeolocation() {
  const location = ref({ ...DEFAULT_LOCATION })
  const isFallback = ref(true) // true = 目前使用預設位置（靜宜大學）
  const locating = ref(false)
  const notice = ref('')

  function useFallback(message) {
    location.value = { ...DEFAULT_LOCATION }
    isFallback.value = true
    notice.value = message
  }

  function locate() {
    if (typeof navigator === 'undefined' || !navigator.geolocation) {
      useFallback('此瀏覽器不支援定位，已改用靜宜大學作為中心位置')
      return Promise.resolve(location.value)
    }
    locating.value = true
    return new Promise((resolve) => {
      navigator.geolocation.getCurrentPosition(
        (pos) => {
          location.value = { lat: pos.coords.latitude, lng: pos.coords.longitude }
          isFallback.value = false
          notice.value = ''
          locating.value = false
          resolve(location.value)
        },
        (err) => {
          useFallback(
            err && err.code === 1
              ? '尚未允許定位權限，已改用靜宜大學作為中心位置'
              : '無法取得您的位置，已改用靜宜大學作為中心位置',
          )
          locating.value = false
          resolve(location.value)
        },
        { enableHighAccuracy: false, timeout: 8000, maximumAge: 60000 },
      )
    })
  }

  return { location, isFallback, locating, notice, locate }
}
