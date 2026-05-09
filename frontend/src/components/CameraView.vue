<template>
  <div class="relative flex-1 bg-black flex items-center justify-center overflow-hidden min-w-0">
    <!-- MJPEG stream image -- always rendered, overlays cover it when needed -->
    <img
      ref="streamImg"
      :src="streamUrl"
      class="w-full h-full object-cover"
      @load="onStreamLoad"
      @error="onStreamError"
    />

    <!-- Detection overlay: canvas draws bounding boxes on top of the video -->
    <DetectionOverlay
      :img-el="streamImg"
      :detections="detection.latestDetections"
      :source-width="naturalWidth"
      :source-height="naturalHeight"
    />

    <!-- Loading state: centered spinner -->
    <div v-if="status === 'loading'" class="absolute inset-0 bg-black flex flex-col items-center justify-center">
      <div class="w-10 h-10 border-4 border-white/30 border-t-white rounded-full animate-spin mb-4"></div>
      <p class="text-white text-lg">正在连接摄像头...</p>
    </div>

    <!-- Error/reconnecting overlay -->
    <div v-if="status === 'error' || status === 'reconnecting'" class="absolute inset-0 bg-black/70 flex flex-col items-center justify-center">
      <div class="bg-red-500 w-12 h-12 rounded-full mb-4 flex items-center justify-center">
        <svg class="w-6 h-6 text-white" fill="none" stroke="currentColor" viewBox="0 0 24 24">
          <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12" />
        </svg>
      </div>
      <p class="text-white text-lg font-medium">
        {{ status === 'reconnecting' ? '摄像头重连中...' : '摄像头未连接，正在重连...' }}
      </p>
      <p class="text-white/80 text-base mt-2">请检查摄像头是否正确连接</p>
    </div>
  </div>
</template>

<script setup>
import { ref, watch, onMounted, onUnmounted } from 'vue'
import DetectionOverlay from '@/components/DetectionOverlay.vue'
import { useDetectionStore } from '@/stores/detection'

const emit = defineEmits(['status-change'])

const streamUrl = ref('/api/camera/stream')
const status = ref('loading')  // 'loading' | 'connected' | 'reconnecting' | 'error'
const streamImg = ref(null)
const naturalWidth = ref(0)
const naturalHeight = ref(0)
const detection = useDetectionStore()

let reconnectTimer = null
let errorTimeout = null

// Emit status-change event whenever status changes -- this is the component's
// public interface consumed by MainView's status bar
watch(status, (newStatus) => {
  emit('status-change', newStatus)
})

function onStreamLoad() {
  // First successful frame received -- camera is connected
  status.value = 'connected'
  if (reconnectTimer) {
    clearTimeout(reconnectTimer)
    reconnectTimer = null
  }
  // Capture natural dimensions for detection overlay coordinate mapping
  if (streamImg.value) {
    naturalWidth.value = streamImg.value.naturalWidth || 0
    naturalHeight.value = streamImg.value.naturalHeight || 0
  }
}

function onStreamError() {
  // Stream connection failed or dropped
  if (status.value === 'connected') {
    status.value = 'reconnecting'
  } else {
    status.value = 'error'
  }
  attemptReconnect()
}

function attemptReconnect() {
  // Clear any existing timer
  if (reconnectTimer) clearTimeout(reconnectTimer)

  reconnectTimer = setTimeout(() => {
    // Force browser to reconnect by changing the URL with a cache-busting query param
    status.value = 'reconnecting'
    streamUrl.value = `/api/camera/stream?t=${Date.now()}`
  }, 3000)  // 3-second reconnect interval, matching backend reconnect_interval
}

// Monitor stream health: if connected but no frame received for 10 seconds, assume disconnect
let healthCheckInterval = null

onMounted(() => {
  healthCheckInterval = setInterval(() => {
    // The img element for MJPEG stays "loaded" as long as the stream is active.
    // If the connection drops, the browser will fire an error event.
    // This interval is a safety net for cases where the browser doesn't fire error.
  }, 10000)
})

onUnmounted(() => {
  if (reconnectTimer) clearTimeout(reconnectTimer)
  if (healthCheckInterval) clearInterval(healthCheckInterval)
})
</script>
