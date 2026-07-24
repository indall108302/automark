<template>
  <div class="p-6">
    <div class="mb-6">
      <h1 class="text-2xl font-bold text-gray-900 mb-1">AI Анализ</h1>
      <p class="text-gray-600">Автоматическая разметка всего датасета с помощью SAM2.1</p>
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
          
          <el-form-item label="Текстовый промпт (через точку)">
            <el-input 
              v-model="textPrompt" 
              placeholder="Напр: car . person . dog" 
              helper="Объекты, которые нужно найти автоматически"
            />
          </el-form-item>

          <el-row :gutter="20">
            <el-col :span="12">
              <el-form-item label="Порог уверенности">
                <el-input-number v-model="boxThreshold" :step="0.05" :min="0" :max="1" class="w-full" />
              </el-form-item>
            </el-col>
            <el-col :span="12">
              <el-form-item label="Сегментация масок (SAM2.1)">
                <el-switch v-model="useSam" />
              </el-form-item>
            </el-col>
          </el-row>

          <el-alert 
            title="Авторазметка использует единый движок SAM2.1 для распознавания объектов по текстовому промпту и генерации масок." 
            type="info" 
            show-icon 
            :closable="false"
            class="mb-4"
          />

          <el-button 
            type="primary" 
            class="w-full" 
            :loading="processing"
            :disabled="!selectedDatasetId || !textPrompt"
            @click="startAutoLabeling"
          >
            Запустить авторазметку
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
const textPrompt = ref('')
const boxThreshold = ref(0.35)
const useSam = ref(true)
const processing = ref(false)

async function loadData() {
  try {
    datasets.value = await datasetsAPI.getAll()
    const jobsRes = await analysisAPI.jobs.getAll()
    jobs.value = Array.isArray(jobsRes) ? jobsRes : []
  } catch (e) {
    ElMessage.error('Ошибка загрузки данных')
  }
}

async function startAutoLabeling() {
  if (!selectedDatasetId.value || !textPrompt.value) return
  
  try {
    processing.value = true
    await analysisAPI.autoAnnotate({
      dataset_id: selectedDatasetId.value as number,
      model_id: 1,
      text_prompt: textPrompt.value,
      box_threshold: boxThreshold.value,
      use_sam: useSam.value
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
