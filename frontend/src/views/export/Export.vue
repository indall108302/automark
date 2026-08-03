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
              <el-radio-group v-model="exportForm.format" class="w-full flex-col items-start gap-3">
                <el-radio border label="yolo" class="m-0 w-full h-auto py-3 px-4">
                  <div class="font-bold">YOLOv11 Segmentation</div>
                  <div class="text-xs text-gray-500 font-normal whitespace-normal mt-1 leading-snug">
                    Формат для задач сегментации, состоящий из полигонов (масок). Идеально подходит для точного выделения контуров объектов.
                  </div>
                </el-radio>
                <el-radio border label="yolo_bbox" class="m-0 w-full h-auto py-3 px-4">
                  <div class="font-bold">YOLOv11 BBOX (Детекция)</div>
                  <div class="text-xs text-gray-500 font-normal whitespace-normal mt-1 leading-snug">
                    Классический формат YOLO с прямоугольными рамками. Оптимален, если нужно только определять положение объекта без точных контуров.
                  </div>
                </el-radio>
                <el-radio border label="coco" class="m-0 w-full h-auto py-3 px-4">
                  <div class="font-bold">MS COCO (JSON)</div>
                  <div class="text-xs text-gray-500 font-normal whitespace-normal mt-1 leading-snug">
                    Универсальный формат хранения всей разметки в одном JSON файле. Поддерживается множеством сторонних инструментов (MMDetection, Detectron2).
                  </div>
                </el-radio>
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


        <!-- Отправка весов по сети -->
        <el-card shadow="never" class="rounded-xl border-gray-100">
          <template #header>
            <div class="flex items-center">
              <el-icon class="mr-2 text-purple-500"><Connection /></el-icon>
              <span class="font-bold">Сетевая отправка весов</span>
            </div>
          </template>
          <el-form :model="networkExportForm" label-position="top">
            <el-form-item label="Выберите модель" required>
              <el-select v-model="networkExportForm.model_id" placeholder="Выберите модель YOLO" class="w-full" size="large">
                <el-option 
                  v-for="model in trainedModels" 
                  :key="model.id" 
                  :label="model.display_name" 
                  :value="model.id" 
                />
              </el-select>
              <div v-if="trainedModels.length === 0" class="text-xs text-gray-500 mt-2">
                У вас пока нет обученных в сервисе моделей.
              </div>
            </el-form-item>

            <el-form-item label="Целевой адрес (URL / IP:PORT)" required>
              <el-input 
                v-model="networkExportForm.target_url" 
                placeholder="http://192.168.1.100:5000/upload" 
                clearable
              />
            </el-form-item>

            <el-button 
              type="primary" 
              class="w-full py-6" 
              color="#8b5cf6"
              :loading="sendingWeights"
              @click="handleNetworkExport"
            >
              Отправить веса (.pt)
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
              <el-select v-model="trainForm.dataset_id" placeholder="Выберите датасет" class="w-full" size="large" @change="loadData">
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
            <el-table-column prop="id" label="ID" width="60" />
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
            <el-table-column prop="id" label="ID" width="60" />
            <el-table-column label="Дата" width="100">
              <template #default="{ row }">{{ formatDate(row.created_at) }}</template>
            </el-table-column>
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
                <div v-if="row.status === 'completed'" class="flex gap-2 flex-wrap">
                  <el-button type="warning" size="small" plain @click="handleRegisterModel(row)">
                    Загрузить в систему
                  </el-button>
                  <el-button v-if="row.metrics && row.metrics.charts" type="info" size="small" plain @click="viewMetrics(row)">
                    Метрики
                  </el-button>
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
<!-- Модальное окно метрик -->
    <el-dialog
      v-model="showMetricsDialog"
      title="Результаты обучения модели"
      width="800px"
      align-center
    >
      <div v-if="activeMetricsJob" class="flex flex-col gap-6">
        <el-descriptions title="Качество модели (mAP)" :column="2" border>
          <el-descriptions-item label="Детекция (mAP50)">
            <el-tag type="success" size="large" effect="dark">{{ formatMetric(activeMetricsJob.metrics['metrics/mAP50(B)']) }}</el-tag>
          </el-descriptions-item>
          <el-descriptions-item label="Детекция (mAP50-95)">
            <el-tag type="info" size="large">{{ formatMetric(activeMetricsJob.metrics['metrics/mAP50-95(B)']) }}</el-tag>
          </el-descriptions-item>
          
          <el-descriptions-item label="Сегментация (mAP50)">
            <el-tag type="success" size="large" effect="dark">{{ formatMetric(activeMetricsJob.metrics['metrics/mAP50(M)']) }}</el-tag>
          </el-descriptions-item>
          <el-descriptions-item label="Сегментация (mAP50-95)">
            <el-tag type="info" size="large">{{ formatMetric(activeMetricsJob.metrics['metrics/mAP50-95(M)']) }}</el-tag>
          </el-descriptions-item>
        </el-descriptions>

        <div v-if="activeMetricsJob.metrics.charts" class="grid grid-cols-1 md:grid-cols-2 gap-4">
          <div v-for="chart in activeMetricsJob.metrics.charts" :key="chart" class="flex flex-col gap-2">
            <span class="text-sm font-medium text-gray-700">{{ formatChartName(chart) }}</span>
            <el-image 
              :src="trainingAPI.getChartUrl(activeMetricsJob.id, chart)" 
              fit="contain"
              class="w-full rounded border bg-gray-50"
              :preview-src-list="[trainingAPI.getChartUrl(activeMetricsJob.id, chart)]"
            >
              <template #error>
                <div class="flex items-center justify-center h-48 bg-gray-100 text-gray-400">
                  <el-icon class="text-3xl"><Picture /></el-icon>
                </div>
              </template>
            </el-image>
          </div>
        </div>
      </div>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted, onUnmounted } from 'vue'
import { datasetsAPI } from '@/api/datasets'
import { exportAPI } from '@/api/export'
import { trainingAPI, type TrainingJob } from '@/api/training'
import type { ExportFormat } from '@/types/export'
import { ElMessage } from 'element-plus'
import { Download, Cpu, Connection, Picture } from '@element-plus/icons-vue'
import { modelsAPI, type MLModel } from '@/api/ml'

const datasets = ref<any[]>([])
const exports = ref<any[]>([])
const trainingJobs = ref<TrainingJob[]>([])
const exporting = ref(false)
const training = ref(false)
const showMetricsDialog = ref(false)
const activeMetricsJob = ref<TrainingJob | null>(null)

async function handleRegisterModel(job: TrainingJob) {
  try {
    const res = await trainingAPI.registerModel(job.id)
    if (res.status === 'already_registered') {
      ElMessage.info('Модель уже была загружена в систему')
    } else {
      ElMessage.success('Модель успешно загружена! Теперь её можно использовать для авторазметки.')
    }
  } catch (e: any) {
    ElMessage.error(e.response?.data?.detail || 'Ошибка при загрузке модели')
  }
}

function viewMetrics(job: TrainingJob) {
  activeMetricsJob.value = job
  showMetricsDialog.value = true
}

function formatChartName(filename: string) {
  if (filename === 'results.png') return 'Кривые обучения и метрики'
  if (filename === 'confusion_matrix.png') return 'Матрица ошибок'
  if (filename.startsWith('val_batch') && filename.endsWith('pred.jpg')) {
    const match = filename.match(/val_batch(\d+)_pred/)
    const batch = match ? match[1] : '?'
    return `Предсказания на валидации (Батч ${batch})`
  }
  return filename
}

function formatMetric(val: any) {
  if (typeof val === 'number') {
    return (val * 100).toFixed(1) + '%'
  }
  return val || '-'
}

const models = ref<MLModel[]>([])
const trainedModels = computed(() => {
  return models.value.filter(m => m.name && m.name.startsWith('trained_job_'))
})
const sendingWeights = ref(false)
const networkExportForm = ref({
  model_id: null as number | null,
  target_url: ''
})


const exportForm = ref({
  dataset_id: null as number | null,
  format: 'yolo' as ExportFormat,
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
    models.value = await modelsAPI.getAll()
    
    if (trainForm.value.dataset_id) {
       trainingJobs.value = await trainingAPI.getByDataset(trainForm.value.dataset_id)
    } else if (datasets.value.length > 0) {
       trainingJobs.value = await trainingAPI.getByDataset(datasets.value[0].id)
    }
  } catch (e) {
    console.error(e)
  }
}


async function handleNetworkExport() {
  if (!networkExportForm.value.model_id) return ElMessage.warning('Выберите модель')
  if (!networkExportForm.value.target_url) return ElMessage.warning('Введите целевой адрес')
  
  try {
    sendingWeights.value = true
    await modelsAPI.exportNetwork(networkExportForm.value.model_id, networkExportForm.value.target_url)
    ElMessage.success('Файл весов успешно отправлен!')
  } catch (e: any) {
    ElMessage.error(e.response?.data?.detail || 'Ошибка отправки файла по сети')
  } finally {
    sendingWeights.value = false
  }
}

async function handleExport() {
  if (!exportForm.value.dataset_id) return ElMessage.warning('Выберите датасет')
  try {
    exporting.value = true
    
    let actualFormat = exportForm.value.format
    let reqData: any = { 
      dataset_id: exportForm.value.dataset_id,
      include_images: exportForm.value.include_images 
    }
    
    if (actualFormat as string === 'yolo_bbox') {
      reqData.format = 'yolo' as ExportFormat
      reqData.yolo_mode = 'bbox'
    } else {
      reqData.format = actualFormat as ExportFormat
    }

    await exportAPI.create(reqData)
    ElMessage.success('Задание на экспорт создано')
    setTimeout(loadData, 2000)
  } catch (e) {
    ElMessage.error('Ошибка запуска экспорта')
  } finally {
    exporting.value = false
  }
}

async function handleStartTraining() {
  if (!trainForm.value.dataset_id) return ElMessage.warning('Выберите датасет для обучения')
  try {
    training.value = true
    await trainingAPI.create({
      dataset_id: trainForm.value.dataset_id,
      epochs: trainForm.value.epochs,
      imgsz: trainForm.value.imgsz,
      batch_size: trainForm.value.batch_size
    })
    ElMessage.success('Задание на обучение создано')
    setTimeout(loadData, 2000)
  } catch (e) {
    ElMessage.error('Ошибка запуска обучения')
  } finally {
    training.value = false
  }
}

async function downloadFile(job: any) {
  try {
    const blob = await exportAPI.download(job.id);
    const url = window.URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `dataset_export_${job.id}.zip`;
    document.body.appendChild(a);
    a.click();
    window.URL.revokeObjectURL(url);
    document.body.removeChild(a);
  } catch (e) {
    ElMessage.error('Ошибка при скачивании файла');
  }
}

function downloadWeights(jobId: number, format: 'pt' | 'onnx') {
  const url = trainingAPI.getDownloadUrl(jobId, format)
  window.open(url, '_blank')
}

function formatDate(dateStr: string) {
  if (!dateStr) return ''
  return new Date(dateStr).toLocaleDateString()
}

function getStatusType(status: string) {
  switch (status) {
    case 'completed': return 'success'
    case 'training': return 'primary'
    case 'failed': return 'danger'
    default: return 'info'
  }
}

onMounted(() => {
  loadData()
  pollTimer = setInterval(loadData, 5000)
})

onUnmounted(() => {
  if (pollTimer) clearInterval(pollTimer)
})
</script>
