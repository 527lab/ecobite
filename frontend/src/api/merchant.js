import { get, post, put, patch, del } from './client.js'

export const getMyStore = () => get('/merchant/store')
export const updateMyStore = (payload) => put('/merchant/store', payload)
export const listMerchantListings = () => get('/merchant/listings')
export const createListing = (payload) => post('/merchant/listings', payload)
export const updateListing = (id, payload) => patch(`/merchant/listings/${id}`, payload)
export const deleteListing = (id) => del(`/merchant/listings/${id}`)
export const listMerchantOrders = (status) => get('/merchant/orders', { status })
export const verifyOrder = (verify_code) => post('/merchant/orders/verify', { verify_code })
export const completeOrder = (id) => post(`/merchant/orders/${id}/complete`)
