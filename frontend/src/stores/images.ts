import { defineStore } from 'pinia'
import { ref } from 'vue'
import { imagesAPI } from '@/api/images'
import type { Image } from '@/types/image'
import { ElMessage } from 'element-plus'

export const useImagesStore = defineStore('images', () => {
  const images = ref<Image[]>([])
  const currentImage = ref<Image | null>(null)
  const loading = ref(false)
  const error = ref<string | null>(null)

  async function fetchImagesByDataset(datasetId: number) {
    loading.value = true
    error.value = null
    try {
      images.value = await imagesAPI.getByDataset(datasetId)
      return images.value
    } catch (e: any) {
      error.value = e.message
      ElMessage.error('Failed to fetch images')
      return []
    } finally {
      loading.value = false
    }
  }

  async function fetchImageById(id: number) {
    loading.value = true
    error.value = null
    try {
      currentImage.value = await imagesAPI.getById(id)
      return currentImage.value
    } catch (e: any) {
      error.value = e.message
      ElMessage.error('Failed to fetch image')
      return null
    } finally {
      loading.value = false
    }
  }

  async function uploadImages(datasetId: number, files: File[]) {
    loading.value = true
    error.value = null
    try {
      const results = await imagesAPI.upload(datasetId, files)
      const successCount = results.filter((r) => r.success).length

      ElMessage.success(`Successfully uploaded ${successCount} of ${files.length} images`)

      // Refresh images list
      await fetchImagesByDataset(datasetId)

      return results
    } catch (e: any) {
      error.value = e.message
      ElMessage.error('Failed to upload images')
      return []
    } finally {
      loading.value = false
    }
  }

  async function deleteImage(id: number) {
    loading.value = true
    error.value = null
    try {
      await imagesAPI.delete(id)
      images.value = images.value.filter((img) => img.id !== id)
      if (currentImage.value?.id === id) {
        currentImage.value = null
      }
      ElMessage.success('Image deleted successfully')
      return true
    } catch (e: any) {
      error.value = e.message
      ElMessage.error('Failed to delete image')
      return false
    } finally {
      loading.value = false
    }
  }

  function setCurrentImage(image: Image | null) {
    currentImage.value = image
  }

  function getImageUrl(image: Image): string {
    return imagesAPI.getImageUrl(image.file_path)
  }

  return {
    images,
    currentImage,
    loading,
    error,
    fetchImagesByDataset,
    fetchImageById,
    uploadImages,
    deleteImage,
    setCurrentImage,
    getImageUrl,
  }
})
