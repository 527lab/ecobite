import { createApp } from 'vue'
import { createPinia } from 'pinia'
import App from './App.vue'
import { createAppRouter } from './router/index.js'
import { registerAuthHandlers } from './stores/auth.js'
import './style.css'

const app = createApp(App)
const pinia = createPinia()
app.use(pinia)
const router = createAppRouter()
registerAuthHandlers(router)
app.use(router)
app.mount('#app')
