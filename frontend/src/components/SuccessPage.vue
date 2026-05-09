<template>
  <div class="absolute inset-0 z-50 bg-white flex flex-col items-center overflow-y-auto">
    <!-- Success icon -->
    <div class="w-16 h-16 rounded-full bg-green-500 flex items-center justify-center mt-8">
      <span class="text-white text-3xl font-bold">&#10003;</span>
    </div>

    <!-- Title -->
    <h2 class="text-2xl font-bold text-center mt-4">领用成功</h2>

    <!-- Photo evidence -->
    <div class="w-full max-w-lg px-4 mt-4">
      <!-- Skeleton placeholder while loading -->
      <div
        v-if="!photoLoaded && !photoError"
        class="w-full h-[30vh] bg-gray-200 animate-pulse rounded-lg"
      ></div>
      <!-- Fallback on error -->
      <div
        v-if="photoError"
        class="w-full h-[20vh] bg-gray-100 rounded-lg flex items-center justify-center"
      >
        <span class="text-gray-500 text-base">照片加载失败</span>
      </div>
      <!-- Actual photo -->
      <img
        v-show="photoLoaded && !photoError"
        :src="'/api/photos/' + result.photo_path"
        class="w-full max-h-[40vh] object-contain rounded-lg shadow-md"
        @load="photoLoaded = true"
        @error="onPhotoError"
      />
    </div>

    <!-- Record details card -->
    <div class="w-full max-w-lg px-4 mt-4">
      <div class="bg-gray-50 rounded-lg p-4 space-y-2">
        <div class="flex justify-between text-base">
          <span class="text-gray-700">操作员</span>
          <span class="text-gray-900 font-bold">
            {{ auth.employee?.name }} ({{ auth.employee?.employee_id }})
          </span>
        </div>
        <div class="flex justify-between text-base">
          <span class="text-gray-700">班次</span>
          <span class="text-gray-900 font-bold">
            {{ auth.shiftInfo?.class_name }} {{ auth.shiftInfo?.shift_name }}
          </span>
        </div>
        <div class="border-t border-gray-200 my-1"></div>
        <div v-for="record in result.records" :key="record.id" class="flex justify-between text-base">
          <span class="text-gray-700">备件</span>
          <span class="text-gray-900 font-bold">{{ record.model_name }} x{{ record.quantity }}</span>
        </div>
        <div class="border-t border-gray-200 my-1"></div>
        <div class="flex justify-between text-base">
          <span class="text-gray-700">时间</span>
          <span class="text-gray-900 font-bold">{{ result.records[0]?.created_at }}</span>
        </div>
      </div>
    </div>

    <!-- Countdown timer -->
    <p class="text-base text-amber-500 mt-4">
      将在 {{ countdown }} 秒后自动注销
    </p>

    <!-- Complete button -->
    <div class="w-full max-w-lg px-4 mt-4 pb-8">
      <button
        @click="handleComplete"
        class="w-full bg-primary min-h-[60px] text-white text-lg font-bold rounded-lg hover:bg-primary-hover active:bg-primary-hover"
      >
        完成
      </button>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted, onUnmounted } from 'vue'
import { useRouter } from 'vue-router'
import { useAuthStore } from '@/stores/auth'

const props = defineProps({
  result: {
    type: Object,
    required: true,
  },
})

const router = useRouter()
const auth = useAuthStore()

const countdown = ref(5)
const photoLoaded = ref(false)
const photoError = ref(false)
let countdownInterval = null

function onPhotoError() {
  photoError.value = true
}

async function handleComplete() {
  clearCountdown()
  await auth.logout()
  router.push({ name: 'login' })
}

function clearCountdown() {
  if (countdownInterval) {
    clearInterval(countdownInterval)
    countdownInterval = null
  }
}

onMounted(() => {
  countdownInterval = setInterval(async () => {
    countdown.value--
    if (countdown.value <= 0) {
      clearCountdown()
      await auth.logout()
      router.push({ name: 'login' })
    }
  }, 1000)
})

onUnmounted(() => {
  clearCountdown()
})
</script>
