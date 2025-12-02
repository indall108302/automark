export interface Dataset {
  id: number
  name: string
  description?: string
  created_at: string
  updated_at?: string
}

export interface CreateDatasetRequest {
  name: string
  description?: string
}

export interface UpdateDatasetRequest {
  name?: string
  description?: string
}
