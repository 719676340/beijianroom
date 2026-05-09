import { createRouter, createWebHistory } from 'vue-router'
import { useAuthStore } from '@/stores/auth'

const routes = [
  { path: '/', redirect: '/login' },
  { path: '/login', name: 'login', component: () => import('@/views/LoginView.vue') },
  { path: '/main', name: 'main', component: () => import('@/views/MainView.vue'), meta: { requiresAuth: true } },
  { path: '/history', name: 'history', component: () => import('@/views/HistoryView.vue'), meta: { requiresAuth: true } },
  { path: '/inventory', name: 'inventory', component: () => import('@/views/InventoryView.vue'), meta: { requiresAuth: true, requiresAdmin: true } },
  { path: '/adjustment', name: 'adjustment', component: () => import('@/views/StockAdjustmentView.vue'), meta: { requiresAuth: true, requiresAdmin: true } },
  { path: '/warnings', name: 'warnings', component: () => import('@/views/WarningsView.vue'), meta: { requiresAuth: true, requiresAdmin: true } },
  { path: '/yolo', name: 'yolo', component: () => import('@/views/YoloConfigView.vue'), meta: { requiresAuth: true, requiresAdmin: true } },
  { path: '/model-upload', name: 'model-upload', component: () => import('@/views/ModelUploadView.vue'), meta: { requiresAuth: true, requiresAdmin: true } },
  { path: '/shift-calendar', name: 'shift-calendar', component: () => import('@/views/ShiftCalendarView.vue'), meta: { requiresAuth: true, requiresAdmin: true } },
]

const router = createRouter({
  history: createWebHistory(),
  routes,
})

router.beforeEach(async (to) => {
  const auth = useAuthStore()

  // Check auth state on first navigation
  if (!auth.isLoggedIn && !auth._checked) {
    await auth.checkAuth()
  }

  if (to.meta.requiresAuth && !auth.isLoggedIn) {
    return { name: 'login' }
  }
  if (to.name === 'login' && auth.isLoggedIn) {
    return { name: 'main' }
  }

  // Admin-only route guard (UI-05)
  if (to.meta.requiresAdmin && auth.role !== 'admin') {
    return { name: 'main' }
  }
})

export default router
