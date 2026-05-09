<template>
  <canvas ref="canvasEl" class="absolute inset-0 w-full h-full pointer-events-none" />
</template>

<script setup>
import { ref, watch } from 'vue'
import { useResizeObserver } from '@vueuse/core'

const props = defineProps({
  imgEl: { type: Object, default: null },
  detections: { type: Array, default: () => [] },
  sourceWidth: { type: Number, default: 0 },
  sourceHeight: { type: Number, default: 0 },
})

const canvasEl = ref(null)

/**
 * Compute the rendered rectangle of an object-contain image inside its container.
 * Mirrors CSS object-contain: the image fits entirely, centered, with letterboxing.
 */
function computeContainRect(containerW, containerH, naturalW, naturalH) {
  if (!naturalW || !naturalH) return null
  const imgAspect = naturalW / naturalH
  const containerAspect = containerW / containerH

  if (imgAspect > containerAspect) {
    // Image wider than container: width fills, height is letterboxed
    const renderW = containerW
    const renderH = containerW / imgAspect
    return { renderW, renderH, offsetX: 0, offsetY: (containerH - renderH) / 2 }
  } else {
    // Image taller than container: height fills, width is letterboxed
    const renderH = containerH
    const renderW = containerH * imgAspect
    return { renderW, renderH, offsetX: (containerW - renderW) / 2, offsetY: 0 }
  }
}

/**
 * Draw a single detection bounding box with label on the canvas.
 */
function drawBox(ctx, det, rect, srcW, srcH) {
  const [x1, y1, x2, y2] = det.bbox
  const scaleX = rect.renderW / srcW
  const scaleY = rect.renderH / srcH

  const cx = rect.offsetX + x1 * scaleX
  const cy = rect.offsetY + y1 * scaleY
  const cw = (x2 - x1) * scaleX
  const ch = (y2 - y1) * scaleY

  // Draw bounding box
  ctx.strokeStyle = '#00FF00'
  ctx.lineWidth = 2
  ctx.strokeRect(cx, cy, cw, ch)

  // Draw label
  const label = `${det.class_name} ${Math.round(det.confidence * 100)}%`
  ctx.font = 'bold 16px sans-serif'
  const textMetrics = ctx.measureText(label)
  const textHeight = 18
  const padding = 4

  // Position label above box, or below if too close to top edge
  const labelAboveBox = cy < 22 + padding
  const labelX = cx
  const labelY = labelAboveBox ? cy + ch + 2 : cy - 2
  const bgY = labelAboveBox ? cy + ch : cy - textHeight - padding
  const bgH = textHeight + padding

  // Label background
  ctx.fillStyle = 'rgba(0,0,0,0.7)'
  ctx.fillRect(labelX, bgY, textMetrics.width + padding * 2, bgH)

  // Label text
  ctx.fillStyle = '#FFFFFF'
  ctx.textBaseline = 'top'
  ctx.fillText(label, labelX + padding, bgY + padding / 2)
}

/**
 * Main draw function: clear canvas, compute contain rect, draw all boxes.
 */
function draw() {
  const canvas = canvasEl.value
  const img = props.imgEl
  if (!canvas || !img || !props.sourceWidth || !props.sourceHeight) return

  // Set canvas bitmap size to match container size (not CSS size)
  canvas.width = img.clientWidth
  canvas.height = img.clientHeight

  const ctx = canvas.getContext('2d')
  ctx.clearRect(0, 0, canvas.width, canvas.height)

  if (!props.detections || props.detections.length === 0) return

  const rect = computeContainRect(canvas.width, canvas.height, props.sourceWidth, props.sourceHeight)
  if (!rect) return

  for (const det of props.detections) {
    drawBox(ctx, det, rect, props.sourceWidth, props.sourceHeight)
  }
}

// Redraw on container resize
useResizeObserver(canvasEl, () => draw())

// Redraw when detections or source dimensions change
watch(
  () => [props.detections, props.sourceWidth, props.sourceHeight],
  () => draw(),
  { deep: true }
)
</script>
