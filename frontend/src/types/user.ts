export interface User {
  id: number
  username: string
  email: string
  full_name?: string
  is_active: boolean
  is_superuser: boolean
  created_at: string
  updated_at?: string
}

export interface CreateUserRequest {
  username: string
  email: string
  password: string
  full_name?: string
}

export interface UpdateUserRequest {
  email?: string
  full_name?: string
  is_active?: boolean
}
