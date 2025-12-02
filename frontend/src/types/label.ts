export interface Label {
  id: number
  dataset_id: number
  name: string
  color?: string
  description?: string
  created_at: string
  updated_at?: string
}

export interface CreateLabelRequest {
  dataset_id: number
  name: string
  color?: string
  description?: string
}

export interface UpdateLabelRequest {
  name?: string
  color?: string
  description?: string
}
