import { createRouter, createWebHistory } from 'vue-router'
import { useUserStore } from '@/stores/user'
import MainLayout from '@/layouts/MainLayout.vue'
import LoginView from '@/views/login/LoginView.vue'
import DashboardView from '@/views/dashboard/DashboardView.vue'

const routes = [
  {
    path: '/login',
    component: LoginView,
    meta: { requiresAuth: false },
  },
  {
    path: '/',
    component: MainLayout,
    redirect: '/dashboard',
    meta: { requiresAuth: true },
    children: [
      { path: 'dashboard', component: DashboardView },
      { path: 'bases', component: () => import('@/views/base/BaseView.vue') },
      { path: 'greenhouses', component: () => import('@/views/greenhouse/GreenhouseView.vue') },
      { path: 'flowers', component: () => import('@/views/flower/FlowerView.vue') },
      { path: 'inbound', component: () => import('@/views/inbound/InboundView.vue') },
      { path: 'inbound/create', component: () => import('@/views/inbound/InboundCreate.vue') },
      { path: 'inbound/:id', component: () => import('@/views/inbound/InboundDetail.vue') },
      { path: 'outbound', component: () => import('@/views/outbound/OutboundView.vue') },
      { path: 'outbound/create', component: () => import('@/views/outbound/OutboundCreate.vue') },
      { path: 'outbound/:id', component: () => import('@/views/outbound/OutboundDetail.vue') },
      { path: 'inventory', component: () => import('@/views/inventory/InventoryView.vue') },
      { path: 'staff', component: () => import('@/views/staff/StaffView.vue') },
      { path: 'users', component: () => import('@/views/user/UserView.vue') },
      { path: 'roles', component: () => import('@/views/role/RoleView.vue') },
      { path: 'logs', component: () => import('@/views/log/LogView.vue') },
      { path: 'approval', component: () => import('@/views/approval/ApprovalView.vue') },
    ],
  },
]

const router = createRouter({
  history: createWebHistory(),
  routes,
})

// 路由守卫
router.beforeEach((to, _from, next) => {
  const userStore = useUserStore()

  if (to.meta.requiresAuth !== false && !userStore.isLoggedIn) {
    next('/login')
  } else if (to.path === '/login' && userStore.isLoggedIn) {
    next('/dashboard')
  } else {
    next()
  }
})

export default router
