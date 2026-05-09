<template>
  <div class="h-screen overflow-hidden bg-gray-100 flex flex-col">
    <!-- Header -->
    <div class="bg-primary text-white px-4 py-3 flex justify-between items-center shrink-0">
      <h1 class="text-xl font-bold">YOLO模型管理</h1>
      <button @click="router.push({ name: 'main' })"
        class="text-white border border-white rounded px-5 py-4 min-h-[60px] hover:bg-primary-hover">
        返回
      </button>
    </div>

    <div class="flex-1 overflow-y-auto px-4 py-3 space-y-6">

      <!-- Step indicator -->
      <div class="flex gap-2 items-center">
        <span class="text-sm font-medium" :class="step >= 1 ? 'text-primary' : 'text-gray-400'">1.上传模型</span>
        <span class="text-gray-300">→</span>
        <span class="text-sm font-medium" :class="step >= 2 ? 'text-primary' : 'text-gray-400'">2.配置映射</span>
        <span class="text-gray-300">→</span>
        <span class="text-sm font-medium" :class="step >= 3 ? 'text-primary' : 'text-gray-400'">3.启用检测</span>
      </div>

      <!-- Step 1: Upload -->
      <div class="bg-white rounded-lg shadow p-4" v-if="step === 1">
        <h2 class="text-lg font-bold mb-4">上传YOLO模型</h2>

        <!-- Upload area -->
        <div class="border-2 border-dashed border-gray-300 rounded-lg p-8 text-center"
             :class="{'border-primary bg-blue-50': isDragging}">
          <input type="file" accept=".pt" @change="handleFileSelect" ref="fileInput"
                 class="hidden" />
          <div v-if="!selectedFile">
            <p class="text-lg text-gray-600 mb-4">点击选择或拖拽YOLO .pt模型文件</p>
            <button @click="fileInput.click()"
              class="bg-primary text-white rounded px-6 py-3 min-h-[60px] text-lg font-bold">
              选择文件
            </button>
          </div>
          <div v-else>
            <p class="text-lg font-medium text-gray-900 mb-2">{{ selectedFile.name }}</p>
            <p class="text-sm text-gray-500 mb-4">点击"上传"按钮开始上传</p>
            <button v-if="!store.uploading" @click="handleUpload"
              class="bg-primary text-white rounded px-6 py-3 min-h-[60px] text-lg font-bold">
              开始上传
            </button>
            <div v-else class="text-blue-600 text-lg">上传中...</div>
          </div>
        </div>

        <p v-if="uploadError" class="text-red-600 mt-2">{{ uploadError }}</p>
        <p class="text-sm text-gray-500 mt-2">文件大小限制: 200MB</p>

        <!-- Uploaded model info -->
        <div v-if="store.hasModel" class="mt-4 p-3 bg-green-50 rounded border border-green-200">
          <p class="text-green-800 font-medium">已上传模型: {{ store.modelName || 'best.pt' }}</p>
        </div>

        <!-- Next button -->
        <div class="mt-4 flex justify-end" v-if="store.hasModel">
          <button @click="step = 2; loadMappingData()"
            class="bg-primary text-white rounded px-6 py-3 min-h-[60px] text-lg font-bold">
            下一步：配置映射
          </button>
        </div>
      </div>

      <!-- Step 2: Smart Mapping -->
      <div class="bg-white rounded-lg shadow p-4" v-if="step === 2">
        <h2 class="text-lg font-bold mb-4">类别映射配置</h2>
        <p class="text-sm text-gray-600 mb-4">
          已匹配的类别自动关联，未匹配的类别请选择或输入大类名称
        </p>

        <div class="space-y-3">
          <div v-for="(state, classId) in store.mappingState" :key="classId"
               class="border border-gray-200 rounded-lg p-4"
               :class="{'bg-green-50 border-green-300': state.status === 'matched', 'bg-yellow-50 border-yellow-300': state.status === 'unmatched'}">

            <!-- Class ID and model name -->
            <div class="flex items-center gap-3 mb-2">
              <span class="bg-gray-200 text-gray-800 rounded px-2 py-1 text-sm font-mono">
                ID {{ classId }}
              </span>
              <span class="font-medium">{{ store.extractedClasses[classId] }}</span>
              <span v-if="state.status === 'matched'" class="text-green-600 text-sm">✓ 已匹配</span>
              <span v-else class="text-yellow-600 text-sm">⚠ 需配置</span>
            </div>

            <!-- Category selector for unmatched -->
            <div v-if="state.status === 'unmatched'" class="flex gap-2 items-center">
              <select v-if="usedCategories.length > 0" v-model="state.category_name"
                      @change="state.new_category = ''"
                      class="min-h-[60px] flex-1 rounded border px-2 text-lg">
                <option value="">选择已定义大类</option>
                <option v-for="cat in usedCategories" :key="cat" :value="cat">{{ cat }}</option>
              </select>
              <span v-if="usedCategories.length > 0" class="text-gray-400">或</span>
              <input v-model="state.new_category" @input="state.category_name = ''" type="text"
                     :placeholder="usedCategories.length > 0 ? '输入新大类名称' : '输入大类名称（如：切刀类）'"
                     class="min-h-[60px] flex-1 rounded border px-2 text-lg" />
            </div>
            <div v-else class="text-gray-700 text-lg">
              映射到: <span class="font-bold">{{ state.category_name }}</span>
            </div>
          </div>
        </div>

        <!-- Prompt: configure spare parts -->
        <div v-if="showSparePartPrompt" class="mt-4 p-4 bg-blue-50 rounded-lg border border-blue-200">
          <p class="text-lg font-medium mb-3">是否现在配置备件型号？</p>
          <p class="text-sm text-gray-600 mb-3">您可以为每个大类添加对应的备件型号规格</p>
          <div class="flex gap-2">
            <button @click="goToSpareParts"
              class="bg-primary text-white rounded px-4 py-2 min-h-[60px] text-base font-bold flex-1">
              是，去配置
            </button>
            <button @click="showSparePartPrompt = false"
              class="bg-gray-200 text-gray-700 rounded px-4 py-2 min-h-[60px] text-base flex-1">
              稍后再说
            </button>
          </div>
        </div>

        <p v-if="mappingError" class="text-red-600 mt-2">{{ mappingError }}</p>

        <div class="mt-4 flex justify-between">
          <button @click="step = 1"
            class="bg-gray-200 text-gray-700 rounded px-6 py-3 min-h-[60px] text-lg">
            上一步
          </button>
          <button @click="handleSaveMappings"
            class="bg-primary text-white rounded px-6 py-3 min-h-[60px] text-lg font-bold">
            保存映射
          </button>
        </div>
      </div>

      <!-- Step 3: Enable/Disable YOLO -->
      <div class="bg-white rounded-lg shadow p-4" v-if="step === 3">
        <h2 class="text-lg font-bold mb-4">检测器控制</h2>

        <!-- Current status -->
        <div class="p-4 rounded-lg mb-4"
             :class="{'bg-green-50 border border-green-300': store.detectorType === 'yolo', 'bg-gray-50 border border-gray-300': store.detectorType === 'mock'}">
          <p class="text-lg font-medium">
            当前检测器: <span class="font-bold">{{ store.detectorType === 'yolo' ? 'YOLO真实检测' : '模拟检测(Mock)' }}</span>
          </p>
          <p class="text-sm text-gray-600 mt-1">
            {{ store.hasModel ? '模型文件已上传' : '请先上传模型文件' }}
          </p>
        </div>

        <!-- Control buttons -->
        <div class="flex gap-3">
          <button v-if="store.detectorType === 'mock'" @click="handleEnable"
            :disabled="!store.hasModel || store.loading"
            class="flex-1 bg-green-600 text-white rounded px-4 py-3 min-h-[60px] text-lg font-bold disabled:bg-gray-300 disabled:cursor-not-allowed">
            {{ store.loading ? '启用中...' : '启用YOLO检测' }}
          </button>
          <button v-else @click="handleDisable"
            :disabled="store.loading"
            class="flex-1 bg-red-600 text-white rounded px-4 py-3 min-h-[60px] text-lg font-bold disabled:bg-gray-300">
            {{ store.loading ? '切换中...' : '切换回模拟检测' }}
          </button>
        </div>

        <p v-if="enableError" class="text-red-600 mt-2">{{ enableError }}</p>

        <div class="mt-4 flex justify-between">
          <button @click="step = 2"
            class="bg-gray-200 text-gray-700 rounded px-6 py-3 min-h-[60px] text-lg">
            上一步
          </button>
          <button @click="router.push({ name: 'main' })"
            class="bg-primary text-white rounded px-6 py-3 min-h-[60px] text-lg font-bold">
            完成
          </button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted, computed } from 'vue'
import { useRouter } from 'vue-router'
import { useModelUploadStore } from '@/stores/modelUpload'
import { uploadModel } from '@/api/modelUpload'

const router = useRouter()
const store = useModelUploadStore()

const step = ref(1)
const selectedFile = ref(null)
const fileInput = ref(null)
const isDragging = ref(false)
const uploadError = ref(null)
const mappingError = ref(null)
const enableError = ref(null)
const showSparePartPrompt = ref(false)

// Categories already defined by user in current mapping session
const usedCategories = computed(() => {
  const cats = new Set()
  for (const state of Object.values(store.mappingState)) {
    if (state.status === 'matched' && state.category_name) {
      cats.add(state.category_name)
    }
    if (state.new_category) {
      cats.add(state.new_category)
    }
  }
  return [...cats].sort()
})

onMounted(async () => {
  await store.loadStatus()
})

function handleFileSelect(e) {
  const file = e.target.files[0]
  if (file && !file.name.toLowerCase().endsWith('.pt')) {
    uploadError.value = '仅支持 .pt 模型文件'
    selectedFile.value = null
    return
  }
  selectedFile.value = file
  uploadError.value = null
}

async function handleUpload() {
  if (!selectedFile.value) return
  uploadError.value = null
  store.uploading = true
  try {
    const result = await uploadModel(selectedFile.value)
    store.initMappingState(result.classes)
    await store.loadStatus()
    selectedFile.value = null
  } catch (e) {
    uploadError.value = e.message
  } finally {
    store.uploading = false
  }
}

async function loadMappingData() {
  await store.loadStatus()
  if (Object.keys(store.mappingState).length === 0 && Object.keys(store.extractedClasses).length > 0) {
    store.initMappingState(store.extractedClasses)
  }
}

async function handleSaveMappings() {
  mappingError.value = null
  try {
    await store.saveMappings()
    await store.loadStatus()
    showSparePartPrompt.value = true
  } catch (e) {
    mappingError.value = e.message
  }
}

function goToSpareParts() {
  router.push({ name: 'yolo' })
}

async function handleEnable() {
  enableError.value = null
  try {
    await store.enable()
  } catch (e) {
    enableError.value = e.message
  }
}

async function handleDisable() {
  enableError.value = null
  try {
    await store.disable()
  } catch (e) {
    enableError.value = e.message
  }
}
</script>
