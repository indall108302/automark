<template>
  <div class="p-6">
    <div class="mb-6">
      <h1 class="text-2xl font-bold text-gray-900 mb-1">Экспорт и Обучение</h1>
      <p class="text-gray-600">Подготовьте датасет или обучите кастомную модель YOLOv11</p>
    </div>

    <div class="grid grid-cols-1 lg:grid-cols-2 gap-8">
      <!-- COLUMN 1: FORMS -->
      <div class="space-y-6">
        <!-- Настройки экспорта -->
        <el-card shadow="never" class="rounded-xl border-gray-100">
          <template #header>
            <div class="flex items-center">
              <el-icon class="mr-2 text-blue-500"><Download /></el-icon>
              <span class="font-bold">Экспорт датасета</span>
            </div>
          </template>
          <el-form :model="exportForm" label-position="top">
            <el-form-item label="Выберите датасет" required>
              <el-select v-model="exportForm.dataset_id" placeholder="Выберите датасет" class="w-full" size="large">
                <el-option 
                  v-for="ds in datasets" 
                  :key="ds.id" 
                  :label="ds.name" 
                  :value="ds.id" 
                />
              </el-select>
            </el-form-item>

            <el-form-item label="Формат данных">
              <el-radio-group v-model="exportForm.format" class="w-full">
                <el-radio border label="yolo" class="m-0 mb-2 w-full">YOLOv11 Segmentation</el-radio>
                <el-radio border label="coco" class="m-0 w-full">MS COCO (JSON)</el-radio>
              </el-radio-group>
            </el-form-item>

            <el-button 
              type="primary" 
              class="w-full py-6" 
              :loading="exporting"
              @click="handleExport"
            >
              Сгенерировать архив
            </el-button>
          </el-form>
        </el-card>

        <!-- Настройки обучения -->
        <el-card shadow="never" class="rounded-xl border-gray-100">
          <template #header>
            <div class="flex items-center">
              <el-icon class="mr-2 text-orange-500"><Cpu /></el-icon>
              <span class="font-bold">Обучение YOLOv11</span>
            </div>
          </template>
          <el-form :model="trainForm" label-position="top">
            <el-form-item label="Датасет для обучения" required>
              <el-select v-model="trainForm.dataset_id" placeholder="Выберите датасет" class="w-full" size="large">
                <el-option 
                  v-for="ds in datasets" 
                  :key="ds.id" 
                  :label="ds.name" 
                  :value="ds.id" 
                />
              </el-select>
            </el-form-item>

            <div class="grid grid-cols-2 gap-4">
              <el-form-item label="Эпохи">
                <el-input-number v-model="trainForm.epochs" :min="1" :max="300" class="w-full" />
              </el-form-item>
              <el-form-item label="Размер изображения">
                <el-select v-model="trainForm.imgsz" class="w-full">
                  <el-option label="320" :value="320" />
                  <el-option label="640" :value="640" />
                  <el-option label="1280" :value="1280" />
                </el-select>
              </el-form-item>
            </div>

            <el-button 
              type="warning" 
              class="w-full py-6" 
              :loading="training"
              @click="handleStartTraining"
            >
              Начать обучение
            </el-button>
          </el-form>
        </el-card>
      </div>

      <!-- COLUMN 2: RESULTS -->
      <div class="space-y-6">
        <!-- Список готовых файлов -->
        <el-card shadow="never" class="rounded-xl border-gray-100">
          <template #header>Готовые датасеты</template>
          <el-table :data="exports" empty-text="Нет доступных файлов" size="small">
            <el-table-column prop="created_at" label="Дата" width="100">
              <template #default="{ row }">{{ formatDate(row.created_at) }}</template>
            </el-table-column>
            <el-table-column prop="format" label="Формат" width="80" />
            <el-table-column label="Действие" align="right">
              <template #default="{ row }">
                <el-button v-if="row.status === 'completed'" type="primary" link @click="downloadFile(row)">
                  Скачать ZIP
                </el-button>
                <el-tag v-else :type="row.status === 'failed' ? 'danger' : 'info'">
                  {{ row.status }}
                </el-tag>
              </template>
            </el-table-column>
          </el-table>
        </el-card>

        <!-- Список моделей -->
        <el-card shadow="never" class="rounded-xl border-gray-100">
          <template #header>Обученные модели</template>
          <el-table :data="trainingJobs" empty-text="Нет обученных моделей" size="small">
            <el-table-column label="Статус" width="120">
              <template #default="{ row }">
                <div class="flex flex-col">
                  <el-tag :type="getStatusType(row.status)" size="small">{{ row.status }}</el-tag>
                  <el-progress 
                    v-if="row.status === 'training'" 
                    :percentage="row.progress" 
                    :show-text="false"
                    class="mt-1"
                  />
                </div>
              </template>
            </el-table-column>
            <el-table-column label="Результаты">
              <template #default="{ row }">
                <div v-if="row.status === 'completed'" class="flex gap-2">
                  <el-button type="success" size="small" plain @click="downloadWeights(row.id, 'onnx')">
                    ONNX
                  </el-button>
                  <el-button type="primary" size="small" plain @click="downloadWeights(row.id, 'pt')">
                    Weights (.pt)
                  </el-button>
                </div>
                <div v-else-if="row.status === 'training'" class="text-xs text-gray-400">
                  Эпоха {{ row.current_epoch }} / {{ row.epochs }}
                </div>
                <div v-else-if="row.status === 'failed'" class="text-xs text-red-400 truncate w-32">
                  {{ row.error_message }}
                </div>
              </template>
            </el-table-column>
          </el-table>
        </el-card>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, onUnmounted } from 'vue'
import { datasetsAPI } from '@/api/datasets'
import { exportAPI } from '@/api/export'
import { trainingAPI, type TrainingJob } from '@/api/training'
import { ElMessage } from 'element-plus'
import { Download, Cpu } from '@element-plus/icons-vue'

const datasets = ref<any[]>([])
const exports = ref<any[]>([])
const trainingJobs = ref<TrainingJob[]>([])
const exporting = ref(false)
const training = ref(false)

const exportForm = ref({
  dataset_id: null as number | null,
  format: 'yolo',
  include_images: true
})

const trainForm = ref({
  dataset_id: null as number | null,
  epochs: 10,
  imgsz: 640,
  batch_size: 16
})

let pollTimer: any = null

async function loadData() {
  try {
    datasets.value = await datasetsAPI.getAll()
    exports.value = await exportAPI.getAll()
    
    // Refresh training jobs if a dataset is selected or just get latest
    if (exportForm.value.dataset_id) {
       trainingJobs.value = await trainingAPI.getByDataset(exportForm.value.dataset_id)
    } else if (datasets.value.length > 0) {
       // Just load for the first one for now
       trainingJobs.value = await trainingAPI.getByDataset(datasets.value[0].id)
    }
  } catch (e) {
    console.error(e)
  }
}

async function handleExport() {
  if (!exportForm.value.dataset_id) return ElMessage.warning('Выберите датасет')
  try {
    exporting.value = true
    await exportAPI.create({
      dataset_id: exportForm.value.dataset_id,
      format: exportForm.value.format,
      include_images: exportForm.value.include_images
    })
    ElMessage.success('Задание на экспорт создано')
    setTimeout(loadData, 2000)
  } catch (e) {
    ElMessage.error('Ошибка запуска экспорта')
  } finally {
    exporting.value = false
  }
}

async function handleStartTraining() {
  if (!trainForm.value.dataset_id) return ElMessage.warning('Выберите датасет')
  try {
    training.value = true
    await trainingAPI.create(trainForm.value)
    ElMessage.success('Обучение запущено')
    await loadData()
    startPolling()
  } catch (e) {
    ElMessage.error('Ошибка запуска обучения')
  } finally {
    training.value = false
  }
}

function downloadFile(row: any) {
  window.open(`/api/v1/export/${row.id}/download`)
}

function downloadWeights(jobId: number, format: 'pt' | 'onnx') {
  window.open(trainingAPI.getDownloadUrl(jobId, format))
}

function getStatusType(status: string) {
  switch (status) {
    case 'completed': return 'success'
    case 'training': return 'warning'
    case 'failed': return 'danger'
    default: return 'info'
  }
}

function formatDate(dateStr: string) {
  return new Date(dateStr).toLocaleDateString()
}

function startPolling() {
  if (pollTimer) return
  pollTimer = setInterval(async () => {
    if (!trainForm.value.dataset_id) return
    trainingJobs.value = await trainingAPI.getByDataset(trainForm.value.dataset_id)
    
    const isAnyActive = trainingJobs.value.some(j => 
      ['pending', 'exporting', 'training'].includes(j.status)
    )
    if (!isAnyActive) stopPolling()
  }, 3000)
}

function stopPolling() {
  if (pollTimer) {
    clearInterval(pollTimer)
    pollTimer = null
  }
}

onMounted(() => {
  loadData()
  startPolling()
})

onUnmounted(stopPolling)
</script>

<style scoped>
.el-card {
  transition: all 0.3s ease;
}
.el-card:hover {
  transform: translateY(-2px);
  box-shadow: 0 4px 12px rgba(0,0,0,0.05) !important;
}
</style>
