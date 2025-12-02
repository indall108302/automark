export const APP_NAME = import.meta.env.VITE_APP_TITLE || 'AutoMark'
export const APP_VERSION = import.meta.env.VITE_APP_VERSION || '1.0.0'
export const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || '/api/v1'

// Pagination
export const DEFAULT_PAGE_SIZE = 20
export const PAGE_SIZE_OPTIONS = [10, 20, 50, 100]

// File upload
export const MAX_FILE_SIZE = 50 * 1024 * 1024 // 50MB
export const ALLOWED_IMAGE_TYPES = ['image/jpeg', 'image/png', 'image/webp', 'image/bmp']

// Annotation types
export const ANNOTATION_TYPES = {
  BBOX: 'bbox',
  POLYGON: 'polygon',
  KEYPOINTS: 'keypoints',
  MASK: 'mask',
} as const

// Task statuses
export const TASK_STATUSES = {
  NEW: 'new',
  IN_PROGRESS: 'in_progress',
  REVIEW: 'review',
  COMPLETED: 'completed',
  REJECTED: 'rejected',
  CANCELLED: 'cancelled',
} as const

// Export formats
export const EXPORT_FORMATS = {
  COCO: 'coco',
  YOLO: 'yolo',
  PASCAL_VOC: 'pascal_voc',
  CSV: 'csv',
} as const
