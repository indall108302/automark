export interface Dataset {
  id: number
  name: string
  description?: string
  is_sequence: boolean
  created_at: string
  updated_at?: string
}

export interface CreateDatasetRequest {
  name: string
  description?: string
  is_sequence: boolean
}

export interface UpdateDatasetRequest {
  name?: string
  description?: string
  is_sequence?: boolean
}
