import { get, post, del, apiClient } from './client'
import type { Image, ImageUploadResponse } from '@/types/image'
import type { PaginationParams } from '@/types/common'

export const imagesAPI = {
  // Get images by dataset
  getByDataset: (datasetId: number, params?: PaginationParams) =>
    get<Image[]>(`/images/dataset/${datasetId}`, params),

  // Get single image
  getById: (id: number) =>
    get<Image>(`/images/${id}`),

  // Upload images
  upload: async (datasetId: number, files: File[]) => {
    const formData = new FormData()
    files.forEach((file) => {
      formData.append('files', file)
    })

    const response = await apiClient.post<ImageUploadResponse[]>(
      `/datasets/${datasetId}/upload`,
      formData,
      {
        headers: {
          'Content-Type': 'multipart/form-data',
        },
      }
    )
    return response.data
  },

  // Delete image
  delete: (id: number) =>
    del<void>(`/images/${id}`),

  // Get image URL
  getImageUrl: (filePath: string) => {
    const baseUrl = import.meta.env.VITE_API_BASE_URL.replace('/api/v1', '')
    return `${baseUrl}/storage/${filePath}`
  },
}
