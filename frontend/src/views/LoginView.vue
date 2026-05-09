<template>
  <div class="min-h-screen bg-black relative overflow-hidden">

    <!-- MJPEG camera feed (dynamic src to prevent Vite static import resolution) -->
    <img
      id="login-camera-img"
      ref="streamImg"
      :src="streamUrl"
      class="absolute inset-0 w-full h-full object-cover"
      @load="onStreamLoad"
      @error="onStreamError"
    />

    <!-- Error overlay (when camera fails) -->
    <div v-if="cameraStatus === 'error'" class="absolute inset-0 bg-black flex flex-col items-center justify-center">
      <div class="bg-red-500 w-12 h-12 rounded-full mb-4 flex items-center justify-center">
        <svg class="w-6 h-6 text-white" fill="none" stroke="currentColor" viewBox="0 0 24 24">
          <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12" />
        </svg>
      </div>
      <p class="text-white text-lg font-medium">摄像头未连接，正在重连...</p>
      <p class="text-white/80 text-base mt-2">请检查摄像头是否正确连接</p>
    </div>

    <!-- Scan frame overlay (when camera connected, scanning) -->
    <template v-if="cameraStatus === 'connected'">
      <!-- Scan frame: 280x280px centered with animated corner brackets -->
      <div class="w-[280px] h-[280px] absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 animate-pulse">
        <!-- Top-left corner -->
        <div class="absolute top-0 left-0 w-10 h-10 border-t-[3px] border-l-[3px] border-[#1e40af]"></div>
        <!-- Top-right corner -->
        <div class="absolute top-0 right-0 w-10 h-10 border-t-[3px] border-r-[3px] border-[#1e40af]"></div>
        <!-- Bottom-left corner -->
        <div class="absolute bottom-0 left-0 w-10 h-10 border-b-[3px] border-l-[3px] border-[#1e40af]"></div>
        <!-- Bottom-right corner -->
        <div class="absolute bottom-0 right-0 w-10 h-10 border-b-[3px] border-r-[3px] border-[#1e40af]"></div>
      </div>

      <!-- Status text -->
      <div class="absolute bottom-24 left-0 right-0 text-center">
        <p class="text-xl text-white/80">
          {{ faceStatus === 'scanning' ? '正在扫描人脸...' : faceStatus === 'detected' ? '检测到人脸，正在识别...' : '识别成功' }}
        </p>
      </div>
    </template>

    <!-- Matched flash overlay -->
    <div
      v-if="faceStatus === 'matched'"
      class="absolute inset-0 bg-green-500 pointer-events-none matched-flash"
    ></div>

    <!-- "Manual login" link (always visible at bottom) -->
    <button
      v-if="!showKeypad"
      class="absolute bottom-8 left-0 right-0 text-center text-lg text-white/80 hover:text-white transition-colors"
      @click="showKeypad = true"
    >
      手动登录
    </button>

    <!-- Keypad drawer: backdrop -->
    <div
      v-if="showKeypad"
      class="fixed inset-0 bg-black/40 z-40"
      style="transition: opacity 200ms"
      @click="showKeypad = false"
    ></div>

    <!-- Keypad drawer: panel -->
    <div
      class="fixed bottom-0 left-0 right-0 bg-white rounded-t-2xl p-6 z-50"
      :class="showKeypad ? 'translate-y-0' : 'translate-y-full'"
      style="transition: transform 300ms ease-out"
    >
      <label class="block text-base font-medium text-gray-700 mb-2 text-center">请输入工号</label>

      <!-- 5-digit display -->
      <div class="flex gap-2 mb-2">
        <div
          v-for="i in 5"
          :key="i"
          class="flex-1 h-[60px] border-2 rounded-lg flex items-center justify-center text-2xl font-bold"
          :class="i <= employeeId.length ? 'border-primary text-gray-900' : 'border-gray-300 text-gray-300'"
        >
          {{ employeeId[i - 1] || '' }}
        </div>
      </div>
      <p v-if="error" class="text-red-600 text-base mb-2 text-center">{{ error }}</p>

      <!-- Numeric keypad -->
      <div class="grid grid-cols-3 gap-2 mb-4">
        <button
          v-for="key in keys"
          :key="key"
          type="button"
          @click="pressKey(key)"
          class="h-[60px] rounded-lg text-2xl font-bold active:scale-95 transition-transform select-none"
          :class="key === 'del' ? 'bg-gray-200 text-gray-700 active:bg-gray-300' : 'bg-gray-100 text-gray-900 active:bg-gray-200'"
        >
          {{ key === 'del' ? '⌫' : key }}
        </button>
      </div>

      <!-- Login button -->
      <button
        @click="handleLogin"
        :disabled="loading || employeeId.length !== 5"
        class="w-full py-4 min-h-[60px] bg-primary text-white rounded-lg text-lg font-medium hover:bg-primary-hover disabled:opacity-50 disabled:cursor-not-allowed active:scale-[0.98] transition-transform"
      >
        {{ loading ? '登录中...' : '登录' }}
      </button>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted, onUnmounted } from 'vue'
import { useRouter } from 'vue-router'
import { useAuthStore } from '@/stores/auth'

const keys = ['1', '2', '3', '4', '5', '6', '7', '8', '9', '清空', '0', 'del']

const employeeId = ref('')
const error = ref('')
const loading = ref(false)
const showKeypad = ref(false)
const streamUrl = ref('/api/camera/login-stream')
const cameraStatus = ref('loading')   // 'loading' | 'connected' | 'error'
const faceStatus = ref('scanning')    // 'scanning' | 'detected' | 'matched'
const recognizing = ref(false)

const router = useRouter()
const auth = useAuthStore()

let captureInterval = null
let reconnectTimer = null

// --- Camera stream management (matches CameraView.vue pattern) ---

function onStreamLoad() {
  cameraStatus.value = 'connected'
  if (reconnectTimer) {
    clearTimeout(reconnectTimer)
    reconnectTimer = null
  }
  startFaceRecognition()
}

function onStreamError() {
  cameraStatus.value = 'error'
  attemptReconnect()
}

function attemptReconnect() {
  if (reconnectTimer) clearTimeout(reconnectTimer)
  reconnectTimer = setTimeout(() => {
    cameraStatus.value = 'error'
    // Force reconnect via cache-busting query param
    streamUrl.value = `/api/camera/login-stream?t=${Date.now()}`
  }, 3000)
}

// --- Face recognition loop ---

function startFaceRecognition() {
  if (captureInterval) clearInterval(captureInterval)
  captureInterval = setInterval(captureAndRecognize, 1500)  // 1.5 second interval per RESEARCH.md
}

function stopFaceRecognition() {
  if (captureInterval) {
    clearInterval(captureInterval)
    captureInterval = null
  }
}

async function captureAndRecognize() {
  if (recognizing.value || faceStatus.value === 'matched') return
  recognizing.value = true

  try {
    const imgEl = document.querySelector('#login-camera-img')
    if (!imgEl || !imgEl.complete) return

    // Capture frame (LoginView owns the img element)
    const canvas = document.createElement('canvas')
    const ctx = canvas.getContext('2d')
    // Use original frame size for accurate face detection
    // HOG detector needs sufficient resolution; downscaling loses small faces
    canvas.width = imgEl.naturalWidth || imgEl.width || 1920
    canvas.height = imgEl.naturalHeight || imgEl.height || 1080
    ctx.drawImage(imgEl, 0, 0, canvas.width, canvas.height)
    // Use lower JPEG quality to keep upload size reasonable
    const imageData = canvas.toDataURL('image/jpeg', 0.7)

    // Show "detected" status while waiting for API response
    faceStatus.value = 'detected'

    // Pass captured imageData to store (store does API call + state mutation only)
    const matched = await auth.faceLogin(imageData)
    if (matched) {
      faceStatus.value = 'matched'
      // Brief flash then navigate (D-03: auto-login)
      setTimeout(() => {
        router.push({ name: 'main' })
      }, 300)  // 200ms flash + 100ms buffer
    } else {
      faceStatus.value = 'scanning'  // Silent retry (D-04)
    }
  } catch {
    faceStatus.value = 'scanning'  // Silent failure (D-04)
  } finally {
    recognizing.value = false
  }
}

// --- Keypad logic (preserved from existing LoginView) ---

function pressKey(key) {
  error.value = ''
  if (key === 'del') {
    employeeId.value = employeeId.value.slice(0, -1)
  } else if (key === '清空') {
    employeeId.value = ''
  } else if (employeeId.value.length < 5) {
    employeeId.value += key
  }
}

async function handleLogin() {
  if (employeeId.value.length !== 5) {
    error.value = '请输入完整的5位工号'
    return
  }
  error.value = ''
  loading.value = true
  try {
    await auth.login(employeeId.value)
    router.push({ name: 'main' })
  } catch (e) {
    error.value = e.message || '登录失败，请重试'
  } finally {
    loading.value = false
  }
}

// --- Lifecycle ---

onMounted(() => {
  // Face recognition starts when camera stream loads (onStreamLoad)
})

onUnmounted(() => {
  stopFaceRecognition()
  if (reconnectTimer) clearTimeout(reconnectTimer)
})
</script>

<style scoped>
@keyframes matched-flash {
  0% { opacity: 0; }
  50% { opacity: 0.2; }
  100% { opacity: 0; }
}

.matched-flash {
  animation: matched-flash 200ms ease-out forwards;
}
</style>
