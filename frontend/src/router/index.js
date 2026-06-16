import { createRouter, createWebHistory } from 'vue-router'
import { useUserStore } from '../stores/user.js'
import { getMe } from '../api/auth.js'

const routes = [
  { path: '/login', component: () => import('../views/Login.vue'), meta: { public: true } },
  {
    path: '/',
    component: () => import('../views/Layout.vue'),
    redirect: '/dashboard',
    children: [
      { path: 'dashboard', component: () => import('../views/Dashboard.vue') },
      { path: 'car-request', component: () => import('../views/CarRequest.vue') },
      { path: 'request-approval', component: () => import('../views/RequestApproval.vue'), meta: { roles: ['admin', 'dispatcher'] } },
      { path: 'vehicles', component: () => import('../views/Vehicles.vue') },
      { path: 'drivers', component: () => import('../views/Drivers.vue') },
      { path: 'dispatch', component: () => import('../views/Dispatch.vue') },
      { path: 'maintenance', component: () => import('../views/Maintenance.vue') },
      { path: 'expenses', component: () => import('../views/Expenses.vue') },
      { path: 'users', component: () => import('../views/Users.vue'), meta: { roles: ['admin'] } },
    ]
  }
]

const router = createRouter({
  history: createWebHistory(),
  routes,
})

router.beforeEach(async (to) => {
  const store = useUserStore()
  if (to.meta.public) {
    return true
  }
  if (!store.isLoggedIn) {
    return '/login'
  }
  if (!store.userInfo) {
    try {
      const me = await getMe()
      store.setUser(me)
    } catch (e) {
      store.logout()
      return '/login'
    }
  }
  if (to.meta.roles && store.userInfo) {
    if (!to.meta.roles.includes(store.userInfo.role)) {
      return '/dashboard'
    }
  }
  return true
})

export default router
