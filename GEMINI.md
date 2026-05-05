# Automark 2.0: Система автоматической разметки данных

Система автоматизации разметки изображений и видео (аналог CVAT) с использованием SAM2 и последующим обучением YOLO.

## Технологический стек
- **Backend**: FastAPI, SQLAlchemy (PostgreSQL), Celery + Redis, MinIO (S3 Storage).
- **Frontend**: Vue 3 + Vite + TypeScript + Element Plus + Konva.js.
- **ML Engine**: 
  - **SAM2 (Segment Anything Model 2)**: Интерактивная разметка и видео-трекинг объектов.
  - **YOLO (v8/v11)**: Обучение (Detection & Segmentation).
  - **PyTorch + CUDA**: Ускорение инференса и обучения.
- **Infra**: Docker Compose, NVIDIA Container Toolkit.

## Основные требования и функционал

### 1. Управление данными (Data Management) [IN PROGRESS]
- [x] Настройка хранилища S3 (MinIO).
- [ ] Загрузка видео (MP4, AVI) и извлечение кадров (OpenCV).
- [ ] Группировка данных по проектам и датасетам в БД.

### 2. Автоматическая разметка (Auto-labeling)
- [ ] **Interactive Marking**: Передача кликов/боксов в SAM2 -> получение маски/полигона.
- [ ] **Video Tracking**: Пробрасывание разметки между кадрами видео через SAM2 Video Predictor.
- [ ] **Auto-mask Everything**: Режим автоматической генерации масок для всего кадра.

### 3. Инструментарий разметчика (Editor UI)
- [x] Холст Konva.js для отрисовки Box, Polygon, Mask.
- [x] Инструменты корректировки: перетаскивание точек, удаление, смена классов (через API/руками).
- [x] Быстрая навигация по кадрам (hotkeys).

### 4. Обучение моделей (Training Pipeline)
- [ ] Конвертация аннотаций в форматы YOLO (txt/segment).
- [ ] Запуск обучения YOLO прямо из интерфейса через Celery.
- [ ] Мониторинг метрик обучения.

### 5. Экспорт и Импорт
- [ ] Экспорт в YOLOv8/v11, COCO, Pascal VOC.

## Текущий статус проекта
- [x] Базовая структура Backend и Frontend.
- [x] Интеграция PostgreSQL, Redis, MinIO.
- [x] Менеджер моделей (ModelManager) для кэширования VRAM.
- [x] Базовый инференс SAM2.

## Разработка: Phase 2 (ML Infrastructure)
1. [x] Оптимизация `sam2_inference.py` для Video Tracking.
2. [/] Создание API для интерактивной маскировки (clicks/boxes). (Backend API создано, ожидается интеграция с UI)
3. [x] Реализация фоновой задачи трекинга объектов в видео (Celery).

## Контроль версий
- Все значительные изменения сохраняются в git с комментариями на русском.
- Текущие требования обновляются в GEMINI.md.