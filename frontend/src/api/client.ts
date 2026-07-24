import axios, { AxiosError, AxiosResponse } from 'axios'
import { config } from '@/config/env'
import { ElMessage } from 'element-plus'

// Create axios instance
export const apiClient = axios.create({
  baseURL: config.apiBaseUrl,
  timeout: 60000,
  headers: {
    'Content-Type': 'application/json',
  },
})

// Request interceptor
apiClient.interceptors.request.use(
  (config) => {
    // Add auth token if exists
    const token = localStorage.getItem('auth_token')
    if (token) {
      config.headers.Authorization = `Bearer ${token}`
    }
    return config
  },
  (error) => {
    return Promise.reject(error)
  }
)

// Response interceptor
apiClient.interceptors.response.use(
  (response: AxiosResponse) => {
    return response
  },
  (error: AxiosError) => {
    // Handle errors
    if (error.response) {
      const status = error.response.status
      const data = error.response.data as any

      switch (status) {
        case 400:
          ElMessage.error(data?.detail || 'Bad Request')
          break
        case 401:
          ElMessage.error('Unauthorized. Please login.')
          // Redirect to login if needed
          // router.push('/login')
          break
        case 403:
          ElMessage.error('Forbidden. You do not have permission.')
          break
        case 404:
          ElMessage.error(data?.detail || 'Resource not found')
          break
        case 500:
          ElMessage.error(data?.detail || 'Server error. Please try again later.')
          break
        default:
          ElMessage.error(data?.detail || 'An error occurred')
      }
    } else if (error.request) {
      ElMessage.error('Network error. Please check your connection.')
    } else {
      ElMessage.error('An unexpected error occurred')
    }

    return Promise.reject(error)
  }
)

// Helper function for GET requests
export async function get<T>(url: string, params?: any): Promise<T> {
  const response = await apiClient.get<T>(url, { params })
  return response.data
}

// Helper function for POST requests
export async function post<T>(url: string, data?: any): Promise<T> {
  const response = await apiClient.post<T>(url, data)
  return response.data
}

// Helper function for PUT requests
export async function put<T>(url: string, data?: any): Promise<T> {
  const response = await apiClient.put<T>(url, data)
  return response.data
}

// Helper function for PATCH requests
export async function patch<T>(url: string, data?: any): Promise<T> {
  const response = await apiClient.patch<T>(url, data)
  return response.data
}

// Helper function for DELETE requests
export async function del<T>(url: string): Promise<T> {
  const response = await apiClient.delete<T>(url)
  return response.data
}

export default apiClient
