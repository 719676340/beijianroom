/** Adjustment Pinia store.
 *
 * Manages stock adjustment form state: selected spare part,
 * direction (increase/decrease), quantity, and submission state.
 * State: items, categories, selectedPart, direction, quantity,
 *        currentStock, loading, error, successMessage
 */

import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import { fetchInventory } from '@/api/inventory'
import { adjustStock } from '@/api/inventory'

export const useAdjustmentStore = defineStore('adjustment', () => {
  /** All inventory items (for part selection). */
  const items = ref([])

  /** Distinct categories for filter pills. */
  const categories = ref([])

  /** Currently selected category filter ('' = all). */
  const selectedCategory = ref('')

  /** Selected spare part object (null = none selected). */
  const selectedPart = ref(null)

  /** Direction: 'increase' | 'decrease' */
  const direction = ref(null)

  /** Adjustment quantity (positive integer). */
  const quantity = ref(0)

  /** Whether submission is in progress. */
  const loading = ref(false)

  /** Error message from last failed submission. */
  const error = ref(null)

  /** Success message after successful adjustment. */
  const successMessage = ref(null)

  /**
   * Filtered items based on selectedCategory.
   */
  function filteredItems() {
    if (!selectedCategory.value) return items.value
    return items.value.filter(item => item.category === selectedCategory.value)
  }

  /**
   * Load inventory items for part selection.
   */
  async function fetchItems() {
    try {
      const data = await fetchInventory()
      items.value = data.items
      const cats = [...new Set(data.items.map(item => item.category))].sort()
      categories.value = cats
    } catch (err) {
      error.value = err.message
    }
  }

  /**
   * Select a spare part by id.
   */
  function selectPart(partId) {
    const part = items.value.find(i => i.id === partId)
    if (part) {
      selectedPart.value = part
      error.value = null
      successMessage.value = null
    }
  }

  /**
   * Set direction.
   */
  function setDirection(dir) {
    direction.value = dir
    error.value = null
    successMessage.value = null
  }

  /**
   * Increment quantity by 1.
   */
  function incrementQty() {
    quantity.value += 1
  }

  /**
   * Decrement quantity by 1 (minimum 0).
   */
  function decrementQty() {
    if (quantity.value > 0) {
      quantity.value -= 1
    }
  }

  /**
   * Live preview of resulting stock.
   */
  const previewStock = computed(() => {
    if (!selectedPart.value || !direction.value || quantity.value <= 0) return null
    if (direction.value === 'increase') return selectedPart.value.stock_qty + quantity.value
    return selectedPart.value.stock_qty - quantity.value
  })

  /**
   * Whether the form is valid and ready to submit.
   */
  const canSubmit = computed(() => {
    return selectedPart.value !== null &&
           direction.value !== null &&
           quantity.value > 0
  })

  /**
   * Submit the adjustment to the API.
   * On success, updates selectedPart.stock_qty and shows success message.
   */
  async function submitAdjustment() {
    if (!canSubmit.value) return
    loading.value = true
    error.value = null
    successMessage.value = null
    try {
      const result = await adjustStock(selectedPart.value.id, direction.value, quantity.value)
      // Update local stock
      selectedPart.value = { ...selectedPart.value, stock_qty: result.new_stock }
      // Update in items list too
      const idx = items.value.findIndex(i => i.id === selectedPart.value.id)
      if (idx !== -1) items.value[idx].stock_qty = result.new_stock
      // Show success and reset form
      const dirText = direction.value === 'increase' ? '入库' : '出库'
      successMessage.value = `${dirText}成功：${selectedPart.value.model_name} 库存已更新为 ${result.new_stock}`
      direction.value = null
      quantity.value = 0
    } catch (err) {
      error.value = err.message
    } finally {
      loading.value = false
    }
  }

  /**
   * Reset form to initial state.
   */
  function reset() {
    selectedPart.value = null
    direction.value = null
    quantity.value = 0
    error.value = null
    successMessage.value = null
    selectedCategory.value = ''
  }

  return {
    items,
    categories,
    selectedCategory,
    selectedPart,
    direction,
    quantity,
    loading,
    error,
    successMessage,
    filteredItems,
    fetchItems,
    selectPart,
    setDirection,
    incrementQty,
    decrementQty,
    previewStock,
    canSubmit,
    submitAdjustment,
    reset,
  }
})
