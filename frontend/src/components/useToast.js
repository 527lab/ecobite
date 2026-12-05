import { reactive } from 'vue'

const toasts = reactive([])
let nextId = 1

function remove(id) {
  const i = toasts.findIndex((t) => t.id === id)
  if (i >= 0) toasts.splice(i, 1)
}

function push(type, message, duration = 3500) {
  const id = nextId++
  toasts.push({ id, type, message })
  if (duration > 0) setTimeout(() => remove(id), duration)
  return id
}

export function useToast() {
  return {
    toasts,
    remove,
    show: (message, type = 'info', duration) => push(type, message, duration),
    success: (message, duration) => push('success', message, duration),
    error: (message, duration) => push('error', message, duration),
    info: (message, duration) => push('info', message, duration),
  }
}
