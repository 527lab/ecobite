import { describe, expect, it } from 'vitest'
import { safeRedirect } from './redirect.js'

describe('safeRedirect', () => {
  it('只接受站內路徑', () => {
    expect(safeRedirect('/orders')).toBe('/orders')
    expect(safeRedirect('//evil.com')).toBe('/')
    expect(safeRedirect('https://evil.com', '/x')).toBe('/x')
    expect(safeRedirect(undefined)).toBe('/')
  })
})
