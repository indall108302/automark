import { get, post, apiClient } from './client'
import type { ExportRequest, ExportJob, ExportProgress } from '@/types/export'
import type { PaginationParams } from '@/types/common'

export const exportAPI = {
  // Create export
  create: (data: ExportRequest) =>
    post<ExportJob>('/export/', data),

  // Get all exports
  getAll: (params?: PaginationParams & { dataset_id?: number; status?: string }) =>
    get<ExportJob[]>('/export/', params),

  // Get single export
  getById: (id: number) =>
    get<ExportJob>(`/export/${id}`),

  // Get progress
  getProgress: (id: number) =>
    get<ExportProgress>(`/export/${id}/progress`),

  // Download export
  download: async (id: number) => {
    const response = await apiClient.get(`/export/${id}/download`, {
      responseType: 'blob',
    })
    return response.data
  },

  // Cancel export
  cancel: (id: number) =>
    post<void>(`/export/${id}/cancel`),

  // Get supported formats
  getSupportedFormats: () =>
    get<any>('/export/formats/supported'),
}
