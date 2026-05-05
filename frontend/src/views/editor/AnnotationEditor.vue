<script setup lang="ts">
import { ref, onMounted, computed, onUnmounted } from 'vue';
import { useRoute } from 'vue-router';
import { imagesAPI } from '@/api/images';
import { labelsAPI } from '@/api/labels';
import { mlApi } from '@/api/ml';
import { annotationsAPI } from '@/api/annotations';
import type { Annotation } from '@/types/annotation';
import { ElMessage } from 'element-plus';
import { 
  Delete, 
  VideoPlay, 
  CirclePlus, 
  Remove, 
  Check,
  Back,
  Operation
} from '@element-plus/icons-vue';

const route = useRoute();
const datasetId = Number(route.params.datasetId);

// Core State
const images = ref<any[]>([]);
const currentImageIndex = ref(0);
const labels = ref<any[]>([]);
const selectedLabelId = ref<number | null>(null);
const loading = ref(false);

const savedAnnotations = ref<Annotation[]>([]);
const currentMode = ref<'sam2' | 'box' | 'edit'>('sam2');
const selectedAnnotationId = ref<number | null>(null);

// Box drawing state
const isDrawingBox = ref(false);
const drawingBox = ref<{ x: number, y: number, width: number, height: number } | null>(null);
const startBoxPoint = ref<{ x: number, y: number } | null>(null);

// Canvas/Stage Config
const stageConfig = ref({
  width: 800,
  height: 600,
  scale: { x: 1, y: 1 },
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
  window.addEventListener('resize', () => {
    if (imageObj.value) fitImageToStage(imageObj.value);
  });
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
      loadImage(images.value[0].file_path, images.value[0].id);
    } else {
      // If empty, maybe it's still processing video? Poll for a bit
      const pollInterval = setInterval(async () => {
        const freshImages = await imagesAPI.getByDataset(datasetId);
        if (freshImages.length > 0) {
          images.value = freshImages;
          loadImage(images.value[0].file_path, images.value[0].id);
          clearInterval(pollInterval);
        }
      }, 3000);
      // Clean up interval on unmount
      onUnmounted(() => clearInterval(pollInterval));
    }
  } catch (err) {
    ElMessage.error('Ошибка при загрузке данных');
  } finally {
    loading.value = false;
  }
}

// Image Handling
function loadImage(url: string | undefined, imgId: number | undefined) {
  if (!url || !imgId) {
    console.warn('loadImage called with missing parameters:', { url, imgId });
    return;
  }
  const img = new Image();
  const fullUrl = url.startsWith('http') ? url : imagesAPI.getImageUrl(url);
  console.log('Loading image from:', fullUrl);
  
  img.src = fullUrl;
  img.onload = async () => {
    console.log('Image loaded successfully');
    imageObj.value = img;
    fitImageToStage(img);
    clearPoints();
    selectedAnnotationId.value = null;
    await loadAnnotations(imgId);
  };
  img.onerror = (err) => {
    console.error('Failed to load image:', fullUrl, err);
    ElMessage.error('Ошибка загрузки изображения: ' + fullUrl);
  };
}

async function loadAnnotations(imgId: number) {
  try {
    savedAnnotations.value = await annotationsAPI.getByImage(imgId);
  } catch (e) {
    console.error(e);
  }
}

function fitImageToStage(img: HTMLImageElement) {
  const container = document.getElementById('canvas-container');
  if (!container) return;
  
  const contWidth = container.clientWidth - 20;
  const contHeight = container.clientHeight - 20;
  
  const ratio = Math.min(contWidth / img.width, contHeight / img.height);
  stageConfig.value.width = img.width * ratio;
  stageConfig.value.height = img.height * ratio;
  stageConfig.value.scale = { x: ratio, y: ratio };
  console.log('Fitted image:', { width: stageConfig.value.width, height: stageConfig.value.height, scale: ratio });
}

// Interaction Logic
async function handleCanvasMouseDown(e: any) {
  if (!currentImage.value) return;
  if (currentMode.value !== 'edit' && !selectedLabelId.value) {
    ElMessage.warning('Сначала выберите класс');
    return;
  }
  
  const stage = e.target.getStage();
  const pointerPos = stage.getRelativePointerPosition();
  const imgX = pointerPos.x / stageConfig.value.scale.x;
  const imgY = pointerPos.y / stageConfig.value.scale.y;
  
  if (currentMode.value === 'box') {
    isDrawingBox.value = true;
    startBoxPoint.value = { x: imgX, y: imgY };
    drawingBox.value = { x: imgX, y: imgY, width: 0, height: 0 };
  } else if (currentMode.value === 'sam2') {
    points.value.push({ x: imgX, y: imgY, label: currentPromptType.value });
    await getPrediction();
  } else if (currentMode.value === 'edit') {
     if (e.target === stage || e.target.name() === 'imageBg') {
        selectedAnnotationId.value = null;
     }
  }
}

function handleCanvasMouseMove(e: any) {
  if (currentMode.value === 'box' && isDrawingBox.value && startBoxPoint.value && drawingBox.value) {
    const stage = e.target.getStage();
    const pointerPos = stage.getRelativePointerPosition();
    const imgX = pointerPos.x / stageConfig.value.scale.x;
    const imgY = pointerPos.y / stageConfig.value.scale.y;
    
    drawingBox.value.width = imgX - startBoxPoint.value.x;
    drawingBox.value.height = imgY - startBoxPoint.value.y;
  }
}

async function handleCanvasMouseUp() {
  if (currentMode.value === 'box' && isDrawingBox.value && drawingBox.value) {
    isDrawingBox.value = false;
    
    let { x, y, width, height } = drawingBox.value;
    if (width < 0) { x += width; width = Math.abs(width); }
    if (height < 0) { y += height; height = Math.abs(height); }
    
    if (width > 5 && height > 5) {
      await saveBoxAnnotation({ x, y, width, height });
    }
    drawingBox.value = null;
    startBoxPoint.value = null;
  }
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
    const newAnnot = await annotationsAPI.create({
      image_id: currentImage.value.id,
      label_id: selectedLabelId.value,
      type: 'polygon',
      geometry: { points: polygon.value }
    });
    savedAnnotations.value.push(newAnnot);
    currentImage.value.is_annotated = true;
    ElMessage.success('Сохранено');
    clearPoints();
  } catch (err) {
    ElMessage.error('Не удалось сохранить');
  }
}

async function saveBoxAnnotation(geom: {x:number, y:number, width:number, height:number}) {
  if (!selectedLabelId.value) return;
  try {
    const newAnnot = await annotationsAPI.create({
      image_id: currentImage.value.id,
      label_id: selectedLabelId.value,
      type: 'bbox',
      geometry: geom
    });
    savedAnnotations.value.push(newAnnot);
    currentImage.value.is_annotated = true;
    ElMessage.success('Box saved');
  } catch (err) {
    ElMessage.error('Failed to save box');
  }
}

async function deleteSelectedAnnotation() {
  if (!selectedAnnotationId.value) return;
  try {
    await annotationsAPI.delete(selectedAnnotationId.value);
    savedAnnotations.value = savedAnnotations.value.filter(a => a.id !== selectedAnnotationId.value);
    selectedAnnotationId.value = null;
    ElMessage.success('Удалено');
  } catch(err) {
    ElMessage.error('Ошибка удаления');
  }
}

function handleShapeClick(id: number) {
  if (currentMode.value === 'edit') {
    selectedAnnotationId.value = id;
  }
}

async function handleAnchorDragEnd(e: any, annot: Annotation, index: number) {
  const newX = e.target.x() / stageConfig.value.scale.x;
  const newY = e.target.y() / stageConfig.value.scale.y;
  
  if (annot.type === 'polygon' && (annot.geometry as any).points) {
    const newPoints = [...(annot.geometry as any).points];
    newPoints[index] = [newX, newY];
    
    // local update
    (annot.geometry as any).points = newPoints;
    
    // server update
    try {
      await annotationsAPI.update(annot.id, { geometry: { points: newPoints } });
    } catch (err) {
      ElMessage.error('Ошибка сохранения точки');
    }
  }
}

function getLabelColor(labelId: number | undefined) {
  if (!labelId) return '#409EFF';
  const l = labels.value.find(x => x.id === labelId);
  return l ? l.color : '#409EFF';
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
  // Prevent if target is input
  if (e.target instanceof HTMLInputElement || e.target instanceof HTMLTextAreaElement) return;

  if (e.key === 'Escape') {
      clearPoints();
      selectedAnnotationId.value = null;
  }
  if (e.key === 'Delete' || e.key === 'Backspace') {
      deleteSelectedAnnotation();
  }
  if (e.key === 'q') currentPromptType.value = 1;
  if (e.key === 'w') currentPromptType.value = 0;
  
  if (e.key === 'a' || e.key === 'A' || e.key === 'ArrowLeft') {
      if (currentImageIndex.value > 0) {
          currentImageIndex.value--;
          loadImage(currentImage.value.file_path, currentImage.value.id);
      }
  }
  if (e.key === 'd' || e.key === 'D' || e.key === 'ArrowRight') {
      if (currentImageIndex.value < images.value.length - 1) {
          currentImageIndex.value++;
          loadImage(currentImage.value.file_path, currentImage.value.id);
      }
  }
}
// Label Management
const showLabelDialog = ref(false);
const labelForm = ref({ name: '', color: '#409EFF' });
const predefineColors = ['#ff4500', '#ff8c00', '#ffd700', '#90ee90', '#00ced1', '#1e90ff', '#c71585', '#409EFF', '#67C23A', '#E6A23C', '#F56C6C'];

function openNewLabelDialog() {
  labelForm.value = { name: '', color: '#409EFF' };
  showLabelDialog.value = true;
}

async function handleCreateLabel() {
  if (!labelForm.value.name) return ElMessage.warning('Введите название класса');
  try {
    await labelsAPI.create({
      ...labelForm.value,
      dataset_id: datasetId
    });
    ElMessage.success('Класс добавлен');
    showLabelDialog.value = false;
    labels.value = await labelsAPI.getByDataset(datasetId);
    if (labels.value.length === 1 || !selectedLabelId.value) {
      selectedLabelId.value = labels.value[labels.value.length - 1].id;
    }
  } catch (e) {
    ElMessage.error('Ошибка при создании класса');
  }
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
          @click="currentImageIndex = idx; loadImage(img.file_path, img.id)"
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
        <el-radio-group v-model="currentMode" size="small">
          <el-radio-button label="sam2">SAM2</el-radio-button>
          <el-radio-button label="box">Box</el-radio-button>
          <el-radio-button label="edit">Edit</el-radio-button>
        </el-radio-group>

        <el-radio-group v-model="currentPromptType" size="small" v-if="currentMode === 'sam2'" class="ml-4">
          <el-radio-button :label="1">
            <el-icon><CirclePlus /></el-icon> + (Q)
          </el-radio-button>
          <el-radio-button :label="0">
            <el-icon><Remove /></el-icon> - (W)
          </el-radio-button>
        </el-radio-group>
        
        <div class="flex gap-2 ml-auto">
          <el-button v-if="currentMode === 'edit'" type="danger" size="small" :icon="Delete" :disabled="!selectedAnnotationId" @click="deleteSelectedAnnotation">Удалить</el-button>
          <el-button type="info" size="small" :icon="Delete" @click="clearPoints">Сброс точек</el-button>
          <el-button v-if="currentMode === 'sam2'" type="success" size="small" :icon="Check" @click="saveAnnotation">Сохранить SAM2</el-button>
          <el-button type="warning" size="small" :icon="VideoPlay" @click="startTracking" :loading="isTracking" v-if="currentMode === 'sam2'">
            Track Object
          </el-button>
        </div>
      </div>

      <div id="canvas-container" class="canvas-container">
        <v-stage 
          ref="stage" 
          :config="stageConfig"
          @mousedown="handleCanvasMouseDown"
          @mousemove="handleCanvasMouseMove"
          @mouseup="handleCanvasMouseUp"
          @contextmenu.prevent
        >
          <v-layer>
            <!-- Image Background -->
            <v-image v-if="imageObj" name="imageBg" :config="{ image: imageObj, width: stageConfig.width, height: stageConfig.height }" />
            
            <!-- SAVED ANNOTATIONS -->
            <template v-for="annot in savedAnnotations" :key="annot.id">
                <!-- Polygon -->
                <v-line 
                  v-if="annot.type === 'polygon' && (annot.geometry as any).points"
                  @click="handleShapeClick(annot.id)"
                  :config="{
                    points: (annot.geometry as any).points.flatMap((p: any) => [p[0] * stageConfig.scale.x, p[1] * stageConfig.scale.y]),
                    fill: getLabelColor(annot.label_id) + '40',
                    stroke: getLabelColor(annot.label_id),
                    strokeWidth: selectedAnnotationId === annot.id ? 3 : 2,
                    closed: true,
                    listening: currentMode === 'edit',
                    draggable: false
                  }" 
                />
                
                <!-- Box -->
                <v-rect
                  v-if="annot.type === 'bbox' && (annot.geometry as any).width"
                  @click="handleShapeClick(annot.id)"
                  :config="{
                    x: (annot.geometry as any).x * stageConfig.scale.x,
                    y: (annot.geometry as any).y * stageConfig.scale.y,
                    width: (annot.geometry as any).width * stageConfig.scale.x,
                    height: (annot.geometry as any).height * stageConfig.scale.y,
                    fill: getLabelColor(annot.label_id) + '40',
                    stroke: getLabelColor(annot.label_id),
                    strokeWidth: selectedAnnotationId === annot.id ? 3 : 2,
                    listening: currentMode === 'edit'
                  }"
                />
                
                <!-- Anchors for selected polygon -->
                <template v-if="currentMode === 'edit' && selectedAnnotationId === annot.id && annot.type === 'polygon'">
                   <v-circle
                      v-for="(pt, idx) in (annot.geometry as any).points"
                      :key="idx"
                      :config="{
                         x: pt[0] * stageConfig.scale.x,
                         y: pt[1] * stageConfig.scale.y,
                         radius: 4,
                         fill: '#fff',
                         stroke: getLabelColor(annot.label_id),
                         strokeWidth: 2,
                         draggable: true
                      }"
                      @dragend="(e: any) => handleAnchorDragEnd(e, annot, idx)"
                   />
                </template>
            </template>

            <!-- SAM2 Preview Mask -->
            <v-line 
              v-if="polygon.length > 0"
              :config="{
                points: polygon.flatMap(p => [p[0] * stageConfig.scale.x, p[1] * stageConfig.scale.y]),
                fill: 'rgba(64, 158, 255, 0.4)',
                stroke: '#409EFF',
                strokeWidth: 2,
                closed: true,
                listening: false
              }" 
            />
            
            <!-- Drawing Box Preview -->
            <v-rect
              v-if="currentMode === 'box' && drawingBox"
              :config="{
                 x: drawingBox.x * stageConfig.scale.x,
                 y: drawingBox.y * stageConfig.scale.y,
                 width: drawingBox.width * stageConfig.scale.x,
                 height: drawingBox.height * stageConfig.scale.y,
                 fill: getLabelColor(selectedLabelId ?? undefined) + '40',
                 stroke: getLabelColor(selectedLabelId ?? undefined),
                 strokeWidth: 2
              }"
            />
            
            <!-- Prompt Points -->
            <v-circle 
              v-for="(p, i) in points" 
              :key="i"
              :config="{
                x: p.x * stageConfig.scale.x,
                y: p.y * stageConfig.scale.y,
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
        
        <el-button class="mt-4 w-full" size="small" plain @click="openNewLabelDialog">
          + Добавить класс
        </el-button>
      </div>
      
      <div class="shortcut-info mt-auto">
        <p class="text-xs text-gray-500 mb-2"><b>Горячие клавиши:</b></p>
        <p class="text-xs text-gray-500">A / D - Навигация по кадрам</p>
        <p class="text-xs text-gray-500">ESC - Сброс / Снятие выделения</p>
        <p class="text-xs text-gray-500">Del - Удалить аннотацию</p>
        <p class="text-xs text-gray-500">Q / W - Тип точки SAM2 (+/-)</p>
      </div>
    </div>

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
