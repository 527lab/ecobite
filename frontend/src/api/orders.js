import { get, post } from './client.js'

export const createOrder = (listing_id, quantity) => post('/orders', { listing_id, quantity })
export const listMyOrders = (status) => get('/orders/mine', { status })
export const cancelOrder = (id) => post(`/orders/${id}/cancel`)
export const getMyStats = () => get('/stats/me')
