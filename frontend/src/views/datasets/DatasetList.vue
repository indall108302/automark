<template>
  <div class="p-6">
    <div class="flex items-center justify-between mb-6">
      <div>
        <h1 class="text-2xl font-bold text-gray-900 mb-1">Datasets</h1>
        <p class="text-gray-600">Manage your image datasets</p>
      </div>
      <el-button type="primary" @click="showCreateDialog = true">
        <el-icon class="mr-2"><Plus /></el-icon>
        Create Dataset
      </el-button>
    </div>

    <!-- Placeholder content -->
    <div class="card">
      <empty-state
        title="No datasets yet"
        description="Create your first dataset to get started with image annotation"
      >
        <template #action>
          <el-button type="primary" @click="showCreateDialog = true">
            Create Dataset
          </el-button>
        </template>
      </empty-state>
    </div>

    <!-- Create dialog (placeholder) -->
    <el-dialog v-model="showCreateDialog" title="Create Dataset" width="500px">
      <p>Dataset creation form will be implemented in Etap 3</p>
      <template #footer>
        <el-button @click="showCreateDialog = false">Cancel</el-button>
        <el-button type="primary" @click="showCreateDialog = false">Create</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref } from 'vue'
import { Plus } from '@element-plus/icons-vue'
import EmptyState from '@/components/common/EmptyState.vue'

const showCreateDialog = ref(false)
</script>
