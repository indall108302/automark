<template>
  <div class="p-6" v-loading="loading">
    <!-- Header -->
    <div class="flex items-center justify-between mb-8">
      <div class="flex items-center">
        <el-button :icon="Back" circle class="mr-4" @click="$router.push('/datasets')" />
        <div>
          <h1 class="text-2xl font-bold text-gray-900">{{ dataset?.name }}</h1>
          <p class="text-sm text-gray-500">{{ dataset?.description || 'Без описания' }}</p>
        </div>
      </div>
      <div class="flex gap-3">
        <el-upload
          action="#"
          multiple
          :show-file-list="false"
          :auto-upload="false"
          :on-change="handleFileUpload"
          accept="image/*"
        >
          <el-button type="primary" plain size="large">
            <el-icon class="mr-2"><Plus /></el-icon>
            Добавить кадры
          </el-button>
        </el-upload>

        <el-button type="success" size="large" @click="goToEditor">
          <el-icon class="mr-2"><Edit /></el-icon>
          Перейти к разметке
        </el-button>
      </div>
    </div>

    <!-- Stats Summary Row -->
    <div class="grid grid-cols-1 md:grid-cols-4 gap-6 mb-8">
      <el-card shadow="never" class="stat-card">
        <div class="flex items-center">
          <div class="icon-bg bg-blue-50 text-blue-500 mr-4">
            <el-icon><Picture /></el-icon>
          </div>
          <div>
            <p class="text-xs text-gray-500 uppercase tracking-wider font-semibold">Всего кадров</p>
            <p class="text-2xl font-bold">{{ stats?.image_count || 0 }}</p>
          </div>
        </div>
      </el-card>
      <el-card shadow="never" class="stat-card">
        <div class="flex items-center">
          <div class="icon-bg bg-green-50 text-green-500 mr-4">
            <el-icon><Check /></el-icon>
          </div>
          <div>
            <p class="text-xs text-gray-500 uppercase tracking-wider font-semibold">Размечено</p>
            <p class="text-2xl font-bold">{{ stats?.annotated_count || 0 }}</p>
          </div>
        </div>
      </el-card>
      <el-card shadow="never" class="stat-card">
        <div class="flex items-center">
          <div class="icon-bg bg-purple-50 text-purple-500 mr-4">
            <el-icon><CollectionTag /></el-icon>
          </div>
          <div>
            <p class="text-xs text-gray-500 uppercase tracking-wider font-semibold">Классов</p>
            <p class="text-2xl font-bold">{{ labels.length }}</p>
          </div>
        </div>
      </el-card>
      <el-card shadow="never" class="stat-card">
        <div class="flex items-center">
          <div class="icon-bg bg-orange-50 text-orange-500 mr-4">
            <el-icon><Finished /></el-icon>
          </div>
          <div>
            <p class="text-xs text-gray-500 uppercase tracking-wider font-semibold">Прогресс</p>
            <p class="text-2xl font-bold">{{ Math.round((stats?.annotated_count / (stats?.image_count || 1)) * 100) }}%</p>
          </div>
        </div>
      </el-card>
    </div>

    <!-- Main Content Tabs -->
    <el-tabs v-model="activeTab" class="dataset-tabs">
      <!-- Overview Tab -->
      <el-tab-pane label="Обзор" name="overview">
        <div class="grid grid-cols-1 lg:grid-cols-3 gap-8 pt-4">
          <!-- Left: Label Distribution -->
          <div class="lg:col-span-2">
            <div class="flex items-center justify-between mb-4">
              <h3 class="text-lg font-semibold flex items-center">
                <el-icon class="mr-2 text-primary"><Operation /></el-icon>
                Распределение объектов по классам
              </h3>
            </div>
            
            <el-card shadow="never" class="!border-gray-100 rounded-xl">
              <el-table :data="stats?.label_distribution || []" style="width: 100%">
                <el-table-column label="Класс" min-width="150">
                  <template #default="{ row }">
                    <div class="flex items-center">
                      <div class="w-3 h-3 rounded-full mr-3" :style="{ backgroundColor: row.color }"></div>
                      <span class="font-medium text-gray-700">{{ row.name }}</span>
                    </div>
                  </template>
                </el-table-column>
                <el-table-column label="Количество объектов" align="center">
                  <template #default="{ row }">
                    <el-tag size="large" effect="plain" type="info" class="!font-bold min-w-[60px]">
                      {{ row.count }}
                    </el-tag>
                  </template>
                </el-table-column>
                <el-table-column label="Доля" width="250">
                  <template #default="{ row }">
                    <el-progress 
                      :percentage="Math.round((row.count / totalObjects) * 100) || 0" 
                      :color="row.color"
                      :stroke-width="12"
                    />
                  </template>
                </el-table-column>
              </el-table>
              
              <div v-if="!stats?.label_distribution || stats.label_distribution.length === 0" class="py-12 text-center text-gray-400">
                <el-icon :size="40" class="mb-2 opacity-20"><CollectionTag /></el-icon>
                <p>Пока нет размеченных объектов</p>
              </div>
              
              <div v-if="stats?.label_distribution && stats.label_distribution.length > 1" class="mt-4 p-4 bg-gray-50 rounded-lg border border-gray-100">
                <div class="flex items-center justify-between">
                  <div class="flex items-center">
                    <el-icon :class="classBalance.status === 'success' ? 'text-green-500' : classBalance.status === 'warning' ? 'text-orange-500' : 'text-red-500'" class="mr-2 text-xl">
                      <Warning v-if="classBalance.status !== 'success'" />
                      <CircleCheck v-else />
                    </el-icon>
                    <span class="font-medium text-gray-700">Анализ сбалансированности:</span>
                    <span class="ml-2 text-gray-600">{{ classBalance.text }}</span>
                  </div>
                  <el-tag v-if="classBalance.ratio && classBalance.ratio !== Infinity" size="small" type="info" effect="plain">
                    Max/Min: {{ classBalance.ratio.toFixed(1) }}x
                  </el-tag>
                </div>
              </div>
            </el-card>
          </div>

          <!-- Right: Quick Stats -->
          <div class="space-y-6">

            <el-card shadow="never" class="!border-gray-100 rounded-xl">
              <template #header>
                <div class="font-bold text-gray-700">Информация о датасете</div>
              </template>
              <div class="space-y-4">
                <div class="flex justify-between items-center text-sm">
                  <span class="text-gray-500">Тип:</span>
                  <el-tag size="small" :type="dataset?.is_sequence ? 'warning' : 'success'">
                    {{ dataset?.is_sequence ? 'Видео последовательность' : 'Набор изображений' }}
                  </el-tag>
                </div>
                <div class="flex justify-between items-center text-sm">
                  <span class="text-gray-500">Занимаемое место:</span>
                  <span class="font-medium">{{ stats?.total_size_human || '0 B' }}</span>
                </div>
                <div class="flex justify-between items-center text-sm">
                  <span class="text-gray-500">Создан:</span>
                  <span class="font-medium">{{ formatDate(dataset?.created_at || '') }}</span>
                </div>
                
                <div class="pt-4 mt-2 border-t border-gray-100">
                  <div class="flex justify-between items-center text-sm mb-2">
                    <span class="font-medium text-gray-700">Готовность к обучению</span>
                    <el-tag size="small" :type="trainingReadiness.type" effect="dark">
                      {{ trainingReadiness.score }} / 100
                    </el-tag>
                  </div>
                  <el-progress 
                    :percentage="trainingReadiness.score" 
                    :status="trainingReadiness.status" 
                    :stroke-width="10"
                    :show-text="false"
                  />
                  <p class="text-xs text-gray-500 mt-2 text-center">{{ trainingReadiness.text }}</p>
                </div>
              </div>
            </el-card>
          </div>
        </div>
      </el-tab-pane>
      <el-tab-pane label="Классы (Labels)" name="labels">
        <div class="mb-6 flex justify-between items-center">
          <h3 class="text-lg font-semibold">Список классов</h3>
          <el-button type="primary" plain @click="openNewLabelDialog">
            <el-icon class="mr-2"><Plus /></el-icon>
            Добавить класс
          </el-button>
        </div>

        <el-table :data="labels" style="width: 100%" class="rounded-xl overflow-hidden shadow-sm border border-gray-100">
          <el-table-column label="Цвет" width="80">
            <template #default="{ row }">
              <div class="w-6 h-6 rounded border border-gray-200" :style="{ backgroundColor: row.color }"></div>
            </template>
          </el-table-column>
          <el-table-column prop="name" label="Название" />
          <el-table-column prop="created_at" label="Создан">
            <template #default="{ row }">{{ formatDate(row.created_at) }}</template>
          </el-table-column>
          <el-table-column label="Действия" width="150" align="right">
            <template #default="{ row }">
              <el-button :icon="Edit" circle size="small" @click="openEditLabelDialog(row)" />
              <el-button type="danger" :icon="Delete" circle size="small" @click="handleDeleteLabel(row.id)" />
            </template>
          </el-table-column>
        </el-table>
      </el-tab-pane>
    </el-tabs>

    <!-- New/Edit Label Dialog -->
    <el-dialog v-model="showLabelDialog" :title="editingLabelId ? 'Редактировать класс' : 'Добавить класс'" width="400px">
      <el-form :model="labelForm" label-position="top">
        <el-form-item label="Название класса" required>
          <el-input v-model="labelForm.name" placeholder="Напр. Машина, Пешеход..." />
        </el-form-item>
        <el-form-item label="Цвет">
          <el-color-picker v-model="labelForm.color" :predefine="predefineColors" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showLabelDialog = false">Отмена</el-button>
        <el-button type="primary" @click="handleSaveLabel">{{ editingLabelId ? 'Сохранить' : 'Создать' }}</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { 
  Back, 
  Plus, 
  Edit, 
  Delete, 
  Picture, 
  CollectionTag, 
  Finished,
  Check,
  Operation,
  Warning,
  CircleCheck
} from '@element-plus/icons-vue'
import { datasetsAPI } from '@/api/datasets'
import { labelsAPI } from '@/api/labels'
import { imagesAPI } from '@/api/images'
import { ElMessage, ElMessageBox } from 'element-plus'
import type { Dataset } from '@/types/dataset'
import type { Label } from '@/types/label'
import type { Image as ImageType } from '@/types/image'

const route = useRoute()
const router = useRouter()
const datasetId = Number(route.params.datasetId)

const loading = ref(false)
const dataset = ref<Dataset | null>(null)
const labels = ref<Label[]>([])
const images = ref<ImageType[]>([])
const stats = ref<any>(null)
const activeTab = ref('overview')

const totalObjects = computed(() => {
  if (!stats.value?.label_distribution) return 0
  return stats.value.label_distribution.reduce((acc: number, curr: any) => acc + curr.count, 0)
})

const classBalance = computed(() => {
  const dist = stats.value?.label_distribution
  if (!dist || dist.length < 2) return { status: 'info', ratio: 0, text: 'Недостаточно классов для анализа' }
  const counts = dist.map((d: any) => d.count)
  const max = Math.max(...counts)
  const min = Math.min(...counts)
  if (min === 0) return { status: 'error', ratio: Infinity, text: 'Есть пустые классы (0 объектов)' }
  const ratio = max / min
  if (ratio > 5) return { status: 'error', ratio, text: 'Критический дисбаланс (разница > 5 раз)' }
  if (ratio > 2) return { status: 'warning', ratio, text: 'Средний дисбаланс (разница > 2 раз)' }
  return { status: 'success', ratio, text: 'Классы хорошо сбалансированы' }
})

const trainingReadiness = computed(() => {
  let score = 0
  const imgCount = stats.value?.image_count || 0
  const annCount = stats.value?.annotated_count || 0
  const classes = labels.value.length

  if (classes === 0 || imgCount === 0) return { score: 0, status: 'exception', text: 'Нет данных', type: 'info' }

  // Up to 50 points for raw amount of data (min 200 images is good enough for 50 pts)
  score += Math.min(50, (imgCount / 200) * 50)
  
  // Up to 50 points for annotation completion (100% is ideal)
  score += Math.min(50, (annCount / imgCount) * 50)
  
  score = Math.round(score)

  if (score < 40) return { score, status: 'exception', text: 'Критически мало данных', type: 'danger' }
  if (score < 70) return { score, status: 'warning', text: 'Подойдет для тестов (Nano)', type: 'warning' }
  if (score < 90) return { score, status: 'success', text: 'Хороший набор данных', type: 'primary' }
  return { score, status: 'success', text: 'Отличный датасет', type: 'success' }
})

// Label form
const showLabelDialog = ref(false)
const editingLabelId = ref<number | null>(null)
const labelForm = ref({
  name: '',
  color: '#409EFF'
})
const predefineColors = [
  '#ff4500', '#ff8c00', '#ffd700', '#90ee90', '#00ced1', 
  '#1e90ff', '#c71585', '#409EFF', '#67C23A', '#E6A23C', '#F56C6C'
]

function getUniqueColor() {
  const usedColors = new Set(labels.value.map(l => l.color?.toLowerCase()));
  const availableColors = predefineColors.filter(c => !usedColors.has(c.toLowerCase()));
  if (availableColors.length > 0) {
    return availableColors[Math.floor(Math.random() * availableColors.length)];
  }
  return '#' + Math.floor(Math.random()*16777215).toString(16).padStart(6, '0');
}

async function loadData() {
  try {
    loading.value = true
    const [ds, lbs, imgs, st] = await Promise.all([
      datasetsAPI.getById(datasetId),
      labelsAPI.getByDataset(datasetId),
      imagesAPI.getByDataset(datasetId, { limit: 10000 }),
      datasetsAPI.getStats(datasetId)
    ])
    dataset.value = ds
    labels.value = lbs
    images.value = imgs
    stats.value = st
  } catch (e) {
    ElMessage.error('Ошибка при загрузке данных')
  } finally {
    loading.value = false
  }
}

function goToEditor() {
  if (images.value.length === 0) {
    return ElMessage.warning('Сначала загрузите изображения для разметки')
  }
  if (labels.value.length === 0) {
    return ElMessage.warning('Сначала создайте хотя бы один класс (метку)')
  }
  router.push(`/datasets/${datasetId}/editor`)
}

// Label Actions
function openNewLabelDialog() {
  editingLabelId.value = null
  labelForm.value = { name: '', color: getUniqueColor() }
  showLabelDialog.value = true
}

function openEditLabelDialog(label: Label) {
  editingLabelId.value = label.id
  labelForm.value = { name: label.name, color: label.color || '#409EFF' }
  showLabelDialog.value = true
}

async function handleSaveLabel() {
  if (!labelForm.value.name) return ElMessage.warning('Введите название класса')
  try {
    if (editingLabelId.value) {
      await labelsAPI.update(editingLabelId.value, labelForm.value)
      ElMessage.success('Класс обновлен')
    } else {
      await labelsAPI.create({
        ...labelForm.value,
        dataset_id: datasetId
      })
      ElMessage.success('Класс добавлен')
    }
    showLabelDialog.value = false
    labels.value = await labelsAPI.getByDataset(datasetId)
  } catch (e) {
    ElMessage.error('Ошибка при сохранении класса')
  }
}

async function handleDeleteLabel(id: number) {
  try {
    await ElMessageBox.confirm('Удалить этот класс?', 'Предупреждение', { type: 'warning' })
    await labelsAPI.delete(id)
    labels.value = labels.value.filter(l => l.id !== id)
    ElMessage.success('Класс удален')
  } catch (e) {}
}

// Image Actions
async function handleFileUpload(file: any) {
  try {
    loading.value = true
    await imagesAPI.upload(datasetId, [file.raw])
    ElMessage.success('Изображение загружено')
    images.value = await imagesAPI.getByDataset(datasetId)
  } catch (e) {
    ElMessage.error('Ошибка при загрузке')
  } finally {
    loading.value = false
  }
}

function formatDate(dateStr: string) {
  return new Date(dateStr).toLocaleDateString()
}

onMounted(loadData)
</script>

<style scoped>
.icon-bg {
  width: 48px;
  height: 48px;
  border-radius: 12px;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 24px;
}
.stat-card {
  border: 1px solid #f0f0f0;
  border-radius: 16px;
  transition: transform 0.2s, box-shadow 0.2s;
}
.stat-card:hover {
  transform: translateY(-2px);
  box-shadow: 0 4px 12px rgba(0,0,0,0.05);
}
.action-card {
  border-radius: 16px;
  padding: 8px;
}
.action-card :deep(.el-button) {
  border: none;
  font-weight: bold;
  color: #409EFF;
}
.image-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(180px, 1fr));
  gap: 16px;
}
.image-item {
  position: relative;
  background: white;
  padding: 8px;
  border-radius: 12px;
  border: 1px solid #f0f0f0;
  transition: all 0.3s;
}
.image-item:hover {
  box-shadow: 0 8px 16px rgba(0,0,0,0.08);
}
.image-info {
  margin-top: 8px;
}
.delete-btn {
  position: absolute;
  top: 12px;
  right: 12px;
  background: rgba(255,255,255,0.9);
}
.dataset-tabs :deep(.el-tabs__nav-wrap::after) {
  height: 1px;
  background-color: #f0f0f0;
}
.dataset-tabs :deep(.el-tabs__item) {
  font-weight: 600;
  padding: 0 24px;
}
</style>
