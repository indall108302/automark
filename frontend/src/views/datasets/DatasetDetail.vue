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
        <el-button type="success" size="large" @click="goToEditor">
          <el-icon class="mr-2"><Edit /></el-icon>
          Перейти к разметке
        </el-button>
      </div>
    </div>

    <!-- Stats Row -->
    <div class="grid grid-cols-1 md:grid-cols-3 gap-6 mb-8">
      <el-card shadow="never" class="stat-card">
        <div class="flex items-center">
          <div class="icon-bg bg-blue-100 text-blue-600 mr-4">
            <el-icon><Picture /></el-icon>
          </div>
          <div>
            <p class="text-sm text-gray-500">Изображений</p>
            <p class="text-xl font-bold">{{ images.length }}</p>
          </div>
        </div>
      </el-card>
      <el-card shadow="never" class="stat-card">
        <div class="flex items-center">
          <div class="icon-bg bg-green-100 text-green-600 mr-4">
            <el-icon><CollectionTag /></el-icon>
          </div>
          <div>
            <p class="text-sm text-gray-500">Классов</p>
            <p class="text-xl font-bold">{{ labels.length }}</p>
          </div>
        </div>
      </el-card>
      <el-card shadow="never" class="stat-card">
        <div class="flex items-center">
          <div class="icon-bg bg-orange-100 text-orange-600 mr-4">
            <el-icon><Finished /></el-icon>
          </div>
          <div>
            <p class="text-sm text-gray-500">Тип данных</p>
            <p class="text-xl font-bold">{{ dataset?.is_sequence ? 'Видео' : 'Картинки' }}</p>
          </div>
        </div>
      </el-card>
    </div>

    <!-- Main Content Tabs -->
    <el-tabs v-model="activeTab" class="dataset-tabs">
      <!-- Data Management Tab -->
      <el-tab-pane label="Данные" name="images">
        <div class="mb-6 flex justify-between items-center">
          <h3 class="text-lg font-semibold">Загруженные изображения</h3>
          <el-upload
            action="#"
            multiple
            :show-file-list="false"
            :auto-upload="false"
            :on-change="handleFileUpload"
            accept="image/*"
          >
            <el-button type="primary">
              <el-icon class="mr-2"><Plus /></el-icon>
              Загрузить фото
            </el-button>
          </el-upload>
        </div>

        <div v-if="images.length > 0" class="image-grid">
          <div v-for="img in images" :key="img.id" class="image-item group">
            <el-image 
              :src="imagesAPI.getImageUrl(img.file_path)" 
              fit="cover" 
              class="w-full h-40 rounded-lg shadow-sm"
              loading="lazy"
              :preview-src-list="[imagesAPI.getImageUrl(img.file_path)]"
            />
            <div class="image-info">
              <span class="text-xs truncate block">{{ img.original_filename }}</span>
            </div>
            <el-button 
              type="danger" 
              size="small" 
              circle 
              :icon="Delete" 
              class="delete-btn opacity-0 group-hover:opacity-100 transition-opacity"
              @click="handleDeleteImage(img.id)"
            />
          </div>
        </div>
        <div v-else class="empty-data py-20 text-center border-2 border-dashed border-gray-100 rounded-xl">
          <el-icon :size="48" class="text-gray-200 mb-4"><Picture /></el-icon>
          <p class="text-gray-400">В этом датасете пока нет изображений</p>
        </div>
      </el-tab-pane>

      <!-- Labels Tab -->
      <el-tab-pane label="Классы разметки" name="labels">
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
          <el-table-column label="Действия" width="120" align="right">
            <template #default="{ row }">
              <el-button type="danger" :icon="Delete" circle size="small" @click="handleDeleteLabel(row.id)" />
            </template>
          </el-table-column>
        </el-table>
      </el-tab-pane>
    </el-tabs>

    <!-- New Label Dialog -->
    <el-dialog v-model="showLabelDialog" title="Добавить класс" width="400px">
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
        <el-button type="primary" @click="handleCreateLabel">Создать</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { 
  Back, 
  Plus, 
  Edit, 
  Delete, 
  Picture, 
  CollectionTag, 
  Finished 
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
const activeTab = ref('images')

// Label form
const showLabelDialog = ref(false)
const labelForm = ref({
  name: '',
  color: '#409EFF'
})
const predefineColors = [
  '#ff4500', '#ff8c00', '#ffd700', '#90ee90', '#00ced1', 
  '#1e90ff', '#c71585', '#409EFF', '#67C23A', '#E6A23C', '#F56C6C'
]

async function loadData() {
  try {
    loading.value = true
    const [ds, lbs, imgs] = await Promise.all([
      datasetsAPI.getById(datasetId),
      labelsAPI.getByDataset(datasetId),
      imagesAPI.getByDataset(datasetId)
    ])
    dataset.value = ds
    labels.value = lbs
    images.value = imgs
  } catch (e) {
    ElMessage.error('Ошибка при загрузке данных')
  } finally {
    loading.value = false
  }
}

function getImageUrl(path: string) {
  return imagesAPI.getImageUrl(path)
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
  labelForm.value = { name: '', color: '#409EFF' }
  showLabelDialog.value = true
}

async function handleCreateLabel() {
  if (!labelForm.value.name) return ElMessage.warning('Введите название класса')
  try {
    await labelsAPI.create({
      ...labelForm.value,
      dataset_id: datasetId
    })
    ElMessage.success('Класс добавлен')
    showLabelDialog.value = false
    labels.value = await labelsAPI.getByDataset(datasetId)
  } catch (e) {
    ElMessage.error('Ошибка при создании класса')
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

async function handleDeleteImage(id: number) {
  try {
    await ElMessageBox.confirm('Удалить это изображение?', 'Предупреждение', { type: 'warning' })
    await imagesAPI.delete(id)
    images.value = images.value.filter(i => i.id !== id)
    ElMessage.success('Удалено')
  } catch (e) {}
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
.image-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(180px, 1fr));
  gap: 16px;
}
.image-item {
  position: relative;
}
.image-info {
  margin-top: 4px;
  padding: 0 4px;
}
.delete-btn {
  position: absolute;
  top: 8px;
  right: 8px;
}
.dataset-tabs :deep(.el-tabs__nav-wrap::after) {
  height: 1px;
  background-color: #f0f0f0;
}
</style>
