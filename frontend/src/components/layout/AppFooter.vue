<template>
  <footer class="bg-white border-t border-gray-200 py-4 px-6">
    <div class="flex items-center justify-between text-sm text-gray-600">
      <div>
        &copy; {{ currentYear }} AutoMark. All rights reserved.
      </div>
      <div class="flex items-center space-x-4">
        <a href="#" class="hover:text-primary-600 transition-colors">Documentation</a>
        <a href="#" class="hover:text-primary-600 transition-colors">Support</a>
        <a href="#" class="hover:text-primary-600 transition-colors">GitHub</a>
      </div>
    </div>
  </footer>
</template>

<script setup lang="ts">
import { computed } from 'vue'

const currentYear = computed(() => new Date().getFullYear())
</script>
