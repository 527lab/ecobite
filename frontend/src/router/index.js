import { createRouter, createWebHistory } from 'vue-router'
import { useAuthStore } from '../stores/auth.js'
import { useToast } from '../components/useToast.js'

// 路由一次宣告完；各頁面由後續 issue 填入 src/views/ 內對應檔案
const routes = [
  { path: '/', name: 'map', component: () => import('../views/MapExploreView.vue'), meta: { title: '地圖探索' } },
  { path: '/listings/:id', name: 'listing', component: () => import('../views/ListingDetailView.vue'), meta: { title: '商品詳情' } },
  {
    path: '/orders', name: 'orders', component: () => import('../views/OrdersView.vue'),
    meta: { title: '我的訂單', requiresAuth: true, role: 'consumer' },
  },
  {
    path: '/achievements', name: 'achievements', component: () => import('../views/AchievementsView.vue'),
    meta: { title: '我的成就', requiresAuth: true, role: 'consumer' },
  },
  {
    path: '/merchant', name: 'merchant', component: () => import('../views/MerchantConsoleView.vue'),
    meta: { title: '商家後台', requiresAuth: true, role: 'merchant' },
  },
  { path: '/dashboard', name: 'dashboard', component: () => import('../views/DashboardView.vue'), meta: { title: '永續儀表板' } },
  { path: '/login', name: 'login', component: () => import('../views/LoginView.vue'), meta: { title: '登入', guestOnly: true } },
  { path: '/register', name: 'register', component: () => import('../views/RegisterView.vue'), meta: { title: '註冊', guestOnly: true } },
  { path: '/:pathMatch(.*)*', redirect: '/' },
]

const ROLE_LABEL = { consumer: '消費者', merchant: '商家' }

export function createAppRouter(history = createWebHistory()) {
  const router = createRouter({
    history,
    routes,
    scrollBehavior: () => ({ top: 0 }),
  })

  router.beforeEach(async (to) => {
    const auth = useAuthStore()
    if (!auth.ready) await auth.restore()

    if (to.meta.guestOnly && auth.isLoggedIn) return { path: '/' }

    if (to.meta.requiresAuth) {
      if (!auth.isLoggedIn) {
        return { name: 'login', query: { redirect: to.fullPath } }
      }
      if (to.meta.role && auth.role !== to.meta.role) {
        useToast().error(`此頁面僅限${ROLE_LABEL[to.meta.role]}使用`)
        return { path: '/' }
      }
    }
    return true
  })

  router.afterEach((to) => {
    document.title = to.meta.title ? `${to.meta.title}｜續食雷達 EcoBite` : '續食雷達 EcoBite'
  })

  return router
}

export default createAppRouter
