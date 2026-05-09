/** Detection Pinia store.
 *
 * Holds latest detection results, timestamp, and SSE connection status.
 * Manages EventSource lifecycle via startStream/stopStream.
 *
 * Reactive state consumed by DetectionInfo component.
 * accumulatedDetections: Map keyed by class_name, holds ALL unique detected
 * categories across frames so DetectionInfo can show them simultaneously.
 */

import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import { connectDetectionStream } from '@/api/detection'

export const useDetectionStore = defineStore('detection', () => {
  const latestDetections = ref([])    // Array of {class_id, class_name, confidence, bbox}
  const lastTimestamp = ref(null)      // Unix timestamp
  const isConnected = ref(false)       // SSE connection status
  const streamStatus = ref('closed')   // 'connecting'|'connected'|'reconnecting'|'closed'

  // Accumulated detections: key=class_name, value={class_id, class_name, confidence, bbox}
  const accumulatedDetections = ref(new Map())

  // Computed: sorted array from the Map, highest confidence first
  const accumulatedList = computed(() => {
    return Array.from(accumulatedDetections.value.values())
      .sort((a, b) => b.confidence - a.confidence)
  })

  let _streamHandle = null

  function updateDetections(payload) {
    latestDetections.value = payload.detections
    lastTimestamp.value = payload.timestamp

    // Accumulate: add or update each detection by class_name
    for (const det of payload.detections) {
      accumulatedDetections.value.set(det.class_name, {
        class_id: det.class_id,
        class_name: det.class_name,
        confidence: det.confidence,
        bbox: det.bbox,
      })
    }
  }

  function clear() {
    latestDetections.value = []
    lastTimestamp.value = null
    accumulatedDetections.value.clear()
  }

  function startStream() {
    if (_streamHandle) return  // Already connected
    _streamHandle = connectDetectionStream(
      (data) => updateDetections(data),
      (status) => {
        streamStatus.value = status
        isConnected.value = status === 'connected'
      }
    )
  }

  function stopStream() {
    if (_streamHandle) {
      _streamHandle.close()
      _streamHandle = null
    }
    isConnected.value = false
    streamStatus.value = 'closed'
    clear()
  }

  return {
    latestDetections,
    lastTimestamp,
    isConnected,
    streamStatus,
    accumulatedDetections,
    accumulatedList,
    updateDetections,
    clear,
    startStream,
    stopStream,
  }
})
