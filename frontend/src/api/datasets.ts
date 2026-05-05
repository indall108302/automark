import { get, post, patch, del } from './client'
import type { Dataset, CreateDatasetRequest, UpdateDatasetRequest } from '@/types/dataset'
import type { PaginationParams } from '@/types/common'

export const datasetsAPI = {
  // Get all datasets
  getAll: (params?: PaginationParams) =>
    get<Dataset[]>('/datasets/', params),

  // Get single dataset
  getById: (id: number) =>
    get<Dataset>(`/datasets/${id}`),

  // Create dataset
  create: (data: CreateDatasetRequest) =>
    post<Dataset>('/datasets/', data),

  // Create dataset with file
  createWithFile: async (name: string, description: string, file: File) => {
    const formData = new FormData()
    formData.append('name', name)
    if (description) formData.append('description', description)
    formData.append('file', file)
    
    // Have to bypass the standard post helper because it sends JSON
    const { apiClient } = await import('./client')
    const response = await apiClient.post<Dataset>('/datasets/with-file', formData, {
      headers: {
        'Content-Type': 'multipart/form-data',
      },
    })
    return response.data
  },

  // Update dataset
  update: (id: number, data: UpdateDatasetRequest) =>
    patch<Dataset>(`/datasets/${id}`, data),

  // Delete dataset
  delete: (id: number) =>
    del<void>(`/datasets/${id}`),

  // Get dataset statistics
  getStats: (id: number) =>
    get<any>(`/datasets/${id}/stats`),
}
