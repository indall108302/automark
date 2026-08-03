export type ExportFormat = 'coco' | 'yolo' | 'pascal_voc' | 'csv' | 'labelme'
export type ExportStatus = 'pending' | 'running' | 'completed' | 'failed' | 'cancelled'

export interface DatasetSplit {
  train: number
  val: number
  test: number
}

export interface ExportRequest {
  format: ExportFormat
  dataset_id: number
  task_id?: number
  image_ids?: number[]
  label_ids?: number[]
  annotation_types?: string[]
  include_images?: boolean
  split?: DatasetSplit
  min_area?: number
  include_crowd?: boolean
  save_empty_images?: boolean
  yolo_class_names?: Record<number, string>
  yolo_mode?: string
}

export interface ExportJob {
  id: number
  format: ExportFormat
  status: ExportStatus
  dataset_id: number
  task_id?: number
  parameters: Record<string, any>
  file_path?: string
  file_size?: number
  total_images: number
  total_annotations: number
  export_stats: Record<string, any>
  error_message?: string
  celery_task_id?: string
  created_at: string
  started_at?: string
  completed_at?: string
}

export interface ExportProgress {
  job_id: number
  status: ExportStatus
  progress_percentage: number
  processed_images: number
  total_images: number
}
