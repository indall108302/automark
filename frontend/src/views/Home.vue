<template>
  <div class="p-6">
    <div class="mb-8">
      <h1 class="text-3xl font-bold text-gray-900 mb-2">Добро пожаловать в AutoMark 2.0</h1>
      <p class="text-gray-600">
        Ультимативная платформа для интерактивной и автоматической разметки данных, объединяющая всю мощь SAM 2.1 и кастомных моделей YOLO.
      </p>
    </div>

    <!-- Архитектура и инструменты -->
    <div class="grid grid-cols-1 md:grid-cols-2 gap-6 mb-8">
      <el-card class="border-none shadow-sm h-full">
        <template #header>
          <div class="flex items-center text-primary-600 font-bold text-lg">
            <el-icon class="mr-2"><Picture /></el-icon>
            Умная разметка (SAM 2.1)
          </div>
        </template>
        <p class="text-gray-600 mb-4 leading-relaxed">
          Система использует <strong>Segment Anything Model 2.1</strong> от Meta для моментального выделения объектов любой сложности.
        </p>
        <ul class="list-disc list-inside text-sm text-gray-600 space-y-2">
          <li><strong>ЛКМ (Левый клик):</strong> Добавить позитивную точку (указать на объект).</li>
          <li><strong>ПКМ (Правый клик):</strong> Добавить негативную точку (исключить фон).</li>
          <li><strong>Трекинг видео:</strong> Выделите объект на одном кадре, и SAM 2.1 автоматически отследит его на всех последующих кадрах!</li>
        </ul>
      </el-card>

      <el-card class="border-none shadow-sm h-full">
        <template #header>
          <div class="flex items-center text-success-600 font-bold text-lg">
            <el-icon class="mr-2"><Operation /></el-icon>
            Авто-разметка (Custom YOLO)
          </div>
        </template>
        <p class="text-gray-600 mb-4 leading-relaxed">
          Вы можете использовать собственные обученные модели <strong>YOLO (v8/v11)</strong> для мгновенной разметки всего датасета.
        </p>
        <p class="text-sm text-gray-600 mb-2">Для регистрации ваших весов откройте терминал на сервере и выполните:</p>
        <div class="bg-gray-900 text-gray-100 p-3 rounded text-xs font-mono mb-2 overflow-x-auto">
          python backend/scripts/register_custom_yolo.py --path "C:\path\to\best.pt" --display "Моя YOLO"
        </div>
        <p class="text-xs text-gray-500">Система автоматически подтянет классы из вашей модели и сопоставит их с локальными лейблами.</p>
      </el-card>
    </div>

    <!-- Горячие клавиши -->
    <el-card class="border-none shadow-sm mb-8">
      <template #header>
        <div class="flex items-center font-bold text-lg text-gray-800">
          <el-icon class="mr-2"><Key /></el-icon>
          Горячие клавиши (Редактор)
        </div>
      </template>
      <div class="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-4 gap-4">
        <div class="flex justify-between items-center bg-gray-50 p-3 rounded">
          <span class="text-sm text-gray-600">Сохранить аннотацию</span>
          <kbd class="bg-white border border-gray-200 rounded px-2 py-1 text-xs font-mono shadow-sm">Space</kbd>
        </div>
        <div class="flex justify-between items-center bg-gray-50 p-3 rounded">
          <span class="text-sm text-gray-600">Отменить точки</span>
          <kbd class="bg-white border border-gray-200 rounded px-2 py-1 text-xs font-mono shadow-sm">Esc</kbd>
        </div>
        <div class="flex justify-between items-center bg-gray-50 p-3 rounded">
          <span class="text-sm text-gray-600">Следующий кадр</span>
          <kbd class="bg-white border border-gray-200 rounded px-2 py-1 text-xs font-mono shadow-sm">D</kbd>
        </div>
        <div class="flex justify-between items-center bg-gray-50 p-3 rounded">
          <span class="text-sm text-gray-600">Предыдущий кадр</span>
          <kbd class="bg-white border border-gray-200 rounded px-2 py-1 text-xs font-mono shadow-sm">A</kbd>
        </div>
      </div>
    </el-card>

    <!-- Быстрые действия -->
    <div>
      <h2 class="text-xl font-semibold text-gray-900 mb-4">Навигация</h2>
      <div class="grid grid-cols-1 md:grid-cols-2 gap-6">
        <router-link
          to="/datasets"
          class="flex items-center p-6 border border-gray-100 bg-white rounded-xl hover:border-primary-400 hover:shadow-md transition-all no-underline"
        >
          <div class="bg-primary-50 p-4 rounded-full mr-5 text-primary-600">
            <el-icon :size="28"><FolderOpened /></el-icon>
          </div>
          <div>
            <h3 class="font-bold text-gray-900 text-lg">Датасеты и Разметка</h3>
            <p class="text-sm text-gray-500 mt-1">Создание проектов, загрузка видео/изображений и переход в редактор.</p>
          </div>
        </router-link>

        <router-link
          to="/export"
          class="flex items-center p-6 border border-gray-100 bg-white rounded-xl hover:border-blue-400 hover:shadow-md transition-all no-underline"
        >
          <div class="bg-blue-50 p-4 rounded-full mr-5 text-blue-600">
            <el-icon :size="28"><Download /></el-icon>
          </div>
          <div>
            <h3 class="font-bold text-gray-900 text-lg">Экспорт Данных</h3>
            <p class="text-sm text-gray-500 mt-1">Выгрузка датасетов в форматах YOLOv11 / COCO и передача по сети.</p>
          </div>
        </router-link>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { 
  FolderOpened, 
  Picture, 
  Operation,
  Download,
  Key
} from '@element-plus/icons-vue'
</script>
