import { ref, computed } from 'vue'
import { DEFAULT_PAGE_SIZE, PAGE_SIZE_OPTIONS } from '@/config/constants'

export function usePagination(initialPageSize = DEFAULT_PAGE_SIZE) {
  const currentPage = ref(1)
  const pageSize = ref(initialPageSize)
  const total = ref(0)

  const skip = computed(() => (currentPage.value - 1) * pageSize.value)
  const limit = computed(() => pageSize.value)

  function setTotal(value: number) {
    total.value = value
  }

  function goToPage(page: number) {
    currentPage.value = page
  }

  function nextPage() {
    if (currentPage.value * pageSize.value < total.value) {
      currentPage.value++
    }
  }

  function prevPage() {
    if (currentPage.value > 1) {
      currentPage.value--
    }
  }

  function reset() {
    currentPage.value = 1
  }

  return {
    currentPage,
    pageSize,
    total,
    skip,
    limit,
    pageSizeOptions: PAGE_SIZE_OPTIONS,
    setTotal,
    goToPage,
    nextPage,
    prevPage,
    reset,
  }
}
