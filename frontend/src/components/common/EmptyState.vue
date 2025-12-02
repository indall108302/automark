<template>
  <div class="flex flex-col items-center justify-center p-12 text-center">
    <el-icon :size="64" class="text-gray-400 mb-4">
      <component :is="icon" />
    </el-icon>
    <h3 class="text-lg font-medium text-gray-900 mb-2">{{ title }}</h3>
    <p class="text-gray-600 mb-6 max-w-md">{{ description }}</p>
    <slot name="action"></slot>
  </div>
</template>

<script setup lang="ts">
import { Document } from '@element-plus/icons-vue'
import type { Component } from 'vue'

interface Props {
  title: string
  description: string
  icon?: Component
}

withDefaults(defineProps<Props>(), {
  icon: Document,
})
</script>
