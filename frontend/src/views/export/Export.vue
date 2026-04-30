<template>
  <div class="p-6">
    <div class="mb-6">
      <h1 class="text-2xl font-bold text-gray-900 mb-1">Экспорт данных</h1>
      <p class="text-gray-600">Подготовьте и скачайте датасет в нужном формате</p>
    </div>

    <div class="grid grid-cols-1 md:grid-cols-2 gap-8">
      <!-- Настройки экспорта -->
      <el-card>
        <template #header>Начать экспорт</template>
        <el-form :model="exportForm" label-position="top">
          <el-form-item label="Датасет" required>
            <el-select v-model="exportForm.dataset_id" placeholder="Выберите датасет" class="w-full">
              <el-option 
                v-for="ds in datasets" 
                :key="ds.id" 
                :label="ds.name" 
                :value="ds.id" 
              />
            </el-select>
          </el-form-item>

          <el-form-item label="Формат данных" required>
            <el-radio-group v-model="exportForm.format">
              <el-radio border label="yolo">YOLOv11 Segmentation</el-radio>
              <el-radio border label="coco">MS COCO (JSON)</el-radio>
            </el-radio-group>
          </el-form-item>

          <el-form-item label="Разбиение на выборки">
            <div class="flex items-center gap-4">
              <el-input-number v-model="exportForm.train_split" :min="0.1" :max="0.9" :step="0.1" />
              <span class="text-sm text-gray-400">Train / Val split</span>
            </div>
          </el-form-item>

          <el-button 
            type="primary" 
            class="w-full mt-4" 
            :loading="exporting"
            @click="handleExport"
          >
            Сгенерировать архив
          </el-button>
        </el-form>
      </el-card>

      <!-- Список готовых файлов -->
      <el-card>
        <template #header>Готовые файлы</template>
        <el-table :data="exports" empty-text="Нет доступных файлов">
          <el-table-column prop="filename" label="Имя файла" />
          <el-table-column label="Действие" width="120">
            <template #default="{ row }">
              <el-button type="primary" link @click="downloadFile(row)">
                Скачать
              </el-button>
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
import { exportAPI } from '@/api/export'
import { ElMessage } from 'element-plus'

const datasets = ref<any[]>([])
const exports = ref<any[]>([])
const exporting = ref(false)

const exportForm = ref<{
  dataset_id: number | null,
  format: 'yolo' | 'coco',
  train_split: number
}>({
  dataset_id: null,
  format: 'yolo',
  train_split: 0.8
})

async function loadData() {
  try {
    datasets.value = await datasetsAPI.getAll()
    exports.value = await exportAPI.getAll()
  } catch (e) {
    ElMessage.error('Ошибка загрузки данных')
  }
}

async function handleExport() {
  if (!exportForm.value.dataset_id) return ElMessage.warning('Выберите датасет')
  
  try {
    exporting.value = true
    await exportAPI.create({
      ...exportForm.value,
      dataset_id: exportForm.value.dataset_id as number
    })
    ElMessage.success('Задание на экспорт создано. Проверьте раздел "Задачи"')
    await loadData()
  } catch (e) {
    ElMessage.error('Ошибка запуска экспорта')
  } finally {
    exporting.value = false
  }
}

function downloadFile(row: any) {
  // Логика прямого скачивания через S3 или API-фид
  window.open(`/api/v1/export/download/${row.id}`)
}

onMounted(loadData)
</script>
