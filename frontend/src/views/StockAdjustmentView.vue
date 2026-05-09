<template>
  <div class="h-screen overflow-hidden bg-gray-100 flex flex-col">
    <!-- Header -->
    <div class="bg-primary text-white px-4 py-3 flex justify-between items-center shrink-0">
      <h1 class="text-xl font-bold">库存调整</h1>
      <button
        @click="router.push({ name: 'main' })"
        class="text-white border border-white rounded px-5 py-4 min-h-[60px] hover:bg-primary-hover"
      >
        返回
      </button>
    </div>

    <!-- Form area -->
    <div class="flex-1 overflow-y-auto px-4 py-4 flex flex-col gap-4">

      <!-- Category filter pills -->
      <div class="bg-white rounded-lg shadow px-4 py-3 flex gap-2 overflow-x-auto shrink-0">
        <button
          v-for="cat in ['', ...adjustment.categories]"
          :key="cat"
          @click="adjustment.selectedCategory = cat"
          class="shrink-0 rounded-full px-4 py-3 min-h-[60px] text-base font-medium transition-colors"
          :class="adjustment.selectedCategory === cat
            ? 'bg-primary text-white'
            : 'bg-gray-100 text-gray-700 hover:bg-gray-200'"
        >
          {{ cat || '全部' }}
        </button>
      </div>

      <!-- Spare part select -->
      <div class="bg-white rounded-lg shadow px-4 py-3">
        <label class="block text-base font-medium text-gray-700 mb-2">选择备件型号</label>
        <select
          v-model="selectedPartId"
          @change="adjustment.selectPart(Number(selectedPartId))"
          class="min-h-[60px] rounded-lg border border-gray-300 px-3 w-full text-base"
        >
          <option value="">-- 请选择备件 --</option>
          <option
            v-for="item in adjustment.filteredItems()"
            :key="item.id"
            :value="item.id"
          >
            {{ item.category }} - {{ item.model_name }} ({{ item.spec }})
          </option>
        </select>
      </div>

      <!-- Direction toggle -->
      <div class="bg-white rounded-lg shadow px-4 py-3">
        <label class="block text-base font-medium text-gray-700 mb-2">调整方向</label>
        <div class="flex gap-3">
          <button
            @click="adjustment.setDirection('increase')"
            class="flex-1 min-h-[60px] rounded-lg font-bold text-base transition-colors"
            :class="adjustment.direction === 'increase'
              ? 'bg-green-500 text-white'
              : 'bg-gray-100 text-gray-700 hover:bg-gray-200'"
          >
            入库
          </button>
          <button
            @click="adjustment.setDirection('decrease')"
            class="flex-1 min-h-[60px] rounded-lg font-bold text-base transition-colors"
            :class="adjustment.direction === 'decrease'
              ? 'bg-red-500 text-white'
              : 'bg-gray-100 text-gray-700 hover:bg-gray-200'"
          >
            出库
          </button>
        </div>
      </div>

      <!-- Current stock display -->
      <div class="bg-white rounded-lg shadow px-4 py-3 text-center">
        <p class="text-gray-700 text-base">当前库存</p>
        <p class="text-2xl font-bold text-gray-900 mt-1">
          {{ adjustment.selectedPart ? adjustment.selectedPart.stock_qty : '--' }}
        </p>
      </div>

      <!-- Quantity stepper -->
      <div class="bg-white rounded-lg shadow px-4 py-3">
        <label class="block text-base font-medium text-gray-700 mb-2">调整数量</label>
        <div class="flex items-center justify-center gap-4">
          <button
            @click="adjustment.decrementQty()"
            class="min-h-[60px] min-w-[60px] rounded-lg bg-gray-200 text-gray-700 font-bold text-2xl hover:bg-gray-300 active:scale-95 transition-transform"
          >
            -
          </button>
          <input
            type="number"
            v-model.number="adjustment.quantity"
            min="0"
            class="min-h-[60px] w-24 text-center text-xl font-bold border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-300"
          />
          <button
            @click="adjustment.incrementQty()"
            class="min-h-[60px] min-w-[60px] rounded-lg bg-gray-200 text-gray-700 font-bold text-2xl hover:bg-gray-300 active:scale-95 transition-transform"
          >
            +
          </button>
        </div>
      </div>

      <!-- Result preview -->
      <div class="bg-white rounded-lg shadow px-4 py-3 text-center">
        <p class="text-gray-700 text-base">调整后库存</p>
        <p
          class="text-2xl font-bold mt-1"
          :class="adjustment.previewStock !== null
            ? (adjustment.direction === 'increase' ? 'text-green-500' : 'text-red-500')
            : 'text-gray-600'"
        >
          {{ adjustment.previewStock !== null ? adjustment.previewStock : '--' }}
        </p>
      </div>

      <!-- Error banner -->
      <div v-if="adjustment.error" class="bg-red-50 border border-red-200 rounded-lg px-4 py-3 text-red-600">
        {{ adjustment.error }}
      </div>

      <!-- Success message -->
      <div v-if="adjustment.successMessage" class="bg-green-50 border border-green-200 rounded-lg px-4 py-3 text-green-600">
        {{ adjustment.successMessage }}
      </div>

      <!-- Confirm button -->
      <button
        @click="adjustment.submitAdjustment()"
        :disabled="!adjustment.canSubmit || adjustment.loading"
        class="min-h-[60px] w-full bg-primary text-white rounded-lg font-bold text-lg active:scale-95 transition-transform disabled:opacity-40 disabled:cursor-not-allowed"
      >
        <span v-if="adjustment.loading" class="flex items-center justify-center gap-2">
          <svg class="animate-spin h-5 w-5" viewBox="0 0 24 24">
            <circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4" fill="none"/>
            <path class="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z"/>
          </svg>
          处理中...
        </span>
        <span v-else>确认调整</span>
      </button>

    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { useAdjustmentStore } from '@/stores/adjustment'

const router = useRouter()
const adjustment = useAdjustmentStore()
const selectedPartId = ref('')

onMounted(() => {
  adjustment.fetchItems()
})
</script>
