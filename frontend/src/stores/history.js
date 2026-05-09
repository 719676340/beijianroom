/** History Pinia store — Requisition record browsing.
 *
 * Manages paginated requisition history with filters.
 * Tracks records, filters, pagination state, loading, and errors.
 */

import { defineStore } from 'pinia'
import { ref } from 'vue'
import { fetchRequisitions } from '@/api/requisition'

export const useHistoryStore = defineStore('history', () => {
  const records = ref([])
  const filters = ref({ start_date: '', end_date: '', employee_id: '', category: '' })
  const page = ref(1)
  const totalPages = ref(1)
  const total = ref(0)
  const loading = ref(false)
  const error = ref(null)

  async function fetchRecords() {
    loading.value = true
    error.value = null
    try {
      const data = await fetchRequisitions(filters.value, page.value)
      records.value = data.records
      total.value = data.total
      totalPages.value = data.total_pages
    } catch (err) {
      error.value = err.message
    } finally {
      loading.value = false
    }
  }

  function resetFilters() {
    filters.value = { start_date: '', end_date: '', employee_id: '', category: '' }
    page.value = 1
    fetchRecords()
  }

  function setPage(p) {
    page.value = p
    fetchRecords()
  }

  function nextPage() {
    if (page.value < totalPages.value) {
      setPage(page.value + 1)
    }
  }

  function prevPage() {
    if (page.value > 1) {
      setPage(page.value - 1)
    }
  }

  function setFilter(key, value) {
    filters.value[key] = value
  }

  return {
    records,
    filters,
    page,
    totalPages,
    total,
    loading,
    error,
    fetchRecords,
    resetFilters,
    setPage,
    nextPage,
    prevPage,
    setFilter,
  }
})
