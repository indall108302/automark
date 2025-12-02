<template>
  <div id="app" class="h-full flex flex-col bg-gray-50">
    <!-- Header -->
    <app-header />

    <!-- Main content -->
    <div class="flex flex-1 overflow-hidden">
      <!-- Sidebar -->
      <app-sidebar />

      <!-- Content area -->
      <main class="flex-1 overflow-y-auto">
        <router-view v-slot="{ Component }">
          <transition name="fade" mode="out-in">
            <component :is="Component" />
          </transition>
        </router-view>
      </main>
    </div>

    <!-- Footer -->
    <!-- <app-footer /> -->
  </div>
</template>

<script setup lang="ts">
import AppHeader from '@/components/layout/AppHeader.vue'
import AppSidebar from '@/components/layout/AppSidebar.vue'
// import AppFooter from '@/components/layout/AppFooter.vue'
</script>
