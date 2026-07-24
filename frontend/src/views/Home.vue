<template>
  <div class="p-6">
    <div class="mb-8">
      <h1 class="text-3xl font-bold text-gray-900 mb-2">Добро пожаловать в AutoMark 2.0</h1>
      <p class="text-gray-600">
        Профессиональная платформа для автоматической разметки данных с использованием SAM2.1
      </p>
    </div>

    <!-- Быстрая статистика (пока заглушки, но красивые) -->
    <div class="grid grid-cols-1 md:grid-cols-4 gap-6 mb-8">
      <div v-for="stat in stats" :key="stat.label" class="card hover:shadow-md transition-shadow">
        <div class="flex items-center justify-between">
          <div>
            <p class="text-sm text-gray-500">{{ stat.label }}</p>
            <p class="text-2xl font-bold text-gray-900">{{ stat.value }}</p>
          </div>
          <el-icon :size="40" :class="stat.color">
            <component :is="stat.icon" />
          </el-icon>
        </div>
      </div>
    </div>

    <!-- Быстрые действия -->
    <div class="card mb-8">
      <h2 class="text-xl font-semibold text-gray-900 mb-6">Быстрые действия</h2>
      <div class="grid grid-cols-1 md:grid-cols-3 gap-6">
        <router-link
          to="/datasets"
          class="action-card flex items-center p-6 border border-gray-100 rounded-xl hover:border-primary-400 hover:bg-primary-50/30 transition-all"
        >
          <div class="icon-box bg-primary-100 p-3 rounded-lg mr-4 text-primary-600">
            <el-icon :size="24"><FolderOpened /></el-icon>
          </div>
          <div>
            <h3 class="font-bold text-gray-900">Датасеты</h3>
            <p class="text-sm text-gray-500">Управление проектами и загрузка данных</p>
          </div>
        </router-link>

        <router-link
          to="/datasets"
          class="action-card flex items-center p-6 border border-gray-100 rounded-xl hover:border-success-400 hover:bg-success-50/30 transition-all"
        >
          <div class="icon-box bg-green-100 p-3 rounded-lg mr-4 text-green-600">
            <el-icon :size="24"><Edit /></el-icon>
          </div>
          <div>
            <h3 class="font-bold text-gray-900">Разметка</h3>
            <p class="text-sm text-gray-500">Интерактивный редактор с поддержкой SAM2.1</p>
          </div>
        </router-link>

        <router-link
          to="/export"
          class="action-card flex items-center p-6 border border-gray-100 rounded-xl hover:border-blue-400 hover:bg-blue-50/30 transition-all"
        >
          <div class="icon-box bg-blue-100 p-3 rounded-lg mr-4 text-blue-600">
            <el-icon :size="24"><Download /></el-icon>
          </div>
          <div>
            <h3 class="font-bold text-gray-900">Экспорт</h3>
            <p class="text-sm text-gray-500">Выгрузка в YOLOv11 и COCO форматы</p>
          </div>
        </router-link>
      </div>
    </div>

    <!-- Инфо-блоки -->
    <div class="grid grid-cols-1 md:grid-cols-2 gap-6">
      <div class="card bg-gray-50 border-none">
        <h3 class="font-bold mb-2 flex items-center">
          <el-icon class="mr-2 text-primary-600"><InfoFilled /></el-icon>
          Как работает SAM2.1?
        </h3>
        <p class="text-sm text-gray-600 leading-relaxed">
          Просто кликайте по объектам в редакторе! Левый клик добавляет область в маску, 
          правый клик — исключает лишнее. Система автоматически построит точный контур
          объекта за миллисекунды.
        </p>
      </div>
      <div class="card bg-gray-50 border-none">
        <h3 class="font-bold mb-2 flex items-center">
          <el-icon class="mr-2 text-warning-600"><VideoCamera /></el-icon>
          Видео-трекинг
        </h3>
        <p class="text-sm text-gray-600 leading-relaxed">
          Разметили один кадр в видео? Нажмите "Track Object", и SAM2.1 автоматически 
          распространит маску на все последующие кадры, учитывая движение и перекрытия.
        </p>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { 
  FolderOpened, 
  Picture, 
  Edit, 
  Document, 
  Download, 
  InfoFilled, 
  VideoCamera 
} from '@element-plus/icons-vue'

const stats = [
  { label: 'Датасеты', value: '0', icon: FolderOpened, color: 'text-primary-600' },
  { label: 'Изображения', value: '0', icon: Picture, color: 'text-green-600' },
  { label: 'Размечено', value: '0', icon: Edit, color: 'text-blue-600' },
  { label: 'Выполнено задач', value: '0', icon: Document, color: 'text-orange-600' },
]
</script>

<style scoped>
.action-card {
  text-decoration: none;
}
.icon-box {
  display: flex;
  align-items: center;
  justify-content: center;
}
</style>
