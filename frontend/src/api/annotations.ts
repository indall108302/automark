import { get, post, patch, del } from './client'
import type { Annotation, CreateAnnotationRequest } from '@/types/annotation'

export const annotationsAPI = {
  // Get annotations by image
  getByImage: (imageId: number) =>
    get<Annotation[]>(`/annotations/image/${imageId}`),

  // Get annotations by dataset
  getByDataset: (datasetId: number, params?: any) =>
    get<Annotation[]>(`/annotations/datasets/${datasetId}/all`, params),

  // Get single annotation
  getById: (id: number) =>
    get<Annotation>(`/annotations/${id}`),

  // Create annotation
  create: (data: CreateAnnotationRequest) =>
    post<Annotation>('/annotations/', data),

  // Update annotation
  update: (id: number, data: Partial<CreateAnnotationRequest>) =>
    patch<Annotation>(`/annotations/${id}`, data),

  // Delete annotation
  delete: (id: number) =>
    del<void>(`/annotations/${id}`),

  // Bulk delete
  bulkDelete: (ids: number[]) =>
    post<void>('/annotations/bulk-delete', { annotation_ids: ids }),
}
