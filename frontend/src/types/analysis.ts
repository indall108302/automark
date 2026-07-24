export type AnalysisJobStatus = 'pending' | 'running' | 'completed' | 'failed' | 'cancelled'

export interface MLModel {
  id: number
  name: string
  display_name: string
  description?: string
  model_type: 'detection' | 'segmentation' | 'classification' | 'keypoint'
  framework: 'pytorch' | 'onnx' | 'tensorflow' | 'openvino'
  model_path: string
  config_path?: string
  confidence_threshold: number
  is_active: boolean
  is_default: boolean
  created_at: string
  updated_at?: string
}

export interface AutoAnnotateRequest {
  model_id: number
  dataset_id?: number
  task_id?: number
  image_ids?: number[]
  text_prompt?: string
  box_threshold?: number
  text_threshold?: number
  use_sam?: boolean
  sam_model_id?: number
  label_mapping?: Record<string, number>
  save_bboxes?: boolean
  save_masks?: boolean
  min_mask_area?: number
}

export interface AnalysisJob {
  id: number
  job_type: string
  status: AnalysisJobStatus
  model_id?: number
  dataset_id?: number
  task_id?: number
  parameters: Record<string, any>
  total_items: number
  processed_items: number
  successful_items: number
  failed_items: number
  results: Record<string, any>
  error_message?: string
  celery_task_id?: string
  created_at: string
  started_at?: string
  completed_at?: string
}

export interface AnalysisJobProgress {
  job_id: number
  status: AnalysisJobStatus
  progress_percentage: number
  processed_items: number
  total_items: number
  current_action?: string
  estimated_time_remaining?: number
}
