import { createRouter, createWebHistory, RouteRecordRaw } from 'vue-router'

const routes: RouteRecordRaw[] = [
  {
    path: '/',
    name: 'home',
    component: () => import('@/views/Home.vue'),
    meta: { title: 'Home' },
  },
  {
    path: '/datasets',
    name: 'datasets',
    component: () => import('@/views/datasets/DatasetList.vue'),
    meta: { title: 'Datasets' },
  },
  // More routes will be added in later stages
]

const router = createRouter({
  history: createWebHistory(),
  routes,
})

// Navigation guard for page titles
router.beforeEach((to, from, next) => {
  const title = to.meta.title as string
  if (title) {
    document.title = `${title} - AutoMark`
  }
  next()
})

export default router
