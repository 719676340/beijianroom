<!-- 备件型号选择面板 — 购物车手风琴模式
  -
  - 检测到多个备件类别时，每类作为一条目加入购物车。
  - 同一时间只展开一个品类进行型号选择，其余折叠为摘要条。
  - 底部固定操作区，整体高度不超出 100vh。
  -->
<template>
  <div class="w-80 shrink-0 bg-white/95 backdrop-blur-sm shadow-2xl border-l border-gray-200/50 flex flex-col h-full min-h-0">
    <!-- 顶部标题 -->
    <div class="shrink-0 p-4 border-b border-gray-200 bg-primary text-white">
      <p class="text-base">检测到</p>
      <p class="text-lg font-bold">{{ requisition.itemCount }} 类备件</p>
    </div>

    <!-- 手风琴列表（可滚动区域） -->
    <div class="flex-1 overflow-y-auto">
      <div
        v-for="(item, idx) in requisition.items"
        :key="idx"
      >
        <!-- 折叠态：紧凑摘要条 -->
        <button
          v-if="expandedIdx !== idx"
          @click="expandedIdx = idx"
          class="w-full px-4 py-3 flex items-center justify-between border-b border-gray-100 active:bg-gray-50"
        >
          <div class="flex items-center gap-2 min-w-0">
            <!-- 状态圆点 -->
            <span
              class="w-3 h-3 rounded-full shrink-0"
              :class="item.selectedModel ? 'bg-green-500' : 'bg-gray-300'"
            />
            <span class="font-bold text-gray-900 truncate">{{ item.category }}</span>
          </div>
          <div class="flex items-center gap-2 shrink-0">
            <span v-if="item.selectedModel" class="text-base text-primary font-medium">
              {{ item.selectedModel.model_name }} x{{ item.quantity }}
            </span>
            <span v-else class="text-base text-gray-600">未选</span>
            <span class="text-gray-600 text-lg leading-none">&#8250;</span>
          </div>
        </button>

        <!-- 展开态：型号卡片 + 数量输入 -->
        <div v-if="expandedIdx === idx" class="border-b border-gray-200">
          <!-- 展开头部：类别名 + 删除 -->
          <div class="px-4 pt-3 pb-2 flex justify-between items-center">
            <span class="font-bold text-gray-900">{{ item.category }}</span>
            <button
              @click="removeAndCollapse(idx)"
              class="text-gray-600 hover:text-red-500 text-xl leading-none min-w-[44px] min-h-[44px] flex items-center justify-center"
            >&times;</button>
          </div>

          <!-- 型号卡片 -->
          <div class="px-4 space-y-2 pb-2">
            <button
              v-for="model in item.models"
              :key="model.id"
              @click="requisition.selectModel(idx, model)"
              class="w-full p-3 rounded-lg border-2 text-left min-h-[60px] transition-colors"
              :class="item.selectedModel?.id === model.id
                ? 'border-primary bg-primary text-white'
                : 'border-gray-200 bg-white hover:border-gray-400 active:bg-gray-100'"
            >
              <p class="text-base font-bold">{{ model.model_name }}</p>
              <p
                class="text-sm"
                :class="item.selectedModel?.id === model.id ? 'text-white/80' : 'text-gray-700'"
              >
                {{ model.spec }}
              </p>
            </button>
          </div>

          <!-- 数量输入 -->
          <div v-if="item.selectedModel" class="px-4 pb-3 flex items-center justify-center gap-3">
            <button
              @click="requisition.decrementQuantity(idx)"
              :disabled="item.quantity <= 1"
              class="w-[60px] h-[60px] rounded-full bg-gray-200 text-2xl font-bold select-none active:bg-gray-300 disabled:opacity-30"
            >-</button>
            <span class="text-2xl font-bold w-12 text-center">{{ item.quantity }}</span>
            <button
              @click="requisition.incrementQuantity(idx)"
              class="w-[60px] h-[60px] rounded-full bg-primary text-white text-2xl font-bold select-none active:bg-primary-hover"
            >+</button>
          </div>
        </div>
      </div>

      <!-- 空购物车 -->
      <div v-if="requisition.items.length === 0" class="text-center text-gray-600 py-8">
        等待检测备件...
      </div>
    </div>

    <!-- 底部固定操作区 -->
    <div class="shrink-0 p-4 border-t border-gray-200 space-y-2">
      <!-- 进度提示 -->
      <p class="text-center text-base" :class="requisition.allSelected ? 'text-green-600' : 'text-gray-600'">
        {{ requisition.allSelected
          ? `已选 ${requisition.selectedCount} 件，可确认`
          : `已选 ${requisition.items.filter(i => i.selectedModel).length}/${requisition.itemCount} 类` }}
      </p>
      <button
        v-if="requisition.allSelected"
        @click="handleConfirm"
        class="w-full py-4 min-h-[60px] rounded-lg bg-primary text-white text-lg font-bold active:bg-primary-hover transition-colors"
      >
        确认领用（{{ requisition.selectedCount }} 件）
      </button>
      <p v-if="requisition.submitError" class="text-center text-base text-red-600 bg-red-50 rounded py-2">
        {{ requisition.submitError }}
      </p>
      <button
        @click="requisition.reset()"
        class="w-full py-4 min-h-[60px] rounded-lg bg-gray-200 text-gray-700 font-medium active:bg-gray-300 transition-colors"
      >
        取消
      </button>
    </div>
  </div>
</template>

<script setup>
import { ref, watch } from 'vue'
import { useRequisitionStore } from '@/stores/requisition'

const requisition = useRequisitionStore()
const expandedIdx = ref(0)
const emit = defineEmits(['confirm'])

// 当购物车项变化时，自动展开最后一项（新加入的）
watch(() => requisition.items.length, (newLen) => {
  if (newLen > 0) {
    expandedIdx.value = newLen - 1
  }
})

function removeAndCollapse(idx) {
  requisition.removeItem(idx)
  // 删除后自动展开剩余项的最后一项
  if (requisition.items.length > 0) {
    expandedIdx.value = Math.min(idx, requisition.items.length - 1)
  }
}

function handleConfirm() {
  emit('confirm')
}
</script>
