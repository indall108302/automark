<template>
  <div class="p-6">
    <div class="flex items-center justify-between mb-6">
      <div>
        <h1 class="text-2xl font-bold text-gray-900 mb-1">Датасеты</h1>
        <p class="text-gray-600">Управляйте вашими наборами данных для обучения и разметки</p>
      </div>
      <el-button type="primary" @click="openCreateDialog">
        <el-icon class="mr-2"><Plus /></el-icon>
        Создать датасет
      </el-button>
    </div>

    <!-- Список датасетов -->
    <div v-loading="loading">
      <div v-if="datasets.length > 0" class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
        <el-card v-for="ds in datasets" :key="ds.id" class="dataset-card hover:shadow-lg transition-shadow">
          <template #header>
            <div class="flex items-center justify-between">
              <span class="font-bold truncate">{{ ds.name }}</span>
              <el-tag :type="ds.is_sequence ? 'warning' : 'success'">
                {{ ds.is_sequence ? 'Видео' : 'Картинки' }}
              </el-tag>
            </div>
          </template>
          
          <p class="text-sm text-gray-500 mb-4 h-10 overflow-hidden line-clamp-2">
            {{ ds.description || 'Нет описания' }}
          </p>
          
          <div class="flex items-center justify-between mt-4">
            <div class="text-xs text-gray-400">
              Создан: {{ formatDate(ds.created_at) }}
            </div>
            <div class="flex gap-2">
              <el-button size="small" type="primary" plain @click="goToDetail(ds.id)">
                Открыть
              </el-button>
              <el-button size="small" type="danger" plain @click="confirmDelete(ds)">
                <el-icon><Delete /></el-icon>
              </el-button>
            </div>
          </div>
        </el-card>
      </div>

      <!-- Пустое состояние -->
      <div v-else class="card py-12">
        <empty-state
          title="Датасетов пока нет"
          description="Создайте свой первый датасет, чтобы начать работу с автоматической разметкой SAM2.1"
        >
          <template #action>
            <el-button type="primary" @click="openCreateDialog">
              Создать датасет
            </el-button>
          </template>
        </empty-state>
      </div>
    </div>

    <!-- Диалог создания -->
    <el-dialog v-model="showCreateDialog" title="Новый датасет" width="500px">
      <el-form :model="form" label-position="top">
        <el-form-item label="Название" required>
          <el-input v-model="form.name" placeholder="Напр. Видео с дрона 01" />
        </el-form-item>
        <el-form-item label="Описание">
          <el-input v-model="form.description" type="textarea" placeholder="Краткое описание данных..." />
        </el-form-item>
        <el-form-item label="Архив (ZIP) или Видео (MP4)">
          <el-upload
            class="upload-demo"
            drag
            action="#"
            :auto-upload="false"
            :on-change="handleFileSelect"
            :limit="1"
            accept=".zip,.mp4,.avi,.mov"
          >
            <el-icon class="el-icon--upload"><upload-filled /></el-icon>
            <div class="el-upload__text">
              Перетащите файл сюда или <em>нажмите для загрузки</em>
            </div>
          </el-upload>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showCreateDialog = false">Отмена</el-button>
        <el-button type="primary" :loading="creating" @click="handleCreate">Создать</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { Plus, Delete, UploadFilled } from '@element-plus/icons-vue'
import { datasetsAPI } from '@/api/datasets'
import type { Dataset } from '@/types/dataset'
import { ElMessage, ElMessageBox } from 'element-plus'
import EmptyState from '@/components/common/EmptyState.vue'

const router = useRouter()
const datasets = ref<Dataset[]>([])
const loading = ref(false)
const creating = ref(false)
const showCreateDialog = ref(false)

const form = ref({
  name: '',
  description: '',
})
const selectedFile = ref<File | null>(null)

async function loadDatasets() {
  try {
    loading.value = true
    datasets.value = await datasetsAPI.getAll()
  } catch (e) {
    ElMessage.error('Ошибка при загрузке датасетов')
  } finally {
    loading.value = false
  }
}

function openCreateDialog() {
  form.value = { name: '', description: '' }
  selectedFile.value = null
  showCreateDialog.value = true
}

function handleFileSelect(file: any) {
  selectedFile.value = file.raw
}

async function handleCreate() {
  if (!form.value.name) return ElMessage.warning('Укажите название')
  if (!selectedFile.value) return ElMessage.warning('Выберите архив с изображениями или видео')
  
  try {
    creating.value = true
    const newDs = await datasetsAPI.createWithFile(
      form.value.name,
      form.value.description,
      selectedFile.value
    )
    
    ElMessage.success('Датасет создан и данные загружаются в фоне')
    showCreateDialog.value = false
    await loadDatasets()
    
    // Сразу переходим в редактор
    router.push(`/datasets/${newDs.id}/editor`)
  } catch (e) {
    ElMessage.error('Не удалось создать датасет')
  } finally {
    creating.value = false
  }
}

async function confirmDelete(ds: Dataset) {
  try {
    await ElMessageBox.confirm(
      `Вы уверены, что хотите удалить датасет "${ds.name}"? Все изображения и разметка будут стерты.`,
      'Предупреждение',
      { type: 'warning', confirmButtonClass: 'el-button--danger' }
    )
    await datasetsAPI.delete(ds.id)
    ElMessage.success('Датасет удален')
    await loadDatasets()
  } catch (e) {
    // Отмена или ошибка
  }
}

function goToDetail(id: number) {
  router.push(`/datasets/${id}`)
}

function formatDate(dateStr: string) {
  return new Date(dateStr).toLocaleDateString()
}

onMounted(loadDatasets)
</script>

<style scoped>
.dataset-card {
  cursor: default;
}
.line-clamp-2 {
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
}
</style>
