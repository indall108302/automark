<template>
  <header class="bg-white shadow-sm border-b border-gray-200">
    <div class="flex items-center justify-between h-16 px-6">
      <!-- Left side: Logo and toggle -->
      <div class="flex items-center space-x-4">
        <button
          @click="uiStore.toggleSidebar"
          class="p-2 rounded-md hover:bg-gray-100 transition-colors"
        >
          <el-icon :size="20">
            <component :is="uiStore.sidebarCollapsed ? Expand : Fold" />
          </el-icon>
        </button>

        <router-link to="/" class="flex items-center space-x-2">
          <div class="w-8 h-8 bg-primary-600 rounded-lg flex items-center justify-center">
            <span class="text-white font-bold text-lg">A</span>
          </div>
          <h1 class="text-xl font-bold text-gray-900">AutoMark</h1>
        </router-link>
      </div>

      <!-- Right side: Actions and user -->
      <div class="flex items-center space-x-4">
        <!-- Notifications (placeholder) -->
        <button class="p-2 rounded-md hover:bg-gray-100 transition-colors">
          <el-icon :size="20">
            <Bell />
          </el-icon>
        </button>

        <!-- User menu (placeholder) -->
        <el-dropdown>
          <div class="flex items-center space-x-2 cursor-pointer">
            <div class="w-8 h-8 bg-primary-100 rounded-full flex items-center justify-center">
              <span class="text-primary-600 font-semibold text-sm">U</span>
            </div>
          </div>
          <template #dropdown>
            <el-dropdown-menu>
              <el-dropdown-item>Profile</el-dropdown-item>
              <el-dropdown-item>Settings</el-dropdown-item>
              <el-dropdown-item divided>Logout</el-dropdown-item>
            </el-dropdown-menu>
          </template>
        </el-dropdown>
      </div>
    </div>
  </header>
</template>

<script setup lang="ts">
import { Fold, Expand, Bell } from '@element-plus/icons-vue'
import { useUIStore } from '@/stores/ui'

const uiStore = useUIStore()
</script>
