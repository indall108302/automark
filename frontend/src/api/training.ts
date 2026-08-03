import { get, post } from './client'

export interface TrainingJob {
  id: number
  dataset_id: number
  status: 'pending' | 'exporting' | 'training' | 'completed' | 'failed' | 'cancelled'
  model_name: string
  epochs: number
  progress: number
  current_epoch: number
  weights_path?: string
  onnx_path?: string
  metrics?: any
  error_message?: string
  created_at: string
  started_at?: string
  completed_at?: string
}

export const trainingAPI = {
  create: (data: any) => post<TrainingJob>('/training/', data),
  
  getByDataset: (datasetId: number) => get<TrainingJob[]>(`/training/dataset/${datasetId}`),
  
  getById: (id: number) => get<TrainingJob>(`/training/${id}`),
  
  getDownloadUrl: (jobId: number, format: 'pt' | 'onnx') => {
    const baseUrl = import.meta.env.VITE_API_BASE_URL
    return `${baseUrl}/training/${jobId}/download/${format}`
  },
  
  getChartUrl: (jobId: number, chartName: string) => {
    const baseUrl = import.meta.env.VITE_API_BASE_URL
    return `${baseUrl}/training/${jobId}/chart/${chartName}`
  },
  
  autoLabel: (datasetId: number) => 
    post<{ id: number; celery_task_id: string }>(`/training/auto-label/${datasetId}`, {}),
    
  registerModel: (jobId: number) => 
    post<{ status: string; model_id?: number }>(`/training/${jobId}/register`, {})
}
