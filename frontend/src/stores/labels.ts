import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import { labelsAPI } from '@/api/labels'
import type { Label, CreateLabelRequest, UpdateLabelRequest } from '@/types/label'
import { ElMessage } from 'element-plus'

export const useLabelsStore = defineStore('labels', () => {
  const labels = ref<Label[]>([])
  const loading = ref(false)
  const error = ref<string | null>(null)

  // Computed
  const labelsMap = computed(() => {
    const map: Record<number, Label> = {}
    labels.value.forEach((label) => {
      map[label.id] = label
    })
    return map
  })

  // Actions
  async function fetchLabelsByDataset(datasetId: number) {
    loading.value = true
    error.value = null
    try {
      labels.value = await labelsAPI.getByDataset(datasetId)
      return labels.value
    } catch (e: any) {
      error.value = e.message
      ElMessage.error('Failed to fetch labels')
      return []
    } finally {
      loading.value = false
    }
  }

  async function createLabel(data: CreateLabelRequest) {
    loading.value = true
    error.value = null
    try {
      const newLabel = await labelsAPI.create(data)
      labels.value.push(newLabel)
      ElMessage.success('Label created successfully')
      return newLabel
    } catch (e: any) {
      error.value = e.message
      ElMessage.error('Failed to create label')
      return null
    } finally {
      loading.value = false
    }
  }

  async function updateLabel(id: number, data: UpdateLabelRequest) {
    loading.value = true
    error.value = null
    try {
      const updated = await labelsAPI.update(id, data)
      const index = labels.value.findIndex((l) => l.id === id)
      if (index !== -1) {
        labels.value[index] = updated
      }
      ElMessage.success('Label updated successfully')
      return updated
    } catch (e: any) {
      error.value = e.message
      ElMessage.error('Failed to update label')
      return null
    } finally {
      loading.value = false
    }
  }

  async function deleteLabel(id: number) {
    loading.value = true
    error.value = null
    try {
      await labelsAPI.delete(id)
      labels.value = labels.value.filter((l) => l.id !== id)
      ElMessage.success('Label deleted successfully')
      return true
    } catch (e: any) {
      error.value = e.message
      ElMessage.error('Failed to delete label')
      return false
    } finally {
      loading.value = false
    }
  }

  function getLabelById(id: number): Label | undefined {
    return labelsMap.value[id]
  }

  return {
    labels,
    loading,
    error,
    labelsMap,
    fetchLabelsByDataset,
    createLabel,
    updateLabel,
    deleteLabel,
    getLabelById,
  }
})
