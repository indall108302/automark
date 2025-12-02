import { get, post } from './client'
import type {
  MLModel,
  AutoAnnotateRequest,
  AnalysisJob,
  AnalysisJobProgress
} from '@/types/analysis'
import type { PaginationParams } from '@/types/common'

export const analysisAPI = {
  // ML Models
  models: {
    getAll: (params?: PaginationParams & { model_type?: string; active_only?: boolean }) =>
      get<MLModel[]>('/ml-models/', params),

    getById: (id: number) =>
      get<MLModel>(`/ml-models/${id}`),
  },

  // Auto-annotation
  autoAnnotate: (data: AutoAnnotateRequest) =>
    post<AnalysisJob>('/analysis/auto-annotate', data),

  // Jobs
  jobs: {
    getAll: (params?: PaginationParams & { status?: string }) =>
      get<AnalysisJob[]>('/analysis/jobs', params),

    getById: (id: number) =>
      get<AnalysisJob>(`/analysis/jobs/${id}`),

    getProgress: (id: number) =>
      get<AnalysisJobProgress>(`/analysis/jobs/${id}/progress`),

    cancel: (id: number) =>
      post<void>(`/analysis/jobs/${id}/cancel`),
  },
}
