<template>
  <div class="h-screen overflow-hidden bg-gray-100 flex flex-col">
    <!-- Compact header: title + info + nav in a single line -->
    <div class="bg-primary text-white px-4 py-1.5 flex flex-wrap justify-between items-center gap-2 min-h-[44px]">
      <h1 class="text-base font-bold shrink-0">备件领用系统</h1>

      <!-- Inline info strip -->
      <div class="flex items-center gap-3 text-sm text-white/90 flex-wrap">
        <span>{{ auth.employee?.name }}</span>
        <span class="text-white/40">|</span>
        <span>{{ auth.shiftInfo?.class_name }} {{ auth.shiftInfo?.shift_name }}</span>
        <span class="text-white/40">|</span>
        <DetectionInfo />
      </div>

      <!-- Nav buttons -->
      <div class="flex gap-2">
        <!-- Admin nav toggle (always visible to admin) -->
        <button
          v-if="auth.isAdmin"
          @click="adminNavCollapsed = !adminNavCollapsed"
          class="text-white border border-white/50 rounded px-3 py-2 min-h-[44px] text-sm hover:bg-primary-hover active:bg-primary-hover"
        >
          {{ adminNavCollapsed ? '▶' : '▼' }} 管理
        </button>
        <!-- Collapsible admin nav buttons -->
        <div v-show="!adminNavCollapsed" class="flex gap-2">
          <button
            v-if="auth.isAdmin"
            @click="router.push({ name: 'inventory' })"
            class="text-white border border-white/50 rounded px-3 py-2 min-h-[44px] text-sm hover:bg-primary-hover active:bg-primary-hover"
          >
            库存管理
          </button>
          <button
            v-if="auth.isAdmin"
            @click="router.push({ name: 'adjustment' })"
            class="text-white border border-white/50 rounded px-3 py-2 min-h-[44px] text-sm hover:bg-primary-hover active:bg-primary-hover"
          >
            库存调整
          </button>
          <button
            v-if="auth.isAdmin"
            @click="router.push({ name: 'warnings' })"
            class="text-white border border-white/50 rounded px-3 py-2 min-h-[44px] text-sm hover:bg-primary-hover active:bg-primary-hover"
          >
            预警记录
          </button>
          <button
            v-if="auth.isAdmin"
            @click="router.push({ name: 'yolo' })"
            class="text-white border border-white/50 rounded px-3 py-2 min-h-[44px] text-sm hover:bg-primary-hover active:bg-primary-hover"
          >
            YOLO配置
          </button>
          <button
            v-if="auth.isAdmin"
            @click="router.push({ name: 'model-upload' })"
            class="text-white border border-white/50 rounded px-3 py-2 min-h-[44px] text-sm hover:bg-primary-hover active:bg-primary-hover"
          >
            模型管理
          </button>
          <button
            v-if="auth.isAdmin"
            @click="router.push({ name: 'shift-calendar' })"
            class="text-white border border-white/50 rounded px-3 py-2 min-h-[44px] text-sm hover:bg-primary-hover active:bg-primary-hover"
          >
            工厂日历
          </button>
        </div>
        <!-- Always-visible buttons -->
        <button
          @click="router.push({ name: 'history' })"
          class="text-white border border-white/50 rounded px-3 py-2 min-h-[44px] text-sm hover:bg-primary-hover active:bg-primary-hover"
        >
          领用记录
        </button>
        <button
          @click="handleLogout"
          class="text-white border border-white/50 rounded px-3 py-2 min-h-[44px] text-sm hover:bg-primary-hover active:bg-primary-hover"
        >
          注销
        </button>
      </div>
    </div>

    <!-- Video + Panel area: left-right layout -->
    <div class="flex-1 min-h-0 flex">
      <div class="flex-1 min-w-0 relative">
        <CameraView ref="cameraView" @status-change="onCameraStatusChange" class="w-full h-full" />
        <!-- Manual add floating button (always visible) -->
        <button
          @click="showManualAdd = true"
          class="absolute bottom-4 left-4 z-10 bg-white shadow-lg rounded-full px-6 min-h-[60px] text-primary font-bold text-base"
        >
          + 手动添加
        </button>
      </div>
      <SelectionPanel v-if="requisition.isActive" @confirm="showConfirmPanel = true" />
    </div>

    <!-- Thin status bar -->
    <div class="bg-gray-200 py-1 px-4 flex items-center gap-4">
      <div class="flex items-center gap-2">
        <span class="w-3 h-3 rounded-full" :class="statusDotClass"></span>
        <span class="text-sm text-gray-700">{{ statusText }}</span>
      </div>
      <div class="flex items-center gap-2">
        <span class="w-3 h-3 rounded-full" :class="detectionStatusDotClass"></span>
        <span class="text-sm text-gray-700">{{ detectionStatusText }}</span>
      </div>
    </div>

    <!-- Manual add overlay (z-40) -->
    <ManualAddPanel
      v-if="showManualAdd"
      @close="showManualAdd = false"
    />

    <!-- Confirmation overlay (z-50) -->
    <ConfirmPanel
      v-if="showConfirmPanel"
      @submit-success="onSubmitSuccess"
      @close="showConfirmPanel = false"
    />

    <!-- Success page overlay (z-50) -->
    <SuccessPage
      v-if="showSuccessPage"
      :result="lastSubmitResult"
    />
  </div>
</template>

<script setup>
import { ref, computed, watch, onMounted, onUnmounted } from 'vue'
import { useRouter } from 'vue-router'
import { useAuthStore } from '@/stores/auth'
import { useDetectionStore } from '@/stores/detection'
import { useRequisitionStore } from '@/stores/requisition'
import { getModelsByCategory } from '@/api/sparePart'
import CameraView from '@/components/CameraView.vue'
import DetectionInfo from '@/components/DetectionInfo.vue'
import SelectionPanel from '@/components/SelectionPanel.vue'
import ConfirmPanel from '@/components/ConfirmPanel.vue'
import SuccessPage from '@/components/SuccessPage.vue'
import ManualAddPanel from '@/components/ManualAddPanel.vue'

const router = useRouter()
const auth = useAuthStore()
const detection = useDetectionStore()
const requisition = useRequisitionStore()
const cameraView = ref(null)
const cameraStatus = ref('loading')  // 'loading' | 'connected' | 'reconnecting' | 'error'
const showConfirmPanel = ref(false)
const showSuccessPage = ref(false)
const showManualAdd = ref(false)
const lastSubmitResult = ref(null)
const adminNavCollapsed = ref(false)

// Auto-logout: 30 minutes of inactivity (D-08, D-09) -- preserved exactly from Phase 1
const IDLE_TIMEOUT = 30 * 60 * 1000  // 30 minutes
const CHECK_INTERVAL = 60 * 1000     // Check every 60 seconds
let lastActivity = Date.now()
let intervalId = null

function resetTimer() {
  lastActivity = Date.now()
}

function onActivity() {
  resetTimer()
}

async function handleLogout() {
  await auth.logout()
  router.push({ name: 'login' })
}

function onCameraStatusChange(status) {
  cameraStatus.value = status
}

function onSubmitSuccess(result) {
  lastSubmitResult.value = result
  requisition.reset()
  showConfirmPanel.value = false
  showSuccessPage.value = true
}

const statusDotClass = computed(() => {
  switch (cameraStatus.value) {
    case 'connected':
      return 'bg-green-500'
    case 'reconnecting':
      return 'bg-amber-500 animate-pulse'
    case 'error':
      return 'bg-red-500'
    default:
      return 'bg-gray-400'
  }
})

const statusText = computed(() => {
  switch (cameraStatus.value) {
    case 'connected':
      return '摄像头已连接'
    case 'reconnecting':
      return '摄像头重连中...'
    case 'error':
      return '摄像头连接失败'
    default:
      return '正在连接摄像头...'
  }
})

const detectionStatusDotClass = computed(() => {
  switch (detection.streamStatus) {
    case 'connected':
      return 'bg-green-500'
    case 'reconnecting':
      return 'bg-amber-500 animate-pulse'
    case 'connecting':
      return 'bg-blue-400 animate-pulse'
    default:
      return 'bg-gray-400'
  }
})

const detectionStatusText = computed(() => {
  switch (detection.streamStatus) {
    case 'connected':
      return '检测已连接'
    case 'reconnecting':
      return '检测重连中...'
    case 'connecting':
      return '正在连接检测...'
    default:
      return '检测未连接'
  }
})

// Watch detection results: accumulate detected categories into cart
watch(() => detection.latestDetections, async (detections) => {
  if (!detections || detections.length === 0) return

  // Process each detected category
  for (const det of detections) {
    const category = det.class_name
    // Skip if this category is already in the cart
    if (requisition.hasCategory(category)) continue

    try {
      const data = await getModelsByCategory(category)
      requisition.addItem(category, data.models)
    } catch (err) {
      console.error('获取型号列表失败:', err)
    }
  }
}, { deep: true })

onMounted(() => {
  resetTimer()
  window.addEventListener('click', onActivity)
  window.addEventListener('touchstart', onActivity)
  window.addEventListener('keydown', onActivity)

  // Check idle timeout every 60 seconds
  intervalId = setInterval(async () => {
    if (Date.now() - lastActivity > IDLE_TIMEOUT) {
      await handleLogout()
    }
  }, CHECK_INTERVAL)

  // Start detection SSE stream
  detection.startStream()
})

onUnmounted(() => {
  window.removeEventListener('click', onActivity)
  window.removeEventListener('touchstart', onActivity)
  window.removeEventListener('keydown', onActivity)
  if (intervalId) {
    clearInterval(intervalId)
  }

  // Stop detection SSE stream
  detection.stopStream()
})
</script>
