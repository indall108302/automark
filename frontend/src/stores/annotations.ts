import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import { annotationsAPI } from '@/api/annotations'
import type { Annotation, CreateAnnotationRequest } from '@/types/annotation'
import { ElMessage } from 'element-plus'

export const useAnnotationsStore = defineStore('annotations', () => {
  const annotations = ref<Annotation[]>([])
  const loading = ref(false)
  const error = ref<string | null>(null)

  // Computed
  const annotationsCount = computed(() => annotations.value.length)

  // Actions
  async function fetchAnnotationsByImage(imageId: number) {
    loading.value = true
    error.value = null
    try {
      annotations.value = await annotationsAPI.getByImage(imageId)
      return annotations.value
    } catch (e: any) {
      error.value = e.message
      ElMessage.error('Failed to fetch annotations')
      return []
    } finally {
      loading.value = false
    }
  }

  async function createAnnotation(data: CreateAnnotationRequest) {
    loading.value = true
    error.value = null
    try {
      const newAnnotation = await annotationsAPI.create(data)
      annotations.value.push(newAnnotation)
      return newAnnotation
    } catch (e: any) {
      error.value = e.message
      ElMessage.error('Failed to create annotation')
      return null
    } finally {
      loading.value = false
    }
  }

  async function updateAnnotation(id: number, data: Partial<CreateAnnotationRequest>) {
    loading.value = true
    error.value = null
    try {
      const updated = await annotationsAPI.update(id, data)
      const index = annotations.value.findIndex((a) => a.id === id)
      if (index !== -1) {
        annotations.value[index] = updated
      }
      return updated
    } catch (e: any) {
      error.value = e.message
      ElMessage.error('Failed to update annotation')
      return null
    } finally {
      loading.value = false
    }
  }

  async function deleteAnnotation(id: number) {
    loading.value = true
    error.value = null
    try {
      await annotationsAPI.delete(id)
      annotations.value = annotations.value.filter((a) => a.id !== id)
      return true
    } catch (e: any) {
      error.value = e.message
      ElMessage.error('Failed to delete annotation')
      return false
    } finally {
      loading.value = false
    }
  }

  async function bulkDeleteAnnotations(ids: number[]) {
    loading.value = true
    error.value = null
    try {
      await annotationsAPI.bulkDelete(ids)
      annotations.value = annotations.value.filter((a) => !ids.includes(a.id))
      ElMessage.success(`Deleted ${ids.length} annotations`)
      return true
    } catch (e: any) {
      error.value = e.message
      ElMessage.error('Failed to delete annotations')
      return false
    } finally {
      loading.value = false
    }
  }

  function clearAnnotations() {
    annotations.value = []
  }

  return {
    annotations,
    loading,
    error,
    annotationsCount,
    fetchAnnotationsByImage,
    createAnnotation,
    updateAnnotation,
    deleteAnnotation,
    bulkDeleteAnnotations,
    clearAnnotations,
  }
})
