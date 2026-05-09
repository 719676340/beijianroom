/** YOLO class mapping Pinia store.
 *
 * Manages YOLO ID → category name mappings for the YoloConfigView.
 * Handles fetch, create, and delete operations.
 */
import { defineStore } from 'pinia'
import { ref } from 'vue'
import { fetchMappings, createMapping, deleteMapping } from '@/api/yoloMapping'

export const useYoloMappingStore = defineStore('yoloMapping', () => {
  const mappings = ref([])
  const loading = ref(false)
  const error = ref(null)

  async function loadMappings() {
    loading.value = true
    error.value = null
    try {
      const data = await fetchMappings()
      mappings.value = data.mappings
    } catch (err) {
      error.value = err.message
    } finally {
      loading.value = false
    }
  }

  async function addMapping(yoloClassId, categoryName) {
    error.value = null
    try {
      const result = await createMapping(yoloClassId, categoryName)
      // Upsert: if already exists, replace in list
      const idx = mappings.value.findIndex(m => m.yolo_class_id === yoloClassId)
      if (idx >= 0) {
        mappings.value[idx] = result.mapping
      } else {
        mappings.value.push(result.mapping)
      }
      // Sort by yolo_class_id
      mappings.value.sort((a, b) => a.yolo_class_id - b.yolo_class_id)
      return true
    } catch (err) {
      error.value = err.message
      return false
    }
  }

  async function removeMapping(yoloClassId) {
    error.value = null
    try {
      await deleteMapping(yoloClassId)
      mappings.value = mappings.value.filter(m => m.yolo_class_id !== yoloClassId)
      return true
    } catch (err) {
      error.value = err.message
      return false
    }
  }

  return { mappings, loading, error, loadMappings, addMapping, removeMapping }
})
