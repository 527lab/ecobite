// API 錯誤：包含 HTTP 狀態、後端錯誤碼（snake_case）與繁體中文訊息
export class ApiError extends Error {
  constructor(status, code, message) {
    super(message)
    this.name = 'ApiError'
    this.status = status
    this.code = code
  }
}
