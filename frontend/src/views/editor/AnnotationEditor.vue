<script setup lang="ts">
import { ref, onMounted, computed, onUnmounted } from 'vue';
import { useRoute } from 'vue-router';
import { imagesAPI } from '@/api/images';
import { labelsAPI } from '@/api/labels';
import { mlApi } from '@/api/ml';
import { annotationsAPI } from '@/api/annotations';
import { ElMessage } from 'element-plus';
import { 
  Delete, 
  VideoPlay, 
  CirclePlus, 
  Remove, 
  Check,
  Back
} from '@element-plus/icons-vue';

const route = useRoute();
const datasetId = Number(route.params.datasetId);

// Core State
const images = ref<any[]>([]);
const currentImageIndex = ref(0);
const labels = ref<any[]>([]);
const selectedLabelId = ref<number | null>(null);
const loading = ref(false);

// Canvas/Stage Config
const stageConfig = ref({
  width: 800,
  height: 600,
  scale: 1,
  x: 0,
  y: 0
});

// ML Interaction State
const points = ref<{ x: number, y: number, label: number }[]>([]);
const polygon = ref<number[][]>([]);
const currentPromptType = ref(1); // 1 for positive, 0 for negative
const isTracking = ref(false);

const currentImage = computed(() => images.value[currentImageIndex.value]);
const imageObj = ref<HTMLImageElement | null>(null);

// Initialization
onMounted(async () => {
  await loadInitialData();
  window.addEventListener('keydown', handleKeyDown);
});

onUnmounted(() => {
  window.removeEventListener('keydown', handleKeyDown);
});

async function loadInitialData() {
  try {
    loading.value = true;
    // Load images
    const imagesRes = await imagesAPI.getByDataset(datasetId);
    images.value = imagesRes;
    
    // Load labels
    const labelsRes = await labelsAPI.getByDataset(datasetId);
    labels.value = labelsRes;
    if (labels.value.length > 0) {
      selectedLabelId.value = labels.value[0].id;
    }

    if (images.value.length > 0) {
      loadImage(images.value[0].file_path);
    }
  } catch (err) {
    ElMessage.error('Ошибка при загрузке данных');
  } finally {
    loading.value = false;
  }
}

// Image Handling
function loadImage(url: string) {
  const img = new Image();
  const fullUrl = url.startsWith('http') ? url : `/api/v1/storage/file/${url}`;
  
  img.src = fullUrl;
  img.onload = () => {
    imageObj.value = img;
    fitImageToStage(img);
    clearPoints();
  };
}

function fitImageToStage(img: HTMLImageElement) {
  const container = document.getElementById('canvas-container');
  if (!container) return;
  
  const contWidth = container.clientWidth - 40;
  const contHeight = container.clientHeight - 40;
  
  const ratio = Math.min(contWidth / img.width, contHeight / img.height);
  stageConfig.value.width = img.width * ratio;
  stageConfig.value.height = img.height * ratio;
  stageConfig.value.scale = ratio;
}

// Interaction Logic
async function handleCanvasClick(e: any) {
  if (!currentImage.value || !selectedLabelId.value) {
    if (!selectedLabelId.value) ElMessage.warning('Сначала выберите класс');
    return;
  }
  
  const stage = e.target.getStage();
  const pointerPos = stage.getRelativePointerPosition();
  
  // Transform coordinates
  const imgX = pointerPos.x / stageConfig.value.scale;
  const imgY = pointerPos.y / stageConfig.value.scale;
  
  points.value.push({ x: imgX, y: imgY, label: currentPromptType.value });
  
  await getPrediction();
}

async function getPrediction() {
  if (points.value.length === 0) return;
  
  try {
    const res = await mlApi.predict({
      image_id: currentImage.value.id,
      model_id: 1, 
      points: points.value
    });
    
    if (res.data && res.data.mask_polygon) {
      polygon.value = res.data.mask_polygon;
    }
  } catch (err) {
    ElMessage.error('Ошибка SAM2');
  }
}

async function saveAnnotation() {
  if (polygon.value.length === 0 || !selectedLabelId.value) return;
  
  try {
    await annotationsAPI.create({
      image_id: currentImage.value.id,
      label_id: selectedLabelId.value,
      type: 'polygon',
      geometry: { points: polygon.value }
    });
    ElMessage.success('Сохранено');
    clearPoints();
  } catch (err) {
    ElMessage.error('Не удалось сохранить');
  }
}

async function startTracking() {
  if (polygon.value.length === 0) return ElMessage.warning('Сначала разметьте объект на текущем кадре');
  
  try {
    isTracking.value = true;
    await mlApi.track({
      dataset_id: datasetId,
      model_id: 1, 
      prompts: [{
        frame_idx: currentImageIndex.value,
        points: points.value.map(p => [p.x, p.y]),
        labels: points.value.map(p => p.label)
      }]
    });
    ElMessage.success('Задача трекинга запущена в фоне');
  } catch (err) {
    ElMessage.error('Ошибка запуска трекинга');
  } finally {
    isTracking.value = false;
  }
}

function clearPoints() {
  points.value = [];
  polygon.value = [];
}

function handleKeyDown(e: KeyboardEvent) {
  if (e.key === 'Escape') clearPoints();
  if (e.key === 'q') currentPromptType.value = 1;
  if (e.key === 'w') currentPromptType.value = 0;
}
</script>

<template>
  <div class="editor-layout" v-loading="loading">
    <!-- Left Sidebar: Frames & Tools -->
    <div class="sidebar left-sidebar">
      <div class="sidebar-header">
        <el-button :icon="Back" circle @click="$router.push('/datasets')" />
        <span class="ml-2 font-bold">Кадры</span>
      </div>
      
      <div class="image-list">
        <div 
          v-for="(img, idx) in images" 
          :key="img.id"
          :class="['image-item', { active: idx === currentImageIndex }]"
          @click="currentImageIndex = idx; loadImage(img.file_path)"
        >
          <div class="flex justify-between items-center w-full">
            <span class="truncate">#{{ idx + 1 }} {{ img.original_filename }}</span>
            <el-icon v-if="img.is_annotated" color="#67C23A"><Check /></el-icon>
          </div>
        </div>
      </div>
    </div>
    
    <!-- Central Canvas Area -->
    <div class="main-workarea">
      <div class="canvas-toolbar">
        <el-radio-group v-model="currentPromptType" size="small">
          <el-radio-button :label="1">
            <el-icon><CirclePlus /></el-icon> + (Q)
          </el-radio-button>
          <el-radio-button :label="0">
            <el-icon><Remove /></el-icon> - (W)
          </el-radio-button>
        </el-radio-group>
        
        <div class="flex gap-2">
          <el-button type="info" size="small" :icon="Delete" @click="clearPoints">Сброс</el-button>
          <el-button type="success" size="small" :icon="Check" @click="saveAnnotation">Сохранить</el-button>
          <el-button type="warning" size="small" :icon="VideoPlay" @click="startTracking" :loading="isTracking">
            Track Object
          </el-button>
        </div>
      </div>

      <div id="canvas-container" class="canvas-container">
        <v-stage 
          ref="stage" 
          :config="stageConfig"
          @click="handleCanvasClick"
          @contextmenu.prevent
        >
          <v-layer>
            <!-- Image Background -->
            <v-image v-if="imageObj" :config="{ image: imageObj, width: stageConfig.width, height: stageConfig.height }" />
            
            <!-- SAM2 Preview Mask -->
            <v-line 
              v-if="polygon.length > 0"
              :config="{
                points: polygon.flatMap(p => [p[0] * stageConfig.scale, p[1] * stageConfig.scale]),
                fill: 'rgba(64, 158, 255, 0.4)',
                stroke: '#409EFF',
                strokeWidth: 2,
                closed: true,
                listening: false
              }" 
            />
            
            <!-- Prompt Points -->
            <v-circle 
              v-for="(p, i) in points" 
              :key="i"
              :config="{
                x: p.x * stageConfig.scale,
                y: p.y * stageConfig.scale,
                radius: 6,
                fill: p.label === 1 ? '#67C23A' : '#F56C6C',
                stroke: 'white',
                strokeWidth: 2,
                shadowBlur: 5
              }"
            />
          </v-layer>
        </v-stage>
      </div>
    </div>

    <!-- Right Sidebar: Labels & Objects -->
    <div class="sidebar right-sidebar">
      <h3 class="mb-4 flex items-center">
        <el-icon class="mr-2"><Operation /></el-icon> Классы
      </h3>
      
      <div class="labels-list">
        <div 
          v-for="label in labels" 
          :key="label.id"
          :class="['label-item', { selected: selectedLabelId === label.id }]"
          @click="selectedLabelId = label.id"
        >
          <div class="color-dot" :style="{ backgroundColor: label.color }"></div>
          <span>{{ label.name }}</span>
        </div>
        
        <el-button class="mt-4 w-full" size="small" plain @click="ElMessage.info('Создание классов доступно в меню проекта')">
          + Добавить класс
        </el-button>
      </div>
      
      <div class="shortcut-info mt-auto">
        <p class="text-xs text-gray-500">ESC - сброс точек</p>
        <p class="text-xs text-gray-500">Q/W - тип точки (+/-)</p>
      </div>
    </div>
  </div>
</template>

<style scoped>
.editor-layout {
  display: flex;
  height: calc(100vh - 60px);
  background: #0f0f0f;
  color: #e0e0e0;
  overflow: hidden;
}

.sidebar {
  width: 250px;
  background: #1a1a1a;
  padding: 15px;
  display: flex;
  flex-direction: column;
  border-color: #333;
}

.left-sidebar { border-right: 1px solid #333; }
.right-sidebar { border-left: 1px solid #333; }

.sidebar-header {
  display: flex;
  align-items: center;
  margin-bottom: 20px;
}

.image-list {
  flex: 1;
  overflow-y: auto;
}

.image-item {
  padding: 10px;
  border-radius: 6px;
  margin-bottom: 4px;
  cursor: pointer;
  background: #252525;
  font-size: 0.85rem;
  transition: all 0.2s;
}

.image-item:hover { background: #333; }
.image-item.active {
  background: rgba(64, 158, 255, 0.2);
  border: 1px solid #409eff;
}

.main-workarea {
  flex: 1;
  display: flex;
  flex-direction: column;
  position: relative;
}

.canvas-toolbar {
  height: 50px;
  background: #1a1a1a;
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0 20px;
  border-bottom: 1px solid #333;
}

.canvas-container {
  flex: 1;
  display: flex;
  justify-content: center;
  align-items: center;
  background-image: 
    linear-gradient(45deg, #1d1d1d 25%, transparent 25%),
    linear-gradient(-45deg, #1d1d1d 25%, transparent 25%),
    linear-gradient(45deg, transparent 75%, #1d1d1d 75%),
    linear-gradient(-45deg, transparent 75%, #1d1d1d 75%);
  background-size: 20px 20px;
  background-position: 0 0, 0 10px, 10px 10px, 10px 0;
}

.label-item {
  display: flex;
  align-items: center;
  padding: 8px 12px;
  border-radius: 6px;
  margin-bottom: 6px;
  background: #252525;
  cursor: pointer;
  border: 1px solid transparent;
}

.label-item:hover { background: #333; }
.label-item.selected {
  background: rgba(103, 194, 58, 0.1);
  border-color: #67c23a;
}

.color-dot {
  width: 12px;
  height: 12px;
  border-radius: 2px;
  margin-right: 10px;
}
</style>
