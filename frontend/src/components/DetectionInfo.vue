<template>
  <div class="flex items-center gap-2">
    <span class="w-2.5 h-2.5 rounded-full shrink-0" :class="statusDotClass"></span>
    <template v-if="detection.accumulatedList.length > 0">
      <span
        v-for="(det, idx) in detection.accumulatedList"
        :key="det.class_name"
        class="flex items-center gap-1 text-sm text-white/90"
      >
        <span class="font-medium">{{ det.class_name }}</span>
        <span
          class="px-1.5 py-0.5 rounded text-xs font-semibold"
          :class="confidenceClass(det.confidence)"
        >
          {{ Math.round(det.confidence * 100) }}%
        </span>
        <span v-if="idx < detection.accumulatedList.length - 1" class="text-white/50 mx-0.5">|</span>
      </span>
    </template>
    <span v-else class="text-sm text-white/60">等待检测...</span>
  </div>
</template>

<script setup>
import { computed } from 'vue'
import { useDetectionStore } from '@/stores/detection'

const detection = useDetectionStore()

const statusDotClass = computed(() => {
  switch (detection.streamStatus) {
    case 'connected':
      return 'bg-green-400'
    case 'reconnecting':
      return 'bg-amber-400 animate-pulse'
    default:
      return 'bg-white/40'
  }
})

function confidenceClass(confidence) {
  if (confidence >= 0.9) return 'bg-green-500/30 text-green-100'
  if (confidence >= 0.8) return 'bg-blue-500/30 text-blue-100'
  return 'bg-amber-500/30 text-amber-100'
}
</script>
