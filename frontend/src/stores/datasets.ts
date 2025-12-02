import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import { datasetsAPI } from '@/api/datasets'
import type { Dataset, CreateDatasetRequest, UpdateDatasetRequest } from '@/types/dataset'
import { ElMessage } from 'element-plus'

export const useDatasetsStore = defineStore('datasets', () => {
  const datasets = ref<Dataset[]>([])
  const currentDataset = ref<Dataset | null>(null)
  const loading = ref(false)
  const error = ref<string | null>(null)

  // Computed
  const datasetsCount = computed(() => datasets.value.length)

  // Actions
  async function fetchDatasets() {
    loading.value = true
    error.value = null
    try {
      datasets.value = await datasetsAPI.getAll()
    } catch (e: any) {
      error.value = e.message
      ElMessage.error('Failed to fetch datasets')
    } finally {
      loading.value = false
    }
  }

  async function fetchDatasetById(id: number) {
    loading.value = true
    error.value = null
    try {
      currentDataset.value = await datasetsAPI.getById(id)
      return currentDataset.value
    } catch (e: any) {
      error.value = e.message
      ElMessage.error('Failed to fetch dataset')
      return null
    } finally {
      loading.value = false
    }
  }

  async function createDataset(data: CreateDatasetRequest) {
    loading.value = true
    error.value = null
    try {
      const newDataset = await datasetsAPI.create(data)
      datasets.value.push(newDataset)
      ElMessage.success('Dataset created successfully')
      return newDataset
    } catch (e: any) {
      error.value = e.message
      ElMessage.error('Failed to create dataset')
      return null
    } finally {
      loading.value = false
    }
  }

  async function updateDataset(id: number, data: UpdateDatasetRequest) {
    loading.value = true
    error.value = null
    try {
      const updated = await datasetsAPI.update(id, data)
      const index = datasets.value.findIndex((d) => d.id === id)
      if (index !== -1) {
        datasets.value[index] = updated
      }
      if (currentDataset.value?.id === id) {
        currentDataset.value = updated
      }
      ElMessage.success('Dataset updated successfully')
      return updated
    } catch (e: any) {
      error.value = e.message
      ElMessage.error('Failed to update dataset')
      return null
    } finally {
      loading.value = false
    }
  }

  async function deleteDataset(id: number) {
    loading.value = true
    error.value = null
    try {
      await datasetsAPI.delete(id)
      datasets.value = datasets.value.filter((d) => d.id !== id)
      if (currentDataset.value?.id === id) {
        currentDataset.value = null
      }
      ElMessage.success('Dataset deleted successfully')
      return true
    } catch (e: any) {
      error.value = e.message
      ElMessage.error('Failed to delete dataset')
      return false
    } finally {
      loading.value = false
    }
  }

  return {
    datasets,
    currentDataset,
    loading,
    error,
    datasetsCount,
    fetchDatasets,
    fetchDatasetById,
    createDataset,
    updateDataset,
    deleteDataset,
  }
})
