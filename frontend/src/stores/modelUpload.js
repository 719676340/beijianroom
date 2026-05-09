import { defineStore } from 'pinia'
import { ref } from 'vue'
import { fetchStatus, enableYolo, disableYolo, batchSaveMappings } from '@/api/modelUpload'

export const useModelUploadStore = defineStore('modelUpload', () => {
  // Detector status
  const detectorType = ref('mock')       // 'mock' | 'yolo'
  const hasModel = ref(false)
  const modelPath = ref(null)
  const modelName = ref(null)            // Original uploaded filename

  // Upload state
  const uploading = ref(false)
  const uploadError = ref(null)
  const uploadProgress = ref(0)

  // Mapping state
  const extractedClasses = ref({})        // {classId: className} from uploaded model
  const existingMappings = ref([])         // [{yolo_class_id, category_name}] from DB
  const mappingState = ref({})             // {classId: {status: 'matched'|'unmatched', category_name: string}}

  // Loading state
  const loading = ref(false)
  const error = ref(null)

  /**
   * Load detector status and existing mappings from backend
   */
  async function loadStatus() {
    loading.value = true
    error.value = null
    try {
      const data = await fetchStatus()
      detectorType.value = data.detector_type
      hasModel.value = data.has_model
      modelPath.value = data.model_path
      modelName.value = data.model_name || null
      existingMappings.value = data.classes || []
    } catch (e) {
      error.value = e.message
    } finally {
      loading.value = false
    }
  }

  /**
   * Initialize mapping state after upload with smart matching.
   * For each class from the model:
   * - If an existing mapping in DB matches by class_id, mark as 'matched'
   * - Otherwise, mark as 'unmatched' and use model's class name as default new_category
   * @param {Object} classes - {[classId: string]: className} from model.names
   */
  function initMappingState(classes) {
    extractedClasses.value = classes
    mappingState.value = {}

    for (const [classId, className] of Object.entries(classes)) {
      const id = parseInt(classId)
      // Check if this class_id already has a mapping in existingMappings
      const existing = existingMappings.value.find(m => m.yolo_class_id === id)
      if (existing) {
        mappingState.value[classId] = {
          status: 'matched',
          category_name: existing.category_name,
        }
      } else {
        mappingState.value[classId] = {
          status: 'unmatched',
          category_name: '',
          new_category: className, // Pre-fill with model's raw class name
        }
      }
    }
  }

  /**
   * Save all mappings in current state to backend.
   * Saves both matched items (auto-mapped) and unmatched items (user-selected or new name).
   * For unmatched items, uses new_category if provided, otherwise category_name from dropdown.
   * @returns {Promise<{saved_count: number}>}
   */
  async function saveMappings() {
    const mappings = []
    for (const [classId, state] of Object.entries(mappingState.value)) {
      const categoryName = state.status === 'unmatched'
        ? (state.new_category || state.category_name)
        : state.category_name
      if (categoryName) {
        mappings.push({ yolo_class_id: parseInt(classId), category_name: categoryName })
      }
    }
    if (mappings.length === 0) throw new Error('没有需要保存的映射')
    return batchSaveMappings(mappings)
  }

  /**
   * Enable YOLO detector
   */
  async function enable() {
    loading.value = true
    error.value = null
    try {
      await enableYolo()
      detectorType.value = 'yolo'
    } catch (e) {
      error.value = e.message
      throw e
    } finally {
      loading.value = false
    }
  }

  /**
   * Disable YOLO detector (switch to mock)
   */
  async function disable() {
    loading.value = true
    error.value = null
    try {
      await disableYolo()
      detectorType.value = 'mock'
    } catch (e) {
      error.value = e.message
      throw e
    } finally {
      loading.value = false
    }
  }

  return {
    detectorType, hasModel, modelPath, modelName,
    uploading, uploadError, uploadProgress,
    extractedClasses, existingMappings, mappingState,
    loading, error,
    loadStatus, initMappingState, saveMappings, enable, disable,
  }
})
