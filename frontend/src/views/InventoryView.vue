<template>
  <div class="h-screen overflow-hidden bg-gray-100 flex flex-col">
    <!-- Header -->
    <div class="bg-primary text-white px-4 py-3 flex justify-between items-center shrink-0">
      <h1 class="text-xl font-bold">库存管理</h1>
      <button
        @click="router.push({ name: 'main' })"
        class="text-white border border-white rounded px-5 py-4 min-h-[60px] hover:bg-primary-hover"
      >
        返回
      </button>
    </div>

    <!-- Category filter pills bar — only from current model mappings -->
    <div class="bg-white shadow px-4 py-3 shrink-0">
      <div class="flex gap-2 overflow-x-auto shrink-0">
        <button
          @click="selectedCategory = ''"
          class="rounded-full px-4 py-2 shrink-0 min-h-[60px] transition-colors"
          :class="selectedCategory === '' ? 'bg-primary text-white' : 'bg-gray-100 text-gray-700 hover:bg-gray-200'"
        >
          全部
        </button>
        <button
          v-for="cat in mappingCategories"
          :key="cat"
          @click="selectedCategory = cat"
          class="rounded-full px-4 py-2 shrink-0 min-h-[60px] transition-colors"
          :class="selectedCategory === cat ? 'bg-primary text-white' : 'bg-gray-100 text-gray-700 hover:bg-gray-200'"
        >
          {{ cat }}
        </button>
      </div>
    </div>

    <!-- Table area -->
    <div class="flex-1 overflow-y-auto px-4 py-2">
      <!-- Loading state -->
      <div v-if="loading" class="flex flex-col items-center justify-center py-16 text-gray-600">
        <svg class="animate-spin h-10 w-10 text-primary mb-4" xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24">
          <circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4"></circle>
          <path class="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z"></path>
        </svg>
        <p class="text-base">正在加载...</p>
      </div>

      <!-- Error state -->
      <div v-else-if="error" class="bg-red-50 border border-red-200 rounded-lg px-4 py-3 text-red-600">
        加载库存数据失败，请检查网络后重试。
      </div>

      <!-- Empty state -->
      <div v-else-if="filteredItems.length === 0" class="flex flex-col items-center justify-center py-16 text-gray-600">
        <p class="text-lg font-medium">暂无备件数据</p>
        <p class="text-base mt-2">请在YOLO配置中添加备件型号。</p>
      </div>

      <!-- Data table -->
      <table v-else class="w-full bg-white rounded-lg shadow overflow-hidden">
        <thead>
          <tr class="bg-gray-50 border-b-2 border-gray-200">
            <th class="px-4 py-3 text-left text-base font-medium text-gray-700 w-32">备件大类</th>
            <th class="px-4 py-3 text-left text-base font-medium text-gray-700">备件型号</th>
            <th class="px-4 py-3 text-center text-base font-medium text-gray-700 w-28">当前库存</th>
            <th class="px-4 py-3 text-center text-base font-medium text-gray-700 w-36">安全库存</th>
            <th class="px-4 py-3 text-center text-base font-medium text-gray-700 w-28">状态</th>
            <th class="px-4 py-3 text-center text-base font-medium text-gray-700 w-20">操作</th>
          </tr>
        </thead>
        <tbody>
          <tr
            v-for="row in filteredItems"
            :key="row.id"
            class="border-b border-gray-200 hover:bg-gray-50 transition-colors"
          >
            <td class="px-4 py-3">
              <span class="inline-block bg-gray-100 text-gray-700 text-base rounded px-2 py-1">{{ row.category }}</span>
            </td>
            <td class="px-4 py-3">
              <div class="font-medium text-gray-900">{{ row.model_name }}</div>
              <div class="text-base text-gray-600">{{ row.spec }}</div>
            </td>
            <td class="px-4 py-3 text-center">
              <span class="font-bold text-gray-900">{{ row.stock_qty }}</span>
            </td>
            <td class="px-4 py-3">
              <div v-if="editingId === row.id" class="flex flex-col gap-1">
                <input type="number" v-model.number="editValue" min="0"
                  class="min-h-[60px] w-full rounded border px-2 text-center border-blue-500 focus:outline-none focus:ring-2 focus:ring-blue-300"
                  @keydown.escape="editingId = null" />
                <div v-if="saveError" class="text-base text-red-600 text-center">{{ saveError }}</div>
              </div>
              <span v-else class="text-gray-900">{{ row.safety_stock }}</span>
            </td>
            <td class="px-4 py-3 text-center">
              <span class="inline-flex items-center gap-1.5">
                <span class="w-3 h-3 rounded-full shrink-0" :class="getStatus(row).color"></span>
                <span class="text-base text-gray-700">{{ getStatus(row).label }}</span>
              </span>
            </td>
            <td class="px-4 py-3 text-center">
              <div v-if="editingId === row.id" class="flex gap-1 justify-center">
                <button @click="handleSave(row)"
                  class="bg-primary text-white rounded px-3 py-2 min-h-[60px] active:scale-95 transition-transform text-base">
                  保存
                </button>
                <button @click="editingId = null"
                  class="bg-gray-200 text-gray-700 rounded px-3 py-2 min-h-[60px] active:scale-95 transition-transform text-base">
                  取消
                </button>
              </div>
              <button v-else @click="editingId = row.id; editValue = row.safety_stock; saveError = null"
                class="bg-gray-100 text-gray-700 rounded px-4 py-2 min-h-[60px] active:scale-95 transition-transform text-base">
                编辑
              </button>
            </td>
          </tr>
        </tbody>
      </table>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { updateSafetyStock } from '@/api/inventory'

const router = useRouter()

const items = ref([])
const mappingCategories = ref([])
const selectedCategory = ref('')
const loading = ref(false)
const error = ref(null)
const editingId = ref(null)
const editValue = ref(0)
const saveError = ref(null)

const filteredItems = computed(() => {
  let result = items.value
  // Only show items in mapping categories
  if (mappingCategories.value.length > 0) {
    result = result.filter(i => mappingCategories.value.includes(i.category))
  }
  // Apply category filter
  if (selectedCategory.value) {
    result = result.filter(i => i.category === selectedCategory.value)
  }
  return result
})

function getStatus(row) {
  if (row.stock_qty === 0) return { label: '紧急', color: 'bg-red-500' }
  if (row.stock_qty <= row.safety_stock) return { label: '预警', color: 'bg-amber-500' }
  return { label: '正常', color: 'bg-green-500' }
}

async function handleSave(row) {
  if (!Number.isInteger(editValue.value) || editValue.value < 0) {
    saveError.value = '请输入非负整数'
    return
  }
  try {
    await updateSafetyStock(row.id, editValue.value)
    const idx = items.value.findIndex(i => i.id === row.id)
    if (idx >= 0) items.value[idx].safety_stock = editValue.value
    editingId.value = null
  } catch (err) {
    saveError.value = err.message
  }
}

async function loadData() {
  loading.value = true
  error.value = null
  try {
    // Fetch mapping categories
    const catResp = await fetch('/api/yolo-mappings/categories', { credentials: 'same-origin' })
    const catData = await catResp.json()
    mappingCategories.value = catData.categories || []
    // Fetch inventory items
    const resp = await fetch('/api/inventory/', { credentials: 'same-origin' })
    const data = await resp.json()
    items.value = data.items || []
  } catch (e) {
    error.value = e.message
  } finally {
    loading.value = false
  }
}

onMounted(() => {
  loadData()
})
</script>
