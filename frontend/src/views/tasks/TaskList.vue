<template>
  <div class="p-6">
    <div class="mb-6">
      <h1 class="text-2xl font-bold text-gray-900 mb-1">Фоновые задачи</h1>
      <p class="text-gray-600">Мониторинг процессов обработки видео, анализа и экспорта</p>
    </div>

    <el-card>
      <el-table :data="tasks" v-loading="loading" stripe style="width: 100%">
        <el-table-column prop="id" label="ID" width="80" />
        <el-table-column prop="job_type" label="Тип задачи">
          <template #default="{ row }">
            <span class="font-medium text-primary-600">{{ translateJobType(row.job_type) }}</span>
          </template>
        </el-table-column>
        <el-table-column prop="status" label="Статус" width="150">
          <template #default="{ row }">
            <el-tag :type="getStatusType(row.status)" effect="dark">
              {{ row.status.toUpperCase() }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="Прогресс" min-width="200">
          <template #default="{ row }">
            <div class="flex items-center gap-4">
              <el-progress 
                :percentage="calculateProgress(row)" 
                :status="row.status === 'failed' ? 'exception' : ''"
                class="flex-1"
              />
              <span class="text-xs text-gray-400">
                {{ row.processed_items }}/{{ row.total_items }}
              </span>
            </div>
          </template>
        </el-table-column>
        <el-table-column prop="created_at" label="Создано" width="180">
          <template #default="{ row }">{{ formatDate(row.created_at) }}</template>
        </el-table-column>
        <el-table-column label="Действия" width="120" align="right">
          <template #default="{ row }">
            <el-button 
              v-if="row.status === 'running' || row.status === 'pending'"
              type="danger" 
              plain 
              size="small" 
              @click="cancelTask(row.id)"
            >
              Отменить
            </el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-card>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, onUnmounted } from 'vue'
import { analysisAPI } from '@/api/analysis'
import { ElMessage } from 'element-plus'

const tasks = ref<any[]>([])
const loading = ref(false)
let timer: any = null

async function loadTasks() {
  try {
    const jobs = await analysisAPI.jobs.getAll()
    tasks.value = jobs
  } catch (e) {
    ElMessage.error('Ошибка при обновлении списка задач')
  }
}

async function cancelTask(id: number) {
  try {
    await analysisAPI.jobs.cancel(id)
    ElMessage.success('Задача отменена')
    await loadTasks()
  } catch (e: any) {
    ElMessage.error(e.response?.data?.detail || 'Ошибка отмены задачи')
  }
}

function translateJobType(type: string) {
  const map: Record<string, string> = {
    'video_processing': 'Обработка видео (нарезка)',
    'auto_annotate': 'Авторазметка',
    'export': 'Экспорт датасета',
    'tracking': 'Видео-трекинг'
  }
  return map[type] || type
}

function getStatusType(status: string) {
  const map: Record<string, string> = {
    'completed': 'success',
    'running': 'warning',
    'failed': 'danger',
    'pending': 'info'
  }
  return map[status.toLowerCase()] || 'info'
}

function calculateProgress(row: any) {
  if (!row.total_items) return 0
  return Math.round((row.processed_items / row.total_items) * 100)
}

function formatDate(dateStr: string) {
  return new Date(dateStr).toLocaleString()
}

onMounted(() => {
  loadTasks()
  // Опрашиваем статус каждые 5 секунд
  timer = setInterval(loadTasks, 5000)
})

onUnmounted(() => {
  if (timer) clearInterval(timer)
})
</script>
