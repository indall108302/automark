import { ElMessage, ElMessageBox, ElNotification } from 'element-plus'

export function useNotification() {
  const success = (message: string, title?: string) => {
    if (title) {
      ElNotification({
        title,
        message,
        type: 'success',
        duration: 3000,
      })
    } else {
      ElMessage.success(message)
    }
  }

  const error = (message: string, title?: string) => {
    if (title) {
      ElNotification({
        title,
        message,
        type: 'error',
        duration: 5000,
      })
    } else {
      ElMessage.error(message)
    }
  }

  const warning = (message: string, title?: string) => {
    if (title) {
      ElNotification({
        title,
        message,
        type: 'warning',
        duration: 4000,
      })
    } else {
      ElMessage.warning(message)
    }
  }

  const info = (message: string, title?: string) => {
    if (title) {
      ElNotification({
        title,
        message,
        type: 'info',
        duration: 3000,
      })
    } else {
      ElMessage.info(message)
    }
  }

  const confirm = async (message: string, title: string = 'Confirm') => {
    try {
      await ElMessageBox.confirm(message, title, {
        confirmButtonText: 'OK',
        cancelButtonText: 'Cancel',
        type: 'warning',
      })
      return true
    } catch {
      return false
    }
  }

  return {
    success,
    error,
    warning,
    info,
    confirm,
  }
}
