<template>
  <div class="p-6">
    <div class="mb-6">
      <h1 class="text-2xl font-bold text-gray-900 mb-1">AI Анализ</h1>
      <p class="text-gray-600">Автоматическая разметка всего датасета с помощью SAM2</p>
    </div>

    <div class="grid grid-cols-1 md:grid-cols-3 gap-6">
      <!-- Настройки запуска -->
      <el-card class="md:col-span-1">
        <template #header>Настройки авторазметки</template>
        <el-form label-position="top">
          <el-form-item label="Выберите датасет">
            <el-select v-model="selectedDatasetId" placeholder="Выберите проект" class="w-full">
              <el-option 
                v-for="ds in datasets" 
                :key="ds.id" 
                :label="ds.name" 
                :value="ds.id" 
              />
            </el-select>
          </el-form-item>
          
          <el-form-item label="Модель">
            <el-select v-model="selectedModel" class="w-full">
              <el-option label="SAM2-Hiera-Large (Balanced)" value="sam2" />
            </el-select>
          </el-form-item>

          <el-alert 
            title="Авторазметка может занять длительное время в зависимости от количества изображений" 
            type="info" 
            show-icon 
            :closable="false"
            class="mb-4"
          />

          <el-button 
            type="primary" 
            class="w-full" 
            :loading="processing"
            :disabled="!selectedDatasetId"
            @click="startAutoLabeling"
          >
            Запустить процесс
          </el-button>
        </el-form>
      </el-card>

      <!-- История и статус -->
      <el-card class="md:col-span-2">
        <template #header>Недавние задачи анализа</template>
        <el-table :data="jobs" stripe>
          <el-table-column prop="created_at" label="Дата" width="180">
            <template #default="{ row }">{{ formatDate(row.created_at) }}</template>
          </el-table-column>
          <el-table-column prop="status" label="Статус">
            <template #default="{ row }">
              <el-tag :type="getStatusType(row.status)">{{ row.status }}</el-tag>
            </template>
          </el-table-column>
          <el-table-column prop="progress" label="Прогресс">
            <template #default="{ row }">
              <el-progress :percentage="row.progress || 0" />
            </template>
          </el-table-column>
        </el-table>
      </el-card>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { datasetsAPI } from '@/api/datasets'
import { analysisAPI } from '@/api/analysis'
import { ElMessage } from 'element-plus'

const datasets = ref<any[]>([])
const jobs = ref<any[]>([])
const selectedDatasetId = ref<number | null>(null)
const selectedModel = ref('sam2')
const processing = ref(false)

async function loadData() {
  try {
    datasets.value = await datasetsAPI.getAll()
    jobs.value = await analysisAPI.jobs.getAll()
  } catch (e) {
    ElMessage.error('Ошибка загрузки данных')
  }
}

async function startAutoLabeling() {
  if (!selectedDatasetId.value) return
  
  try {
    processing.value = true
    await analysisAPI.autoAnnotate({
      dataset_id: selectedDatasetId.value as number,
      model_id: 1
    })
    ElMessage.success('Задание успешно создано')
    await loadData()
  } catch (e) {
    ElMessage.error('Ошибка при запуске анализа')
  } finally {
    processing.value = false
  }
}

function getStatusType(status: string) {
  const types: Record<string, string> = {
    'completed': 'success',
    'running': 'warning',
    'failed': 'danger',
    'pending': 'info'
  }
  return types[status.toLowerCase()] || 'info'
}

const formatDate = (d: string) => new Date(d).toLocaleString()

onMounted(loadData)
</script>
