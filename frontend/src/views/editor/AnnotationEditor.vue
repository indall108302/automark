<script setup lang="ts">
import { ref, onMounted, computed, onUnmounted, h, defineComponent } from 'vue';
import { useRoute, useRouter } from 'vue-router';
import { imagesAPI } from '@/api/images';
import { labelsAPI } from '@/api/labels';
import { datasetsAPI } from '@/api/datasets';
import { mlApi } from '@/api/ml';
import { annotationsAPI } from '@/api/annotations';
import { analysisAPI } from '@/api/analysis';
import type { Annotation } from '@/types/annotation';
import { ElMessage, ElMessageBox, ElCheckbox } from 'element-plus';
import { 
  Delete, 
  VideoPlay, 
  CirclePlus, 
  Remove, 
  Check,
  Back,
  Operation,
  ArrowLeft,
  ArrowRight,
  Collection,
  Edit
} from '@element-plus/icons-vue';

const route = useRoute();
const router = useRouter();
const datasetId = Number(route.params.datasetId);

// Core State
const images = ref<any[]>([]);
const currentImageIndex = ref(0);
const labels = ref<any[]>([]);
const selectedLabelId = ref<number | null>(null);
const loading = ref(false);

const dataset = ref<any>(null);
const savedAnnotations = ref<Annotation[]>([]);
const currentMode = ref<'sam2' | 'box' | 'edit'>('sam2');
const selectedAnnotationId = ref<number | null>(null);

const isSequence = computed(() => dataset.value?.is_sequence || false);

// Tracking Progress State
const showAutoLabelDialog = ref(false);
const selectedAutoLabelModelId = ref<number | null>(null);
const availableYoloModels = ref<any[]>([]);

const trackingProgressDialog = ref(false);
const trackingJobId = ref<number | null>(null);
const trackingProgress = ref<number>(0);
const trackingStatus = ref<string>('');
const trackingAction = ref<string | null>(null);
let trackingPollTimer: any = null;
let emptyDatasetPollTimer: any = null;

// Box drawing state
const isDrawingBox = ref(false);
const drawingBox = ref<{ x: number, y: number, width: number, height: number } | null>(null);
const startBoxPoint = ref<{ x: number, y: number } | null>(null);

// Canvas/Stage Config
const stageConfig = ref({
  width: 800,
  height: 600,
  scale: 1,
  x: 0,
  y: 0,
  draggable: false
});

// ML Interaction State
const points = ref<{ x: number, y: number, label: number }[]>([]);
const polygon = ref<number[][]>([]);
const currentPromptType = ref(1); // 1 for positive, 0 for negative
const isTracking = ref(false);

const currentImage = computed(() => images.value[currentImageIndex.value]);
const imageObj = ref<HTMLImageElement | null>(null);

// Initialization
let resizeObserver: ResizeObserver | null = null;

onMounted(async () => {
  await loadInitialData();
  window.addEventListener('keydown', handleKeyDown);
  
  const container = document.getElementById('canvas-container');
  if (container) {
    resizeObserver = new ResizeObserver(() => {
      if (imageObj.value) fitImageToStage(imageObj.value);
    });
    resizeObserver.observe(container);
    
    // Reliably prevent browser context menu on the canvas area
    container.addEventListener('contextmenu', (e) => e.preventDefault());
  }
});

onUnmounted(() => {
  window.removeEventListener('keydown', handleKeyDown);
  if (resizeObserver) {
    resizeObserver.disconnect();
  }
  if (trackingPollTimer) {
    clearTimeout(trackingPollTimer);
  }
  if (emptyDatasetPollTimer) {
    clearInterval(emptyDatasetPollTimer);
  }
});

async function loadInitialData() {
  try {
    loading.value = true;
    // Load dataset metadata
    dataset.value = await datasetsAPI.getById(datasetId);
    
    // Load images
    const imagesRes = await imagesAPI.getByDataset(datasetId, { limit: 10000 });
    images.value = imagesRes.sort((a: any, b: any) => a.original_filename.localeCompare(b.original_filename));
    
    // Load labels
    const labelsRes = await labelsAPI.getByDataset(datasetId);
    labels.value = labelsRes;
    if (labels.value.length > 0) {
      selectedLabelId.value = labels.value[0].id;
    }

    if (images.value.length > 0) {
      loadImage(images.value[0].file_path, images.value[0].id);
    }
    
    // Always start polling to fetch new frames if video is still being extracted
    let noChangeCount = 0;
    emptyDatasetPollTimer = setInterval(() => {
      imagesAPI.getByDataset(datasetId, { limit: 10000 })
        .then((freshImages) => {
          if (freshImages && freshImages.length > 0) {
            const sortedFresh = freshImages.sort((a: any, b: any) => a.original_filename.localeCompare(b.original_filename));
            if (sortedFresh.length > images.value.length) {
              const wasEmpty = images.value.length === 0;
              images.value = sortedFresh;
              noChangeCount = 0;
              if (wasEmpty) {
                loadImage(images.value[0].file_path, images.value[0].id);
              }
            } else {
              noChangeCount++;
              if (noChangeCount >= 3) {
                // No new frames for 9 seconds, assume extraction is done
                if (emptyDatasetPollTimer) {
                  clearInterval(emptyDatasetPollTimer);
                  emptyDatasetPollTimer = null;
                }
              }
            }
          } else {
            noChangeCount++;
            if (noChangeCount >= 3) {
              if (emptyDatasetPollTimer) {
                clearInterval(emptyDatasetPollTimer);
                emptyDatasetPollTimer = null;
              }
            }
          }
        })
        .catch(() => {
          // Dataset deleted or error, stop polling gracefully
          if (emptyDatasetPollTimer) {
            clearInterval(emptyDatasetPollTimer);
            emptyDatasetPollTimer = null;
          }
        });
    }, 3000);
  } catch (err) {
    if (emptyDatasetPollTimer) {
      clearInterval(emptyDatasetPollTimer);
      emptyDatasetPollTimer = null;
    }
    ElMessage.error('Датасет не найден или был удален');
    router.push('/datasets');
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
  stageConfig.value.scale = ratio;
  stageConfig.value.x = 0;
  stageConfig.value.y = 0;
  console.log('Fitted image:', { width: stageConfig.value.width, height: stageConfig.value.height, scale: ratio });
}

// Zoom logic
function handleWheel(e: any) {
  e.evt.preventDefault();
  const scaleBy = 1.1;
  const stage = e.target.getStage();
  const oldScale = stage.scaleX();
  const pointer = stage.getPointerPosition();
  if (!pointer) return;

  const mousePointTo = {
    x: (pointer.x - stage.x()) / oldScale,
    y: (pointer.y - stage.y()) / oldScale,
  };

  const direction = e.evt.deltaY > 0 ? -1 : 1;
  const newScale = direction > 0 ? oldScale * scaleBy : oldScale / scaleBy;
  
  stageConfig.value.scale = newScale;
  stageConfig.value.x = pointer.x - mousePointTo.x * newScale;
  stageConfig.value.y = pointer.y - mousePointTo.y * newScale;
}

// Interaction Logic
async function handleCanvasMouseDown(e: any) {
  // Allow panning on middle click
  if (e.evt.button === 1) {
    stageConfig.value.draggable = true;
    return;
  }
  if (!currentImage.value) return;
  if (currentMode.value !== 'edit' && !selectedLabelId.value) {
    if (labels.value.length > 0) {
      selectedLabelId.value = labels.value[0].id;
    } else {
      ElMessage.warning('Сначала создайте класс разметки');
      return;
    }
  }
  
  const stage = e.target.getStage();
  const pointerPos = stage.getRelativePointerPosition();
  const imgX = pointerPos.x;
  const imgY = pointerPos.y;
  const isRightClick = e.evt.button === 2;
  
  if (currentMode.value === 'box') {
    // Only allow left click for box drawing
    if (isRightClick) return;
    isDrawingBox.value = true;
    startBoxPoint.value = { x: imgX, y: imgY };
    drawingBox.value = { x: imgX, y: imgY, width: 0, height: 0 };
  } else if (currentMode.value === 'sam2') {
    // Left click = current type, Right click = always negative
    const promptLabel = isRightClick ? 0 : currentPromptType.value;
    console.log('SAM2.1 Prompt:', isRightClick ? 'Negative (Right Click)' : 'Current Type', 'at:', { imgX, imgY });
    points.value.push({ x: imgX, y: imgY, label: promptLabel });
    await getPrediction();
  } else if (currentMode.value === 'edit') {
     if (e.target === stage || e.target.name() === 'imageBg') {
        selectedAnnotationId.value = null;
     }
  }
}

function handleContextMenu(e: any) {
  e.evt.preventDefault();
}

function handleCanvasMouseMove(e: any) {
  if (currentMode.value === 'box' && isDrawingBox.value && startBoxPoint.value && drawingBox.value) {
    const stage = e.target.getStage();
    const pointerPos = stage.getRelativePointerPosition();
    const imgX = pointerPos.x;
    const imgY = pointerPos.y;
    
    drawingBox.value.width = imgX - startBoxPoint.value.x;
    drawingBox.value.height = imgY - startBoxPoint.value.y;
  }
}

async function handleCanvasMouseUp(e: any) {
  if (e.evt.button === 1) {
    stageConfig.value.draggable = false;
    return;
  }
  if (currentMode.value === 'box' && isDrawingBox.value && drawingBox.value) {
    isDrawingBox.value = false;
    
    let { x, y, width, height } = drawingBox.value;
    if (width < 0) { x += width; width = Math.abs(width); }
    if (height < 0) { y += height; height = Math.abs(height); }
    
    if (width > 5 && height > 5) {
      console.log('Box drawn, triggering SAM with box prompt:', { x, y, width, height });
      // Clear previous points and polygon when a new box is drawn to focus on the box
      points.value = [];
      polygon.value = [];
      
      // Trigger SAM prediction with box
      await getPrediction({ x, y, width, height });
    }
    drawingBox.value = null;
    startBoxPoint.value = null;
  }
}



async function getPrediction(activeBox: any = null) {
  if (points.value.length === 0 && !activeBox) return;
  
  try {
    const payload: any = {
      image_id: currentImage.value.id,
      model_id: 1, 
      use_previous_logits: true
    };
    
    if (points.value.length > 0) {
      payload.points = points.value;
    }
    
    if (activeBox) {
      payload.boxes = [{
        x1: activeBox.x,
        y1: activeBox.y,
        x2: activeBox.x + activeBox.width,
        y2: activeBox.y + activeBox.height
      }];
    }
    
    console.log('Sending predict request:', payload);
    const res = await mlApi.predict(payload);
    
    if (res && res.mask_polygon) {
      polygon.value = res.mask_polygon;
    }
  } catch (err: any) {
    console.error('SAM2.1 Error:', err);
    const msg = err.response?.data?.detail || err.message || 'Ошибка умной разметки';
    ElMessage.error(`Ошибка умной разметки: ${msg}`);
  }
}

async function saveAnnotation() {
  if (polygon.value.length === 0) return;
  
  if (!selectedLabelId.value) {
    ElMessage.info('Пожалуйста, укажите название класса для нового объекта');
    openNewLabelDialog(true); // true means it's part of an auto-save flow
    return;
  }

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
    // Clear points after saving, as requested by the user
    clearPoints();
  } catch (err) {
    ElMessage.error('Не удалось сохранить');
  }
}

const pendingBoxGeom = ref<any>(null);

async function saveBoxAnnotation(geom: any) {
  if (!selectedLabelId.value) {
    pendingBoxGeom.value = geom;
    ElMessage.info('Пожалуйста, укажите название класса для нового бокса');
    openNewLabelDialog(true);
    return;
  }
  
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
    pendingBoxGeom.value = null;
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
  const newX = e.target.x();
  const newY = e.target.y();
  
  if (annot.type.toLowerCase() === 'polygon' && (annot.geometry as any).points) {
    const newPoints = [...(annot.geometry as any).points];
    newPoints[index] = [newX, newY];
    
    // local update
    const annotIndex = savedAnnotations.value.findIndex(a => a.id === annot.id);
    if (annotIndex !== -1) {
      savedAnnotations.value[annotIndex].geometry = {
        ...(savedAnnotations.value[annotIndex].geometry as any),
        points: newPoints
      };
    }
    
    // server update
    try {
      await annotationsAPI.update(annot.id, { 
        geometry: { 
          ...(annot.geometry as any),
          points: newPoints 
        } 
      });
    } catch (err: any) {
      console.error('Update error:', err);
      ElMessage.error('Ошибка сохранения: ' + (err.response?.data?.detail || err.message));
    }
  }
}

function getLabelColor(labelId: number | undefined) {
  if (!labelId) return '#409EFF';
  const l = labels.value.find(x => x.id === labelId);
  return l ? l.color : '#409EFF';
}

async function startTracking() {
  try {
    isTracking.value = true;
    let trackingPrompts = [];
    
    // 1. Get all existing annotations for this dataset to use as multi-frame prompts
    const allAnnots = await annotationsAPI.getByDataset(datasetId);
    const imageIdToIndex = new Map(images.value.map((img, idx) => [img.id, idx]));
    
    // Group existing annotations by frame
    for (const annot of allAnnots) {
      const frameIdx = imageIdToIndex.get(annot.image_id);
      if (frameIdx === undefined) continue;
      
      if (annot.type.toLowerCase() === 'bbox') {
        const geom = annot.geometry as any;
        trackingPrompts.push({
          frame_idx: frameIdx,
          box: [geom.x, geom.y, geom.x + geom.width, geom.y + geom.height],
          obj_id: annot.id,
          label_id: annot.label_id
        });
      } else if (annot.type.toLowerCase() === 'polygon') {
        const geom = annot.geometry as any;
        const pts = geom.points;
        if (pts && pts.length > 0) {
          trackingPrompts.push({
            frame_idx: frameIdx,
            polygon: pts,
            obj_id: annot.id,
            label_id: annot.label_id
          });
        }
      }
    }

    // 2. Add current temporary points (active SAM2.1 session) if they exist
    if (points.value.length > 0 || (currentMode.value === 'box' && drawingBox.value)) {
      if (!selectedLabelId.value) {
        ElMessage.warning('Сначала выберите класс для активных точек или бокса');
        isTracking.value = false;
        return;
      }
      
      let promptObj: any = {
        frame_idx: currentImageIndex.value,
        obj_id: Math.floor(Math.random() * 1000000) + 10000,
        label_id: selectedLabelId.value
      };
      
      if (points.value.length > 0) {
        promptObj.points = points.value.map(p => [p.x, p.y]);
        promptObj.labels = points.value.map(p => p.label);
      } else if (drawingBox.value) {
        let { x, y, width, height } = drawingBox.value;
        if (width < 0) { x += width; width = Math.abs(width); }
        if (height < 0) { y += height; height = Math.abs(height); }
        promptObj.box = [x, y, x + width, y + height];
      }
      
      trackingPrompts.push(promptObj);
    }

    if (trackingPrompts.length === 0) {
      return ElMessage.warning('Сначала разметьте объект (точками умной разметки или сохраните хотя бы один Box)');
    }
    
    // Sort prompts by frame index (SAM2.1 prefers this)
    trackingPrompts.sort((a, b) => a.frame_idx - b.frame_idx);

    const response = await mlApi.track({
      dataset_id: datasetId,
      model_id: 1, 
      prompts: trackingPrompts,
      start_frame_idx: currentImageIndex.value
    });
    
    trackingJobId.value = response.job_id;
    trackingProgressDialog.value = true;
    trackingProgress.value = 0;
    trackingStatus.value = 'pending';
    pollTrackingProgress();
    
    clearPoints();
  } catch (err) {
    console.error('Track error:', err);
    ElMessage.error('Ошибка запуска трекинга');
  } finally {
    isTracking.value = false;
  }
}

async function pollTrackingProgress() {
  if (!trackingJobId.value) return;
  
  try {
    const progress = await analysisAPI.jobs.getProgress(trackingJobId.value);
    trackingProgress.value = progress.progress_percentage;
    trackingStatus.value = progress.status;
    trackingAction.value = progress.current_action ?? null;
    
    if (progress.status === 'completed' || progress.status === 'failed') {
      if (progress.status === 'completed') {
        ElMessage.success('Трекинг успешно завершен!');
        // Refresh annotations for current image
        loadAnnotations(currentImage.value.id);
      } else {
        ElMessage.error('Ошибка при выполнении трекинга');
      }
      setTimeout(() => {
        trackingProgressDialog.value = false;
        trackingJobId.value = null;
      }, 2000);
      return;
    }
    
    trackingPollTimer = setTimeout(pollTrackingProgress, 1000);
  } catch (err) {
    console.error('Error polling tracking progress', err);
    trackingPollTimer = setTimeout(pollTrackingProgress, 2000);
  }
}

const isAutoLabeling = ref(false);

async function openAutoLabelDialog() {
  try {
    isAutoLabeling.value = true;
    const modelsResponse = await analysisAPI.models.getAll({ model_type: 'detection' });
    availableYoloModels.value = modelsResponse.filter(m => m.name !== 'sam2_hiera_large' && m.name !== 'sam2');
    
    if (availableYoloModels.value.length === 0) {
      ElMessage.warning('Модели YOLO не найдены. Обучите модель на вкладке Export.');
      return;
    }
    
    // Default to newest model
    availableYoloModels.value.sort((a, b) => b.id - a.id);
    selectedAutoLabelModelId.value = availableYoloModels.value[0].id;
    showAutoLabelDialog.value = true;
  } catch (e) {
    ElMessage.error('Ошибка загрузки моделей');
  } finally {
    isAutoLabeling.value = false;
  }
}

async function confirmAutoLabel() {
  if (!selectedAutoLabelModelId.value) return;
  try {
    showAutoLabelDialog.value = false;
    isAutoLabeling.value = true;
    
    const response = await analysisAPI.autoAnnotate({
      dataset_id: datasetId,
      model_id: selectedAutoLabelModelId.value
    });
    
    trackingJobId.value = response.id;
    trackingProgressDialog.value = true;
    trackingProgress.value = 0;
    trackingStatus.value = 'pending';
    trackingAction.value = 'Запуск YOLO...';
    pollTrackingProgress(); 
  } catch (e) {
    ElMessage.error('Ошибка запуска авторазметки');
  } finally {
    isAutoLabeling.value = false;
  }
}


function clearPoints() {
  points.value = [];
  polygon.value = [];
}

function prevImage() {
  if (currentImageIndex.value > 0) {
    currentImageIndex.value--;
    loadImage(currentImage.value.file_path, currentImage.value.id);
  }
}

function nextImage() {
  if (currentImageIndex.value < images.value.length - 1) {
    currentImageIndex.value++;
    loadImage(currentImage.value.file_path, currentImage.value.id);
  }
}

function handleKeyDown(e: KeyboardEvent) {
  // console.log('KeyDown:', e.code, e.key);
  
  // Prevent if target is input
  if (e.target instanceof HTMLInputElement || e.target instanceof HTMLTextAreaElement) return;

  if (e.key === 'Escape') {
      clearPoints();
      selectedAnnotationId.value = null;
  }
  if (e.key === 'Delete' || e.key === 'Backspace') {
      deleteSelectedAnnotation();
  }
  
  // Use e.code to be layout-independent + e.key for fallback/cyrillic
  if (e.code === 'KeyQ' || e.key === 'q' || e.key === 'Q' || e.key === 'й' || e.key === 'Й') {
    currentMode.value = 'sam2';
    currentPromptType.value = 1;
    // console.log('Switched to SAM2.1 Positive Mode');
  }
  if (e.code === 'KeyW' || e.key === 'w' || e.key === 'W' || e.key === 'ц' || e.key === 'Ц') {
    currentMode.value = 'sam2';
    currentPromptType.value = 0;
    // console.log('Switched to SAM2.1 Negative Mode');
  }
  
  if (e.code === 'KeyA' || e.key === 'a' || e.key === 'A' || e.key === 'ArrowLeft' || e.key === 'ф' || e.key === 'Ф') {
      prevImage();
  }
  if (e.code === 'KeyD' || e.key === 'd' || e.key === 'D' || e.key === 'ArrowRight' || e.key === 'в' || e.key === 'В') {
      nextImage();
  }
  
  if (e.code === 'KeyS' || e.key === 's' || e.key === 'S' || e.key === 'ы' || e.key === 'Ы') {
      saveAnnotation();
  }
  if (e.code === 'KeyF' || e.key === 'f' || e.key === 'F' || e.key === 'а' || e.key === 'А') {
      clearPoints();
  }
  
  // 1-9 hotkeys for label selection
  if (e.key >= '1' && e.key <= '9') {
      const idx = parseInt(e.key) - 1;
      if (labels.value && idx >= 0 && idx < labels.value.length) {
          selectedLabelId.value = labels.value[idx].id;
      }
  }
}

// Label Management
const showLabelDialog = ref(false);
const editingLabelId = ref<number | null>(null);
const isAutoFlow = ref(false);
const labelForm = ref({ name: '', color: '#409EFF' });
const predefineColors = ['#ff4500', '#ff8c00', '#ffd700', '#90ee90', '#00ced1', '#1e90ff', '#c71585', '#409EFF', '#67C23A', '#E6A23C', '#F56C6C'];

function getUniqueColor() {
  const usedColors = new Set(labels.value.map(l => l.color?.toLowerCase()));
  const availableColors = predefineColors.filter(c => !usedColors.has(c.toLowerCase()));
  if (availableColors.length > 0) {
    return availableColors[Math.floor(Math.random() * availableColors.length)];
  }
  return '#' + Math.floor(Math.random()*16777215).toString(16).padStart(6, '0');
}

function openNewLabelDialog(autoFlow = false) {
  editingLabelId.value = null;
  labelForm.value = { name: '', color: getUniqueColor() };
  isAutoFlow.value = autoFlow;
  showLabelDialog.value = true;
}

function openEditLabelDialog(label: any) {
  editingLabelId.value = label.id;
  labelForm.value = { name: label.name, color: label.color || '#409EFF' };
  isAutoFlow.value = false;
  showLabelDialog.value = true;
}

async function handleDeleteLabel(label: any) {
  try {
    await ElMessageBox.confirm(`Удалить класс "${label.name}"? Это также удалит все связанные аннотации.`, 'Удаление класса', { type: 'warning' });
    await labelsAPI.delete(label.id);
    labels.value = labels.value.filter(l => l.id !== label.id);
    if (selectedLabelId.value === label.id) {
      selectedLabelId.value = labels.value.length > 0 ? labels.value[0].id : null;
    }
    ElMessage.success('Класс удален');
    if (currentImage.value?.id) {
      await loadAnnotations(currentImage.value.id);
    }
  } catch (e) {
    // User cancelled
  }
}

async function handleSaveLabel() {
  if (!labelForm.value.name) return ElMessage.warning('Введите название класса');
  try {
    if (editingLabelId.value) {
      const updated = await labelsAPI.update(editingLabelId.value, labelForm.value);
      const index = labels.value.findIndex(l => l.id === editingLabelId.value);
      if (index !== -1) labels.value[index] = updated;
      ElMessage.success('Класс обновлен');
    } else {
      const newLabel = await labelsAPI.create({
        ...labelForm.value,
        dataset_id: datasetId
      });
      ElMessage.success('Класс добавлен');
      labels.value.push(newLabel);
      selectedLabelId.value = newLabel.id;
    }
    showLabelDialog.value = false;
    
    // If we were in the middle of saving (only for new labels), trigger save again
    if (isAutoFlow.value && !editingLabelId.value) {
      isAutoFlow.value = false;
      if (polygon.value.length > 0) {
        saveAnnotation();
      } else if (pendingBoxGeom.value) {
        saveBoxAnnotation(pendingBoxGeom.value);
      }
    }
  } catch (e) {
    console.error(e);
    ElMessage.error('Ошибка сохранения класса');
  }
}

const skipDeleteConfirm = ref(false);


async function deleteCurrentImage() {
  if (!currentImage.value) return;
  
  try {
    if (!skipDeleteConfirm.value) {
      let localSkipValue = false;
      const DeleteMessage = defineComponent({
        setup() {
          const checked = ref(false);
          return () => h('div', null, [
            h('p', null, 'Вы уверены, что хотите удалить этот кадр из датасета? Это действие необратимо.'),
            h(ElCheckbox, {
              modelValue: checked.value,
              'onUpdate:modelValue': (val: any) => { 
                checked.value = val; 
                localSkipValue = val; 
              },
              style: 'margin-top: 10px;'
            }, () => 'Больше не спрашивать')
          ])
        }
      });

      await ElMessageBox({
        title: 'Удаление кадра',
        message: h(DeleteMessage),
        showCancelButton: true,
        confirmButtonText: 'Удалить',
        cancelButtonText: 'Отмена',
        type: 'warning',
      });
      
      if (localSkipValue) {
        skipDeleteConfirm.value = true;
      }
    }
    
    await imagesAPI.delete(currentImage.value.id);
    ElMessage.success('Кадр удален');
    
    // Remove from local array
    images.value.splice(currentImageIndex.value, 1);
    
    if (images.value.length === 0) {
      // No more images, go back
      window.location.href = '/datasets';
    } else {
      // Adjust index if we deleted the last one
      if (currentImageIndex.value >= images.value.length) {
        currentImageIndex.value = images.value.length - 1;
      }
      loadImage(currentImage.value.file_path, currentImage.value.id);
    }
  } catch (e: any) {
    if (e !== 'cancel') {
      ElMessage.error('Не удалось удалить кадр');
    }
  }
}
</script>

<template>
  <div class="editor-layout" v-loading="loading">
    
    <!-- Central Canvas Area -->
    <div class="main-workarea">
      <div class="workarea-header">
        <div class="flex items-center justify-between w-full px-5 py-2">
          <div class="flex items-center">
            <el-button :icon="Back" circle class="mr-4" @click="$router.push('/datasets')" />
            <h1 class="text-lg font-bold mr-3">{{ dataset?.name || 'Загрузка...' }}</h1>
            <el-tag :type="isSequence ? 'warning' : 'success'" size="small">
              {{ isSequence ? 'Видео' : 'Картинки' }}
            </el-tag>
          </div>
          <div class="flex items-center text-xs text-gray-400" v-if="currentImage">
            <el-button size="small" :icon="ArrowLeft" @click="prevImage" :disabled="currentImageIndex === 0" circle class="mr-2" />
            Кадр: {{ currentImageIndex + 1 }} / {{ images.length }} | {{ currentImage.original_filename }}
            <el-button size="small" :icon="ArrowRight" @click="nextImage" :disabled="currentImageIndex === images.length - 1" circle class="ml-2" />
            <el-button size="small" type="danger" :icon="Delete" @click="deleteCurrentImage" circle class="ml-4" title="Удалить кадр" />
          </div>
        </div>
      </div>
      <div class="canvas-toolbar flex flex-wrap gap-2 items-center">
        <el-radio-group v-model="currentMode" size="large">
          <el-radio-button label="sam2">Умная разметка</el-radio-button>
          <el-radio-button label="box">Box (BBox)</el-radio-button>
        </el-radio-group>

        <el-radio-group v-model="currentPromptType" size="small" v-if="currentMode === 'sam2'" class="ml-4">
          <el-radio-button :label="1">
            <el-icon><CirclePlus /></el-icon> + (Q)
          </el-radio-button>
          <el-radio-button :label="0">
            <el-icon><Remove /></el-icon> - (W)
          </el-radio-button>
        </el-radio-group>
        
        <div class="flex gap-2 ml-auto items-center">
          <el-button v-if="currentMode === 'edit'" type="danger" size="small" :icon="Delete" :disabled="!selectedAnnotationId" @click="deleteSelectedAnnotation">Удалить</el-button>
          <el-button type="info" size="small" :icon="Delete" @click="clearPoints">Сброс точек</el-button>
          <el-button v-if="currentMode === 'sam2' || currentMode === 'box'" type="success" size="small" :icon="Check" @click="saveAnnotation">Сохранить объекты</el-button>
          
          <el-button 
            v-if="isSequence && (currentMode === 'sam2' || currentMode === 'box')" 
            type="warning" 
            size="small" 
            :icon="VideoPlay" 
            @click="startTracking" 
            :loading="isTracking"
          >
            Разметить на следующих кадрах
          </el-button>
          
          <el-button 
            v-if="isSequence" 
            type="primary" 
            size="small" 
            @click="openAutoLabelDialog" 
            :loading="isAutoLabeling"
          >
            Авто-разметка
          </el-button>
        </div>
      </div>

      <div id="canvas-container" class="canvas-container">
        <v-stage 
          ref="stage" 
          :config="{...stageConfig, scale: {x: stageConfig.scale, y: stageConfig.scale}}"
          @wheel="handleWheel"
          @mousedown="handleCanvasMouseDown"
          @mousemove="handleCanvasMouseMove"
          @mouseup="handleCanvasMouseUp"
          @contextmenu="handleContextMenu"
          @dragend="(e: any) => { stageConfig.x = e.target.x(); stageConfig.y = e.target.y(); }"
        >
          <v-layer>
            <!-- Image Background -->
            <v-image v-if="imageObj" name="imageBg" :config="{ image: imageObj }" />
            
            <!-- SAVED ANNOTATIONS -->
            <template v-for="annot in savedAnnotations" :key="annot.id">
                <!-- Polygon -->
                <v-line 
                  v-if="annot.type.toLowerCase() === 'polygon' && (annot.geometry as any).points"
                  @click="handleShapeClick(annot.id)"
                  :config="{
                    points: (annot.geometry as any).points.flatMap((p: any) => [p[0], p[1]]),
                    fill: getLabelColor(annot.label_id) + '40',
                    stroke: getLabelColor(annot.label_id),
                    strokeWidth: (selectedAnnotationId === annot.id ? 3 : 2) / stageConfig.scale,
                    closed: true,
                    listening: currentMode === 'edit',
                    draggable: false
                  }" 
                />
                
                <!-- Box -->
                <v-rect
                  v-if="annot.type.toLowerCase() === 'bbox' && (annot.geometry as any).width"
                  @click="handleShapeClick(annot.id)"
                  :config="{
                    x: (annot.geometry as any).x,
                    y: (annot.geometry as any).y,
                    width: (annot.geometry as any).width,
                    height: (annot.geometry as any).height,
                    fill: getLabelColor(annot.label_id) + '40',
                    stroke: getLabelColor(annot.label_id),
                    strokeWidth: (selectedAnnotationId === annot.id ? 3 : 2) / stageConfig.scale,
                    listening: currentMode === 'edit'
                  }"
                />
                
                <!-- Anchors for selected polygon -->
                <template v-if="currentMode === 'edit' && selectedAnnotationId === annot.id && annot.type.toLowerCase() === 'polygon'">
                   <v-circle
                      v-for="(pt, idx) in (annot.geometry as any).points"
                      :key="idx"
                      :config="{
                         x: pt[0],
                         y: pt[1],
                         radius: 4 / stageConfig.scale,
                         fill: '#fff',
                         stroke: getLabelColor(annot.label_id),
                         strokeWidth: 2 / stageConfig.scale,
                         draggable: true
                      }"
                      @dragend="(e: any) => handleAnchorDragEnd(e, annot, idx)"
                   />
                </template>
            </template>

            <!-- Preview Mask -->
            <v-line 
              v-if="polygon.length > 0"
              :config="{
                points: polygon.flatMap(p => [p[0], p[1]]),
                fill: (selectedLabelId ? getLabelColor(selectedLabelId) : '#409EFF') + '60',
                stroke: selectedLabelId ? getLabelColor(selectedLabelId) : '#409EFF',
                strokeWidth: 3 / stageConfig.scale,
                closed: true,
                listening: false
              }" 
            />
            
            <!-- Drawing Box Preview -->
            <v-rect
              v-if="currentMode === 'box' && drawingBox"
              :config="{
                 x: drawingBox.x,
                 y: drawingBox.y,
                 width: drawingBox.width,
                 height: drawingBox.height,
                 fill: getLabelColor(selectedLabelId ?? undefined) + '40',
                 stroke: getLabelColor(selectedLabelId ?? undefined),
                 strokeWidth: 2 / stageConfig.scale
              }"
            />
            
            <!-- Prompt Points -->
            <template v-for="(p, i) in points" :key="'p-'+i">
              <v-circle 
                :config="{
                  x: p.x,
                  y: p.y,
                  radius: 4 / stageConfig.scale,
                  fill: p.label === 1 ? '#67C23A' : '#F56C6C',
                  stroke: '#ffffff',
                  strokeWidth: 1.2 / stageConfig.scale
                }"
              />
              <v-circle 
                :config="{
                  x: p.x,
                  y: p.y,
                  radius: 1.5 / stageConfig.scale,
                  fill: '#ffffff'
                }"
              />
            </template>
          </v-layer>
        </v-stage>
      </div>
    </div>

    <!-- Right Sidebar: Labels & Objects -->
    <div class="sidebar right-sidebar">
      <div class="sidebar-section mb-6">
        <h3 class="section-title">
          <el-icon class="mr-2"><Collection /></el-icon> Объекты ({{ savedAnnotations.length }})
        </h3>
        <div class="objects-list custom-scrollbar">
          <div 
            v-for="annot in savedAnnotations" 
            :key="annot.id"
            :class="['object-item', { selected: selectedAnnotationId === annot.id }]"
            @click="selectedAnnotationId = annot.id; currentMode = 'edit'"
          >
            <div class="flex items-center justify-between w-full">
              <div class="flex items-center overflow-hidden">
                <div class="color-dot mr-2" :style="{ backgroundColor: getLabelColor(annot.label_id) }"></div>
                <span class="truncate text-xs">{{ labels.find(l => l.id === annot.label_id)?.name || 'Нет класса' }}</span>
              </div>
              <div class="flex gap-1">
                <span class="text-[10px] text-gray-500 uppercase">{{ annot.type }}</span>
                <el-button 
                  type="danger" 
                  link 
                  size="small" 
                  class="ml-1 px-0" 
                  @click.stop="selectedAnnotationId = annot.id; deleteSelectedAnnotation()"
                >
                  <el-icon><Delete /></el-icon>
                </el-button>
              </div>
            </div>
          </div>
          <div v-if="savedAnnotations.length === 0" class="text-center py-4 text-gray-500 text-xs">
            Нет объектов на кадре
          </div>
        </div>
      </div>

      <div class="sidebar-section">
        <h3 class="section-title">
          <el-icon class="mr-2"><Operation /></el-icon> Классы
        </h3>
        <div class="labels-list custom-scrollbar">
          <div 
            v-for="label in labels" 
            :key="label.id"
            :class="['label-item', { selected: selectedLabelId === label.id }]"
            @click="selectedLabelId = label.id"
          >
            <div class="flex items-center flex-1 overflow-hidden">
              <div class="color-dot mr-2" :style="{ backgroundColor: label.color }"></div>
              <span class="truncate">{{ label.name }}</span>
            </div>
            <div class="flex gap-1" v-if="selectedLabelId === label.id">
              <el-button type="primary" link size="small" class="px-0" @click.stop="openEditLabelDialog(label)">
                <el-icon><Edit /></el-icon>
              </el-button>
              <el-button type="danger" link size="small" class="px-0 ml-1" @click.stop="handleDeleteLabel(label)">
                <el-icon><Delete /></el-icon>
              </el-button>
            </div>
          </div>
          
          <el-button class="mt-3 w-full" size="small" plain @click="openNewLabelDialog(false)">
            + Добавить класс
          </el-button>
        </div>
      </div>
      
      <div class="shortcut-info mt-auto pt-4 border-t border-gray-800">
        <p class="text-xs text-gray-500 mb-2"><b>Горячие клавиши:</b></p>
        <p class="text-xs text-gray-400">A / D - Навигация (Кадры)</p>
        <p class="text-xs text-gray-400">ESC - Сброс / Снятие выделения</p>
        <p class="text-xs text-gray-400">Del - Удалить аннотацию</p>
        <p class="text-xs text-gray-400">Q / W - Тип точки (+/-)</p>
      </div>
    </div>

    <!-- New/Edit Label Dialog -->
    <el-dialog 
      v-model="showLabelDialog" 
      :title="editingLabelId ? 'Редактировать класс' : 'Добавить класс'" 
      width="400px"
      :show-close="!isAutoFlow"
      :close-on-click-modal="!isAutoFlow"
      :close-on-press-escape="!isAutoFlow"
    >
      <el-form :model="labelForm" label-position="top" @submit.prevent="handleSaveLabel">
        <el-form-item label="Название класса" required>
          <el-input v-model="labelForm.name" placeholder="Напр. Машина, Пешеход..." autofocus />
        </el-form-item>
        <el-form-item label="Цвет">
          <el-color-picker v-model="labelForm.color" :predefine="predefineColors" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button v-if="!isAutoFlow" @click="showLabelDialog = false">Отмена</el-button>
        <el-button type="primary" @click="handleSaveLabel">{{ editingLabelId ? 'Сохранить' : 'Создать' }}</el-button>
      </template>
    </el-dialog>

    <!-- Auto Label Model Selection Dialog -->
    <el-dialog v-model="showAutoLabelDialog" title="Выбор модели" width="400px">
      <div class="mb-4 text-gray-600">
        Выберите модель YOLO для автоматической разметки всех кадров.
      </div>
      <el-form label-position="top">
        <el-form-item label="Модель">
          <el-select v-model="selectedAutoLabelModelId" class="w-full">
            <el-option
              v-for="model in availableYoloModels"
              :key="model.id"
              :label="model.display_name"
              :value="model.id"
            />
          </el-select>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showAutoLabelDialog = false">Отмена</el-button>
        <el-button type="primary" @click="confirmAutoLabel">Запустить</el-button>
      </template>
    </el-dialog>

    <!-- Tracking Progress Dialog -->
    <el-dialog
      v-model="trackingProgressDialog"
      title="Прогресс трекинга"
      width="400px"
      :close-on-click-modal="false"
      :close-on-press-escape="false"
      :show-close="false"
    >
      <div class="text-center py-4">
        <el-progress 
          type="dashboard" 
          :percentage="trackingProgress" 
          :status="trackingStatus === 'completed' ? 'success' : trackingStatus === 'failed' ? 'exception' : ''" 
        />
        <p class="mt-4 text-gray-400">
          {{ trackingAction || (trackingStatus === 'running' ? 'Подготовка к обработке...' : trackingStatus === 'pending' ? 'Ожидание очереди...' : trackingStatus === 'completed' ? 'Успешно завершено!' : 'Ошибка выполнения!') }}
        </p>
      </div>
    </el-dialog>
  </div>
</template>

<style scoped>
.editor-layout {
  display: flex;
  height: calc(100vh - 60px);
  background: #ffffff;
  color: #1f2937;
  overflow: hidden;
  font-family: 'Inter', sans-serif;
}

.main-workarea {
  flex: 1;
  display: flex;
  flex-direction: column;
  position: relative;
  background: #f0f2f5;
}

.workarea-header {
  background: #ffffff;
  border-bottom: 1px solid #e5e7eb;
}

.canvas-toolbar {
  height: 50px;
  background: #ffffff;
  display: flex;
  align-items: center;
  padding: 0 20px;
  border-bottom: 1px solid #e5e7eb;
  box-shadow: 0 2px 8px rgba(0,0,0,0.05);
  z-index: 10;
}

.canvas-container {
  flex: 1;
  display: flex;
  justify-content: center;
  align-items: center;
  background-image: 
    linear-gradient(45deg, #e5e7eb 25%, transparent 25%),
    linear-gradient(-45deg, #e5e7eb 25%, transparent 25%),
    linear-gradient(45deg, transparent 75%, #e5e7eb 75%),
    linear-gradient(-45deg, transparent 75%, #e5e7eb 75%);
  background-size: 20px 20px;
  background-position: 0 0, 0 10px, 10px 10px, 10px 0;
  overflow: hidden;
  min-width: 0;
  min-height: 0;
}

/* Sidebar Styling */
.sidebar {
  width: 280px;
  background: #ffffff;
  padding: 0;
  display: flex;
  flex-direction: column;
  border-left: 1px solid #e5e7eb;
  z-index: 20;
  box-shadow: -2px 0 10px rgba(0,0,0,0.03);
}

.sidebar-section {
  padding: 18px 15px;
  display: flex;
  flex-direction: column;
  max-height: 45%;
}

.section-title {
  font-size: 0.75rem;
  font-weight: 700;
  color: #9ca3af;
  text-transform: uppercase;
  letter-spacing: 0.5px;
  margin-bottom: 12px;
  display: flex;
  align-items: center;
}

.custom-scrollbar {
  overflow-y: auto;
  flex: 1;
  padding-right: 4px;
}

.custom-scrollbar::-webkit-scrollbar {
  width: 4px;
}

.custom-scrollbar::-webkit-scrollbar-thumb {
  background: #e5e7eb;
  border-radius: 2px;
}

.objects-list, .labels-list {
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.object-item, .label-item {
  padding: 10px 12px;
  border-radius: 8px;
  background: #f9fafb;
  border: 1px solid #f3f4f6;
  cursor: pointer;
  transition: all 0.2s ease;
  display: flex;
  align-items: center;
  color: #374151;
  font-weight: 500;
}

.object-item:hover, .label-item:hover {
  background: #f3f4f6;
  border-color: #e5e7eb;
}

.object-item.selected, .label-item.selected {
  background: rgba(64, 158, 255, 0.08);
  border-color: #409EFF;
  color: #409EFF;
}

.color-dot {
  width: 10px;
  height: 10px;
  border-radius: 50%;
  flex-shrink: 0;
  box-shadow: inset 0 0 0 1px rgba(0,0,0,0.1);
}

.shortcut-info {
  padding: 20px 15px;
  background: #f9fafb;
  border-top: 1px solid #e5e7eb;
  font-size: 0.85rem;
  color: #6b7280;
  line-height: 1.6;
}
</style>
