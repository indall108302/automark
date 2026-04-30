export interface Image {
  id: number
  dataset_id: number
  original_filename: string
  stored_filename: string
  file_path: string
  file_size: number
  width?: number
  height?: number
  format?: string
  color_mode?: string
  is_annotated: boolean
  created_at: string
  updated_at?: string
}

export interface ImageUploadResponse {
  success: boolean
  image_id?: number
  filename: string
  message?: string
  errors: string[]
}
