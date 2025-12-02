<template>
  <aside
    class="bg-white border-r border-gray-200 transition-all duration-300 flex flex-col"
    :class="uiStore.sidebarCollapsed ? 'w-16' : 'w-64'"
  >
    <!-- Navigation menu -->
    <nav class="flex-1 px-2 py-4 space-y-1 overflow-y-auto">
      <router-link
        v-for="item in menuItems"
        :key="item.path"
        :to="item.path"
        class="flex items-center px-3 py-2 rounded-md text-gray-700 hover:bg-gray-100 transition-colors"
        :class="{ 'bg-primary-50 text-primary-600': isActive(item.path) }"
      >
        <el-icon :size="20" class="flex-shrink-0">
          <component :is="item.icon" />
        </el-icon>
        <span v-if="!uiStore.sidebarCollapsed" class="ml-3 text-sm font-medium">
          {{ item.label }}
        </span>
      </router-link>
    </nav>

    <!-- Footer -->
    <div class="p-4 border-t border-gray-200">
      <div v-if="!uiStore.sidebarCollapsed" class="text-xs text-gray-500 text-center">
        v{{ appVersion }}
      </div>
    </div>
  </aside>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import { useRoute } from 'vue-router'
import {
  House,
  FolderOpened,
  Edit,
  Document,
  Operation,
  Download,
} from '@element-plus/icons-vue'
import { useUIStore } from '@/stores/ui'
import { config } from '@/config/env'

const route = useRoute()
const uiStore = useUIStore()
const appVersion = config.appVersion

const menuItems = [
  { path: '/', label: 'Home', icon: House },
  { path: '/datasets', label: 'Datasets', icon: FolderOpened },
  { path: '/annotate', label: 'Annotate', icon: Edit },
  { path: '/tasks', label: 'Tasks', icon: Document },
  { path: '/analysis', label: 'Analysis', icon: Operation },
  { path: '/export', label: 'Export', icon: Download },
]

function isActive(path: string) {
  if (path === '/') {
    return route.path === '/'
  }
  return route.path.startsWith(path)
}
</script>
