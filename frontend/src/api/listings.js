import { get } from './client.js'

// query: lat, lng, category(陣列或字串), min_price, max_price, only_available, radius_km, sort, limit
export const listListings = (query) => get('/listings', query)
export const getListing = (id) => get(`/listings/${id}`)
export const listStores = () => get('/stores')
export const listCategories = () => get('/categories')
