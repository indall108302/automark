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
  {
    path: '/datasets/:datasetId',
    name: 'dataset-detail',
    component: () => import('@/views/datasets/DatasetDetail.vue'),
    meta: { title: 'Dataset Details' },
  },
  {
    path: '/datasets/:datasetId/editor',
    name: 'editor',
    component: () => import('@/views/editor/AnnotationEditor.vue'),
    meta: { title: 'Annotation Editor' },
  },
  {
    path: '/analysis',
    name: 'analysis',
    component: () => import('@/views/analysis/Analysis.vue'),
    meta: { title: 'AI Analysis' },
  },
  {
    path: '/export',
    name: 'export',
    component: () => import('@/views/export/Export.vue'),
    meta: { title: 'Export Data' },
  },
  {
    path: '/tasks',
    name: 'tasks',
    component: () => import('@/views/tasks/TaskList.vue'),
    meta: { title: 'Background Tasks' },
  },
]

const router = createRouter({
  history: createWebHistory(),
  routes,
})

// Navigation guard for page titles
router.beforeEach((to, _from, next) => {
  const title = to.meta.title as string
  if (title) {
    document.title = `${title} - AutoMark`
  }
  next()
})

export default router
