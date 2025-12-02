<template>
  <div class="p-6">
    <div class="mb-6">
      <h1 class="text-3xl font-bold text-gray-900 mb-2">Welcome to AutoMark</h1>
      <p class="text-gray-600">
        AI-powered image annotation platform with Grounding DINO and SAM2
      </p>
    </div>

    <!-- Quick stats -->
    <div class="grid grid-cols-1 md:grid-cols-4 gap-6 mb-8">
      <div class="card">
        <div class="flex items-center justify-between">
          <div>
            <p class="text-sm text-gray-600">Datasets</p>
            <p class="text-2xl font-bold text-gray-900">
              {{ datasetsStore.loading ? '-' : datasetsStore.datasetsCount }}
            </p>
          </div>
          <el-icon :size="40" class="text-primary-600">
            <FolderOpened />
          </el-icon>
        </div>
      </div>

      <div class="card">
        <div class="flex items-center justify-between">
          <div>
            <p class="text-sm text-gray-600">Images</p>
            <p class="text-2xl font-bold text-gray-900">
              {{ imagesStore.loading ? '-' : imagesStore.images.length }}
            </p>
          </div>
          <el-icon :size="40" class="text-green-600">
            <Picture />
          </el-icon>
        </div>
      </div>

      <div class="card">
        <div class="flex items-center justify-between">
          <div>
            <p class="text-sm text-gray-600">Annotations</p>
            <p class="text-2xl font-bold text-gray-900">
              {{ annotationsStore.loading ? '-' : annotationsStore.annotationsCount }}
            </p>
          </div>
          <el-icon :size="40" class="text-blue-600">
            <Edit />
          </el-icon>
        </div>
      </div>

      <div class="card">
        <div class="flex items-center justify-between">
          <div>
            <p class="text-sm text-gray-600">Active Tasks</p>
            <p class="text-2xl font-bold text-gray-900">
              {{ tasksStore.loading ? '-' : tasksStore.tasks.length }}
            </p>
          </div>
          <el-icon :size="40" class="text-orange-600">
            <Document />
          </el-icon>
        </div>
      </div>
    </div>

    <!-- Quick actions -->
    <div class="card">
      <h2 class="text-xl font-semibold text-gray-900 mb-4">Quick Actions</h2>
      <div class="grid grid-cols-1 md:grid-cols-3 gap-4">
        <router-link
          to="/datasets"
          class="flex items-center p-4 border border-gray-200 rounded-lg hover:border-primary-500 hover:shadow-md transition-all"
        >
          <el-icon :size="24" class="text-primary-600 mr-3">
            <FolderOpened />
          </el-icon>
          <div>
            <h3 class="font-medium text-gray-900">Manage Datasets</h3>
            <p class="text-sm text-gray-600">Create and organize your datasets</p>
          </div>
        </router-link>

        <router-link
          to="/annotate"
          class="flex items-center p-4 border border-gray-200 rounded-lg hover:border-primary-500 hover:shadow-md transition-all"
        >
          <el-icon :size="24" class="text-green-600 mr-3">
            <Edit />
          </el-icon>
          <div>
            <h3 class="font-medium text-gray-900">Start Annotating</h3>
            <p class="text-sm text-gray-600">Annotate images manually</p>
          </div>
        </router-link>

        <router-link
          to="/analysis"
          class="flex items-center p-4 border border-gray-200 rounded-lg hover:border-primary-500 hover:shadow-md transition-all"
        >
          <el-icon :size="24" class="text-blue-600 mr-3">
            <Operation />
          </el-icon>
          <div>
            <h3 class="font-medium text-gray-900">Auto-Annotate</h3>
            <p class="text-sm text-gray-600">Use AI for automatic annotation</p>
          </div>
        </router-link>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { onMounted } from 'vue'
import { FolderOpened, Picture, Edit, Document, Operation } from '@element-plus/icons-vue'
import { useDatasetsStore } from '@/stores/datasets'
import { useImagesStore } from '@/stores/images'
import { useAnnotationsStore } from '@/stores/annotations'
import { useTasksStore } from '@/stores/tasks'

const datasetsStore = useDatasetsStore()
const imagesStore = useImagesStore()
const annotationsStore = useAnnotationsStore()
const tasksStore = useTasksStore()

onMounted(async () => {
  // Load initial data
  await Promise.all([
    datasetsStore.fetchDatasets(),
    tasksStore.fetchTasks(),
  ])
})
</script>
