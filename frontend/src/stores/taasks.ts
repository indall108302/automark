import { defineStore } from 'pinia'
import { ref } from 'vue'
import { tasksAPI } from '@/api/tasks'
import type { Task, CreateTaskRequest, UpdateTaskRequest, TaskStats } from '@/types/task'
import { ElMessage } from 'element-plus'

export const useTasksStore = defineStore('tasks', () => {
  const tasks = ref<Task[]>([])
  const currentTask = ref<Task | null>(null)
  const taskStats = ref<TaskStats | null>(null)
  const loading = ref(false)
  const error = ref<string | null>(null)

  async function fetchTasks(filters?: { status?: string; dataset_id?: number }) {
    loading.value = true
    error.value = null
    try {
      tasks.value = await tasksAPI.getAll(filters)
      return tasks.value
    } catch (e: any) {
      error.value = e.message
      ElMessage.error('Failed to fetch tasks')
      return []
    } finally {
      loading.value = false
    }
  }

  async function fetchTaskById(id: number) {
    loading.value = true
    error.value = null
    try {
      currentTask.value = await tasksAPI.getById(id)
      return currentTask.value
    } catch (e: any) {
      error.value = e.message
      ElMessage.error('Failed to fetch task')
      return null
    } finally {
      loading.value = false
    }
  }

  async function createTask(data: CreateTaskRequest) {
    loading.value = true
    error.value = null
    try {
      const newTask = await tasksAPI.create(data)
      tasks.value.push(newTask)
      ElMessage.success('Task created successfully')
      return newTask
    } catch (e: any) {
      error.value = e.message
      ElMessage.error('Failed to create task')
      return null
    } finally {
      loading.value = false
    }
  }

  async function updateTask(id: number, data: UpdateTaskRequest) {
    loading.value = true
    error.value = null
    try {
      const updated = await tasksAPI.update(id, data)
      const index = tasks.value.findIndex((t) => t.id === id)
      if (index !== -1) {
        tasks.value[index] = updated
      }
      if (currentTask.value?.id === id) {
        currentTask.value = updated
      }
      ElMessage.success('Task updated successfully')
      return updated
    } catch (e: any) {
      error.value = e.message
      ElMessage.error('Failed to update task')
      return null
    } finally {
      loading.value = false
    }
  }

  async function deleteTask(id: number) {
    loading.value = true
    error.value = null
    try {
      await tasksAPI.delete(id)
      tasks.value = tasks.value.filter((t) => t.id !== id)
      if (currentTask.value?.id === id) {
        currentTask.value = null
      }
      ElMessage.success('Task deleted successfully')
      return true
    } catch (e: any) {
      error.value = e.message
      ElMessage.error('Failed to delete task')
      return false
    } finally {
      loading.value = false
    }
  }

  async function fetchTaskStats(id: number) {
    loading.value = true
    error.value = null
    try {
      taskStats.value = await tasksAPI.getStats(id)
      return taskStats.value
    } catch (e: any) {
      error.value = e.message
      return null
    } finally {
      loading.value = false
    }
  }

  return {
    tasks,
    currentTask,
    taskStats,
    loading,
    error,
    fetchTasks,
    fetchTaskById,
    createTask,
    updateTask,
    deleteTask,
    fetchTaskStats,
  }
})
