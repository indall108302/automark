import { get, post, patch, del } from './client'
import type {
  Task,
  CreateTaskRequest,
  UpdateTaskRequest,
  TaskStats,
  TaskImage
} from '@/types/task'
import type { PaginationParams } from '@/types/common'

export const tasksAPI = {
  // Get all tasks
  getAll: (params?: PaginationParams & { status?: string; dataset_id?: number }) =>
    get<Task[]>('/tasks/', params),

  // Get single task
  getById: (id: number) =>
    get<Task>(`/tasks/${id}`),

  // Create task
  create: (data: CreateTaskRequest) =>
    post<Task>('/tasks/', data),

  // Update task
  update: (id: number, data: UpdateTaskRequest) =>
    patch<Task>(`/tasks/${id}`, data),

  // Delete task
  delete: (id: number) =>
    del<void>(`/tasks/${id}`),

  // Get task statistics
  getStats: (id: number) =>
    get<TaskStats>(`/tasks/${id}/stats`),

  // Get task images
  getImages: (id: number, params?: PaginationParams) =>
    get<TaskImage[]>(`/tasks/${id}/images`, params),

  // Mark image as completed
  completeImage: (taskId: number, imageId: number) =>
    post<void>(`/tasks/${taskId}/images/${imageId}/complete`),
}
