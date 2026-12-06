import { ApiError } from './errors.js'

export const TOKEN_KEY = 'ecobite_token'
export const USE_MOCK = import.meta.env.VITE_USE_MOCK === '1'
// VITE_API_BASE：後端網址（不含 /api，例：https://ecobite-backend.onrender.com）。
// 未設定＝同源 /api（本機由 Vite proxy、Docker 由 nginx 轉發）。
const API_BASE = (import.meta.env.VITE_API_BASE || '').trim().replace(/\/+$/, '')
const BASE_URL = `${API_BASE}/api`

let unauthorizedHandler = null

// auth store 在啟動時註冊：收到 401 時自動登出
export function setUnauthorizedHandler(fn) {
  unauthorizedHandler = fn
}

export function getToken() {
  try {
    return localStorage.getItem(TOKEN_KEY)
  } catch {
    return null
  }
}

function buildQuery(query) {
  const params = new URLSearchParams()
  for (const [key, value] of Object.entries(query || {})) {
    if (value === undefined || value === null || value === '') continue
    if (Array.isArray(value)) {
      if (value.length) params.set(key, value.join(','))
    } else {
      params.set(key, String(value))
    }
  }
  const text = params.toString()
  return text ? `?${text}` : ''
}

async function realRequest(method, path, { query, body, token }) {
  const headers = { Accept: 'application/json' }
  if (body !== undefined) headers['Content-Type'] = 'application/json'
  if (token) headers.Authorization = `Bearer ${token}`
  let res
  try {
    res = await fetch(`${BASE_URL}${path}${buildQuery(query)}`, {
      method,
      headers,
      body: body !== undefined ? JSON.stringify(body) : undefined,
    })
  } catch {
    throw new ApiError(0, 'network_error', '無法連線到伺服器，請稍後再試')
  }
  if (res.status === 204) return null
  let data = null
  try {
    data = await res.json()
  } catch {
    // 非 JSON 回應
  }
  if (!res.ok) {
    const err = data && data.error
    throw new ApiError(
      res.status,
      (err && err.code) || 'unknown_error',
      (err && err.message) || `發生錯誤（${res.status}）`,
    )
  }
  return data
}

export async function request(method, path, options = {}) {
  const token = getToken()
  const opts = { ...options, token }
  try {
    if (USE_MOCK) {
      const { mockRequest } = await import('./mock.js')
      return await mockRequest(method, path, opts)
    }
    return await realRequest(method, path, opts)
  } catch (err) {
    if (err instanceof ApiError && err.status === 401 && token && unauthorizedHandler) {
      unauthorizedHandler()
    }
    throw err
  }
}

export const get = (path, query) => request('GET', path, { query })
export const post = (path, body) => request('POST', path, { body: body ?? {} })
export const put = (path, body) => request('PUT', path, { body })
export const patch = (path, body) => request('PATCH', path, { body })
export const del = (path) => request('DELETE', path)
