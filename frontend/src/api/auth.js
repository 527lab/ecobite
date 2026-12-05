import { get, post } from './client.js'

export const register = (payload) => post('/auth/register', payload)
export const login = (email, password) => post('/auth/login', { email, password })
export const fetchMe = () => get('/auth/me')
