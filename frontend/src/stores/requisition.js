/** Requisition Pinia store — Cart Mode.
 *
 * Manages a shopping-cart of spare part selections.
 * Each detected category becomes a cart item with its own
 * model selection and quantity.
 *
 * Flow: addItem -> selectModel -> (increment/decrement) -> [repeat] -> reset
 */

import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import { submitRequisition } from '@/api/requisition'

export const useRequisitionStore = defineStore('requisition', () => {
  /**
   * Cart items array. Each item:
   * { category: string, models: Array, selectedModel: object|null, quantity: number }
   */
  const items = ref([])

  /** Whether a submission is in progress. */
  const submitting = ref(false)

  /** Error message from last submission attempt. */
  const submitError = ref(null)

  /** Result from last successful submission (null until success). */
  const lastResult = ref(null)

  /** Whether the cart panel is visible. */
  const isActive = computed(() => items.value.length > 0)

  /** Total number of items in cart. */
  const itemCount = computed(() => items.value.length)

  /** Whether all items have a selected model (ready for batch confirm). */
  const allSelected = computed(() =>
    items.value.length > 0 && items.value.every(item => item.selectedModel !== null)
  )

  /** Total quantity of selected items. */
  const selectedCount = computed(() =>
    items.value.reduce((sum, item) => sum + (item.selectedModel ? item.quantity : 0), 0)
  )

  /**
   * Check if a category already exists in the cart.
   * @param {string} category
   */
  function hasCategory(category) {
    return items.value.some(item => item.category === category)
  }

  /**
   * Add a new category to the cart. If category already exists, skip.
   * @param {string} category - The detected category name
   * @param {Array} models - Models returned from the API
   */
  function addItem(category, models) {
    if (hasCategory(category)) return

    items.value.push({
      category,
      models,
      selectedModel: null,
      quantity: 1,
    })
  }

  /**
   * Remove an item from the cart by index.
   */
  function removeItem(index) {
    items.value.splice(index, 1)
  }

  /**
   * Select a model for a specific cart item by index.
   * @param {number} index - Cart item index
   * @param {object} model - The model object to select
   */
  function selectModel(index, model) {
    const item = items.value[index]
    if (item) {
      item.selectedModel = model
      item.quantity = 1
    }
  }

  /**
   * Increment quantity for a specific cart item.
   * @param {number} index - Cart item index
   */
  function incrementQuantity(index) {
    const item = items.value[index]
    if (item) item.quantity++
  }

  /**
   * Decrement quantity for a specific cart item, min 1.
   * @param {number} index - Cart item index
   */
  function decrementQuantity(index) {
    const item = items.value[index]
    if (item && item.quantity > 1) item.quantity--
  }

  /**
   * Submit the current cart as a batch requisition.
   * Maps cart items to { spare_part_id, quantity }, calls API, resets on success.
   */
  async function submit() {
    submitting.value = true
    submitError.value = null
    lastResult.value = null
    try {
      const apiItems = items.value
        .filter(i => i.selectedModel)
        .map(i => ({ spare_part_id: i.selectedModel.id, quantity: i.quantity }))
      const result = await submitRequisition(apiItems)
      lastResult.value = result
    } catch (err) {
      submitError.value = err.message
    } finally {
      submitting.value = false
    }
  }

  /** Reset entire cart. */
  function reset() {
    items.value = []
  }

  return {
    items,
    submitting,
    submitError,
    lastResult,
    isActive,
    itemCount,
    allSelected,
    selectedCount,
    hasCategory,
    addItem,
    removeItem,
    selectModel,
    incrementQuantity,
    decrementQuantity,
    submit,
    reset,
  }
})
