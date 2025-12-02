import { ref } from 'vue'
import { useImagesStore } from '@/stores/images'
import { useNotification } from './useNotification'
import { ALLOWED_IMAGE_TYPES, MAX_FILE_SIZE } from '@/config/constants'

export function useImageUpload() {
  const imagesStore = useImagesStore()
  const { error } = useNotification()

  const uploading = ref(false)
  const uploadProgress = ref(0)

  function validateFile(file: File): boolean {
    // Check file type
    if (!ALLOWED_IMAGE_TYPES.includes(file.type)) {
      error(`File ${file.name} is not a valid image type`)
      return false
    }

    // Check file size
    if (file.size > MAX_FILE_SIZE) {
      error(`File ${file.name} exceeds maximum size of ${MAX_FILE_SIZE / 1024 / 1024}MB`)
      return false
    }

    return true
  }

  async function uploadFiles(datasetId: number, files: File[]) {
    // Validate all files first
    const validFiles = files.filter(validateFile)

    if (validFiles.length === 0) {
      return []
    }

    uploading.value = true
    uploadProgress.value = 0

    try {
      const results = await imagesStore.uploadImages(datasetId, validFiles)
      uploadProgress.value = 100
      return results
    } finally {
      uploading.value = false
      uploadProgress.value = 0
    }
  }

  return {
    uploading,
    uploadProgress,
    validateFile,
    uploadFiles,
  }
}
