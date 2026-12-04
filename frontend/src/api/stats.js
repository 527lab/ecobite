import { get } from './client.js'

export const getOverview = () => get('/stats/overview')
export const getTrend = (days = 7) => get('/stats/trend', { days })
export const getStoresRanking = (limit = 10) => get('/stats/stores-ranking', { limit })
export const getHealth = () => get('/health')
