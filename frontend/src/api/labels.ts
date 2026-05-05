import { get, post, patch, del } from './client'
import type { Label, CreateLabelRequest, UpdateLabelRequest } from '@/types/label'

export const labelsAPI = {
  // Get labels by dataset
  getByDataset: (datasetId: number) =>
    get<Label[]>(`/labels/datasets/${datasetId}`),

  // Get single label
  getById: (id: number) =>
    get<Label>(`/labels/${id}`),

  // Create label
  create: (data: CreateLabelRequest) =>
    post<Label>('/labels/', data),

  // Update label
  update: (id: number, data: UpdateLabelRequest) =>
    patch<Label>(`/labels/${id}`, data),

  // Delete label
  delete: (id: number) =>
    del<void>(`/labels/${id}`),
}
