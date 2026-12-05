// 只允許站內相對路徑，避免 open redirect
export function safeRedirect(value, fallback = '/') {
  const v = Array.isArray(value) ? value[0] : value
  if (typeof v === 'string' && v.startsWith('/') && !v.startsWith('//') && !v.includes('\\')) return v
  return fallback
}
