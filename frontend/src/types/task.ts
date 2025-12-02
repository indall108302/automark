export type TaskStatus = 'new' | 'in_progress' | 'review' | 'completed' | 'rejected' | 'cancelled'

export interface Task {
  id: number
  dataset_id: number
  name: string
  description?: string
  status: TaskStatus
  assignee_id?: number
  reviewer_id?: number
  priority: number
  due_date?: string
  created_at: string
  updated_at?: string
  completed_at?: string
}

export interface TaskAssignment {
  id: number
  task_id: number
  user_id: number
  role: 'assignee' | 'reviewer'
  assigned_at: string
}

export interface TaskImage {
  id: number
  task_id: number
  image_id: number
  is_completed: boolean
  completed_at?: string
}

export interface CreateTaskRequest {
  dataset_id: number
  name: string
  description?: string
  assignee_id?: number
  reviewer_id?: number
  priority?: number
  due_date?: string
  image_ids: number[]
}

export interface UpdateTaskRequest {
  name?: string
  description?: string
  status?: TaskStatus
  assignee_id?: number
  reviewer_id?: number
  priority?: number
  due_date?: string
}

export interface TaskStats {
  total_images: number
  completed_images: number
  pending_images: number
  completion_percentage: number
}
