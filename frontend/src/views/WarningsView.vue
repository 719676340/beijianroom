<template>
  <div class="h-screen overflow-hidden bg-gray-100 flex flex-col">
    <!-- Header -->
    <div class="bg-primary text-white px-4 py-3 flex justify-between items-center shrink-0">
      <h1 class="text-xl font-bold">预警记录</h1>
      <button
        @click="router.push({ name: 'main' })"
        class="text-white border border-white rounded px-5 py-4 min-h-[60px] hover:bg-primary-hover"
      >
        返回
      </button>
    </div>

    <!-- Filter bar -->
    <div class="bg-white shadow px-4 py-3 flex flex-wrap gap-3 items-center shrink-0">
      <div class="flex items-center gap-2">
        <label class="text-base text-gray-700">开始日期</label>
        <input
          type="date"
          v-model="startDate"
          class="min-h-[60px] rounded-lg border border-gray-300 px-2 w-40 text-base"
        />
      </div>
      <div class="flex items-center gap-2">
        <label class="text-base text-gray-700">结束日期</label>
        <input
          type="date"
          v-model="endDate"
          class="min-h-[60px] rounded-lg border border-gray-300 px-2 w-40 text-base"
        />
      </div>
      <button
        @click="queryWarnings"
        class="bg-primary text-white font-bold rounded-lg py-4 px-6 min-h-[60px] active:scale-95 transition-transform"
      >
        查询
      </button>
      <button
        @click="resetFilters"
        class="bg-gray-200 text-gray-700 font-medium rounded-lg py-4 px-6 min-h-[60px] active:scale-95 transition-transform"
      >
        重置
      </button>
    </div>

    <!-- Table area -->
    <div class="flex-1 overflow-y-auto px-4 py-2">

      <!-- Loading state -->
      <div v-if="loading" class="flex justify-center items-center py-20">
        <svg class="animate-spin h-10 w-10 text-primary" viewBox="0 0 24 24">
          <circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4" fill="none"/>
          <path class="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z"/>
        </svg>
      </div>

      <!-- Error state -->
      <div v-else-if="error" class="bg-red-50 border border-red-200 rounded-lg px-4 py-3 text-red-600">
        {{ error }}
      </div>

      <!-- Empty state -->
      <div v-else-if="warnings.length === 0" class="flex flex-col items-center justify-center py-20 text-gray-600">
        <p class="text-lg font-medium">暂无预警记录</p>
        <p class="text-base mt-2">当前没有低库存预警记录，库存处于安全范围内。</p>
      </div>

      <!-- Table -->
      <table v-else class="w-full bg-white rounded-lg shadow overflow-hidden">
        <thead>
          <tr class="bg-gray-50 border-b-2 border-gray-200">
            <th class="px-4 py-3 text-left text-base font-medium text-gray-700">预警时间</th>
            <th class="px-4 py-3 text-left text-base font-medium text-gray-700">备件型号</th>
            <th class="px-4 py-3 text-left text-base font-medium text-gray-700 w-24">大类</th>
            <th class="px-4 py-3 text-right text-base font-medium text-gray-700 w-20">当前库存</th>
            <th class="px-4 py-3 text-right text-base font-medium text-gray-700 w-20">安全水位</th>
          </tr>
        </thead>
        <tbody>
          <tr
            v-for="w in warnings"
            :key="w.id"
            class="border-b border-gray-200 hover:bg-gray-50 transition-colors"
          >
            <td class="px-4 py-3 text-base text-gray-900">{{ formatDate(w.created_at) }}</td>
            <td class="px-4 py-3 text-base text-gray-900">{{ w.model_name }}</td>
            <td class="px-4 py-3 text-base">
              <span class="inline-block bg-gray-100 rounded px-2 py-1 text-base text-gray-700">{{ w.category }}</span>
            </td>
            <td class="px-4 py-3 text-base text-right font-bold text-red-600">{{ w.stock_qty }}</td>
            <td class="px-4 py-3 text-base text-right text-gray-600">{{ w.safety_stock }}</td>
          </tr>
        </tbody>
      </table>
    </div>

    <!-- Pagination bar -->
    <div v-if="warnings.length > 0" class="bg-white border-t border-gray-200 px-4 py-3 flex justify-center items-center gap-4 shrink-0">
      <button
        @click="goToPage(currentPage - 1)"
        :disabled="currentPage <= 1"
        class="px-5 py-4 min-h-[60px] rounded-lg bg-white border border-gray-300 disabled:opacity-30"
      >
        上一页
      </button>
      <span class="text-base text-gray-700">第 {{ currentPage }} 页 / 共 {{ totalPages || 1 }} 页</span>
      <button
        @click="goToPage(currentPage + 1)"
        :disabled="currentPage >= totalPages"
        class="px-5 py-4 min-h-[60px] rounded-lg bg-white border border-gray-300 disabled:opacity-30"
      >
        下一页
      </button>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { fetchWarnings } from '@/api/inventory'

const router = useRouter()
const warnings = ref([])
const loading = ref(false)
const error = ref(null)
const startDate = ref('')
const endDate = ref('')
const currentPage = ref(1)
const totalPages = ref(1)

function formatDate(datetime) {
  if (!datetime) return ''
  // Format: MM-DD HH:mm
  const d = new Date(datetime)
  const month = String(d.getMonth() + 1).padStart(2, '0')
  const day = String(d.getDate()).padStart(2, '0')
  const hour = String(d.getHours()).padStart(2, '0')
  const minute = String(d.getMinutes()).padStart(2, '0')
  return `${month}-${day} ${hour}:${minute}`
}

async function loadWarnings(page = 1) {
  loading.value = true
  error.value = null
  try {
    const result = await fetchWarnings({
      startDate: startDate.value || null,
      endDate: endDate.value || null,
      page,
      perPage: 20,
    })
    warnings.value = result.warnings
    currentPage.value = result.page
    totalPages.value = result.total_pages
  } catch (err) {
    error.value = err.message
  } finally {
    loading.value = false
  }
}

function queryWarnings() {
  currentPage.value = 1
  loadWarnings(1)
}

function resetFilters() {
  startDate.value = ''
  endDate.value = ''
  currentPage.value = 1
  loadWarnings(1)
}

function goToPage(page) {
  if (page < 1 || page > totalPages.value) return
  loadWarnings(page)
}

onMounted(() => {
  loadWarnings()
})
</script>
