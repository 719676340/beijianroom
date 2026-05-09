<template>
  <div class="h-screen overflow-hidden bg-gray-100 flex flex-col">
    <!-- Header -->
    <div class="bg-primary text-white px-4 py-3 flex justify-between items-center shrink-0">
      <h1 class="text-xl font-bold">领用记录</h1>
      <button
        @click="router.push({ name: 'main' })"
        class="text-white border border-white rounded px-5 py-4 min-h-[60px] hover:bg-primary-hover"
      >
        返回
      </button>
    </div>

    <!-- Filter bar -->
    <div class="bg-white shadow px-4 py-3 shrink-0">
      <div class="flex flex-wrap gap-3 items-center">
        <label class="text-base text-gray-700">日期范围:</label>
        <input
          type="date"
          v-model="historyStore.filters.start_date"
          class="w-40 min-h-[60px] rounded-lg border border-gray-300 px-2"
        />
        <span class="text-gray-600">~</span>
        <input
          type="date"
          v-model="historyStore.filters.end_date"
          class="w-40 min-h-[60px] rounded-lg border border-gray-300 px-2"
        />
        <input
          type="text"
          v-model="historyStore.filters.employee_id"
          placeholder="输入工号"
          class="w-32 min-h-[60px] rounded-lg border border-gray-300 px-3"
        />
        <select
          v-model="historyStore.filters.category"
          class="w-40 min-h-[60px] rounded-lg border border-gray-300 px-2"
        >
          <option value="">全部类型</option>
          <option v-for="cat in categories" :key="cat" :value="cat">{{ cat }}</option>
        </select>
        <button
          @click="handleQuery"
          class="bg-primary text-white font-bold rounded-lg py-4 px-6 min-h-[60px] active:scale-95 transition-transform"
        >
          查询
        </button>
        <button
          @click="historyStore.resetFilters"
          class="bg-gray-200 text-gray-700 font-medium rounded-lg py-4 px-6 min-h-[60px] active:scale-95 transition-transform"
        >
          重置
        </button>
      </div>
    </div>

    <!-- Table area -->
    <div class="flex-1 overflow-y-auto px-4 py-2">
      <!-- Loading state -->
      <div v-if="historyStore.loading" class="flex flex-col items-center justify-center py-16 text-gray-600">
        <svg class="animate-spin h-10 w-10 text-primary mb-4" xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24">
          <circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4"></circle>
          <path class="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z"></path>
        </svg>
        <p class="text-base">正在加载...</p>
      </div>

      <!-- Error state -->
      <div v-else-if="historyStore.error" class="bg-red-50 border border-red-200 rounded-lg px-4 py-3 text-red-600">
        加载记录失败，请检查网络后重试。
      </div>

      <!-- Empty state -->
      <div v-else-if="historyStore.records.length === 0" class="flex flex-col items-center justify-center py-16 text-gray-600">
        <p class="text-lg font-medium">暂无领用记录</p>
        <p class="text-base mt-2">当前筛选条件下没有找到领用记录，请调整筛选条件或确认已有领用操作。</p>
      </div>

      <!-- Data table -->
      <table v-else class="w-full bg-white rounded-lg shadow overflow-hidden">
        <thead>
          <tr class="bg-gray-50 border-b-2 border-gray-200">
            <th class="px-4 py-3 text-left text-base font-medium text-gray-700">工号</th>
            <th class="px-4 py-3 text-left text-base font-medium text-gray-700">时间</th>
            <th class="px-4 py-3 text-left text-base font-medium text-gray-700">班别班次</th>
            <th class="px-4 py-3 text-left text-base font-medium text-gray-700">备件型号</th>
            <th class="px-4 py-3 text-center text-base font-medium text-gray-700">数量</th>
          </tr>
        </thead>
        <tbody>
          <tr
            v-for="record in historyStore.records"
            :key="record.id"
            class="border-b border-gray-200 hover:bg-gray-50 transition-colors"
          >
            <td class="px-4 py-3">
              <div class="font-medium">{{ record.employee_name }}</div>
              <div class="text-base text-gray-600">{{ record.emp_code }}</div>
            </td>
            <td class="px-4 py-3">{{ formatDate(record.created_at) }}</td>
            <td class="px-4 py-3">{{ record.class_name }} {{ record.shift_name }}</td>
            <td class="px-4 py-3">
              <div class="font-medium">{{ record.model_name }}</div>
              <div class="text-base text-gray-600">{{ record.category }}</div>
            </td>
            <td class="px-4 py-3 text-center">{{ record.quantity }}</td>
          </tr>
        </tbody>
      </table>
    </div>

    <!-- Pagination bar -->
    <div class="bg-white border-t border-gray-200 px-4 py-3 flex justify-center items-center gap-4 shrink-0">
      <button
        @click="historyStore.prevPage"
        :disabled="historyStore.page <= 1"
        class="px-5 py-4 min-h-[60px] rounded-lg bg-white border border-gray-300 disabled:opacity-30 disabled:cursor-not-allowed"
      >
        上一页
      </button>
      <span class="text-base text-gray-700">
        第 {{ historyStore.page }} 页 / 共 {{ historyStore.totalPages }} 页
      </span>
      <button
        @click="historyStore.nextPage"
        :disabled="historyStore.page >= historyStore.totalPages"
        class="px-5 py-4 min-h-[60px] rounded-lg bg-white border border-gray-300 disabled:opacity-30 disabled:cursor-not-allowed"
      >
        下一页
      </button>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { useHistoryStore } from '@/stores/history'
import { fetchCategories } from '@/api/sparePart'

const router = useRouter()
const historyStore = useHistoryStore()
const categories = ref([])

function handleQuery() {
  historyStore.page = 1
  historyStore.fetchRecords()
}

function formatDate(dateStr) {
  if (!dateStr) return ''
  const parts = dateStr.split(' ')
  const datePart = parts[0].substring(5)
  const timePart = parts[1].substring(0, 5)
  return datePart + ' ' + timePart
}

onMounted(async () => {
  try {
    const data = await fetchCategories()
    categories.value = data.categories
  } catch (err) {
    console.error('获取分类列表失败:', err)
  }
  historyStore.fetchRecords()
})
</script>
