/** Detection SSE stream connection module.
 *
 * Connects to /api/detection/stream via EventSource and receives
 * real-time detection events. EventSource auto-reconnects on disconnect.
 *
 * Named SSE events:
 * - 'detection': { detections: [...], timestamp: number }
 * - 'heartbeat': {}
 */

import { ref } from 'vue'

/**
 * Open an SSE connection to the detection stream.
 *
 * @param {function} onDetection - callback({detections, timestamp}) for each detection event
 * @param {function} onStatusChange - callback(status: 'connecting'|'connected'|'reconnecting'|'closed')
 * @returns {{ close: function, status: import('vue').Ref<string> }}
 */
export function connectDetectionStream(onDetection, onStatusChange) {
  const status = ref('connecting')

  const eventSource = new EventSource('/api/detection/stream', { withCredentials: true })

  eventSource.addEventListener('detection', (event) => {
    const data = JSON.parse(event.data)
    onDetection(data)
    if (status.value !== 'connected') {
      status.value = 'connected'
      onStatusChange('connected')
    }
  })

  eventSource.addEventListener('heartbeat', () => {
    if (status.value !== 'connected') {
      status.value = 'connected'
      onStatusChange('connected')
    }
  })

  eventSource.onerror = () => {
    if (status.value !== 'reconnecting') {
      status.value = 'reconnecting'
      onStatusChange('reconnecting')
    }
  }

  eventSource.onopen = () => {
    status.value = 'connected'
    onStatusChange('connected')
  }

  return {
    close: () => {
      eventSource.close()
      status.value = 'closed'
      onStatusChange('closed')
    },
    status,
  }
}
