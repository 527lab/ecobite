import { onBeforeUnmount, ref, watch } from 'vue'

export const prefersReducedMotion = () =>
  typeof window !== 'undefined' &&
  typeof window.matchMedia === 'function' &&
  window.matchMedia('(prefers-reduced-motion: reduce)').matches

// 數字計數動畫；偏好減少動態時直接顯示結果
export function useCountUp(target, { duration = 900, decimals = 0 } = {}) {
  const display = ref(0)
  let frame = null

  const stop = () => {
    if (frame !== null && typeof cancelAnimationFrame === 'function') cancelAnimationFrame(frame)
    frame = null
  }

  const snap = (v) => Number(v.toFixed(decimals))

  watch(
    target,
    (to) => {
      stop()
      const end = Number(to) || 0
      if (prefersReducedMotion() || typeof requestAnimationFrame !== 'function') {
        display.value = snap(end)
        return
      }
      const start = display.value
      const t0 = performance.now()
      const step = (now) => {
        const p = Math.min((now - t0) / duration, 1)
        const eased = 1 - (1 - p) ** 3
        display.value = snap(start + (end - start) * eased)
        frame = p < 1 ? requestAnimationFrame(step) : null
      }
      frame = requestAnimationFrame(step)
    },
    { immediate: true },
  )

  onBeforeUnmount(stop)
  return display
}
