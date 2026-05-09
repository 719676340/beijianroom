/** Inventory Pinia store.
 *
 * Manages inventory list state, category filter, and inline edit state.
 * State: items, categories, selectedCategory, loading, error
 * Inline edit state: editingId, editValue, saveError
 */

import { defineStore } from 'pinia'
import { ref } from 'vue'
import { fetchInventory } from '@/api/inventory'

export const useInventoryStore = defineStore('inventory', () => {
  /** All inventory items. */
  const items = ref([])

  /** Distinct categories for filter pills. */
  const categories = ref([])

  /** Currently selected category filter ('' = all). */
  const selectedCategory = ref('')

  /** Whether data is loading. */
  const loading = ref(false)

  /** Error message if load failed. */
  const error = ref(null)

  /** ID of the row currently in edit mode (null = none). */
  const editingId = ref(null)

  /** Current input value during edit. */
  const editValue = ref(0)

  /** Error message from the last save attempt (per-row). */
  const saveError = ref(null)

  /**
   * Filtered items based on selectedCategory.
   * Returns all items if selectedCategory is empty string.
   */
  function filteredItems() {
    if (!selectedCategory.value) return items.value
    return items.value.filter(item => item.category === selectedCategory.value)
  }

  /**
   * Load inventory data from the API.
   * Extracts distinct categories from the items list.
   */
  async function fetchItems() {
    loading.value = true
    error.value = null
    try {
      const data = await fetchInventory()
      items.value = data.items
      // Extract distinct categories
      const cats = [...new Set(data.items.map(item => item.category))].sort()
      categories.value = cats
    } catch (err) {
      error.value = err.message
    } finally {
      loading.value = false
    }
  }

  /**
   * Set the category filter.
   * @param {string} category - Empty string for 'all', or category name
   */
  function setCategory(category) {
    selectedCategory.value = category
  }

  /**
   * Start editing a row's safety stock.
   * @param {object} row - The inventory row object
   */
  function startEdit(row) {
    editingId.value = row.id
    editValue.value = row.safety_stock
    saveError.value = null
  }

  /**
   * Cancel the current edit, discarding changes.
   */
  function cancelEdit() {
    editingId.value = null
    editValue.value = 0
    saveError.value = null
  }

  /**
   * Called after a successful save to update the local item and exit edit mode.
   * @param {number} sparePartId
   * @param {number} newSafetyStock
   */
  function finishEdit(sparePartId, newSafetyStock) {
    const item = items.value.find(i => i.id === sparePartId)
    if (item) {
      item.safety_stock = newSafetyStock
    }
    editingId.value = null
    editValue.value = 0
    saveError.value = null
  }

  /**
   * Called when save fails to set the per-row error message.
   * @param {string} errMsg
   */
  function setSaveError(errMsg) {
    saveError.value = errMsg
  }

  return {
    items,
    categories,
    selectedCategory,
    loading,
    error,
    editingId,
    editValue,
    saveError,
    filteredItems,
    fetchItems,
    setCategory,
    startEdit,
    cancelEdit,
    finishEdit,
    setSaveError,
  }
})
