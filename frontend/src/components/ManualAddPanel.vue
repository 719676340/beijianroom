<template>
  <div class="absolute inset-0 z-40 bg-black/40 backdrop-blur-sm flex items-center justify-center">
    <div class="bg-white rounded-xl shadow-2xl max-w-md w-full mx-4 p-6">
      <!-- Title -->
      <h2 class="text-lg font-bold text-center mb-4">选择备件类别</h2>

      <!-- Category grid -->
      <div v-if="categories.length > 0" class="grid grid-cols-3 gap-3">
        <button
          v-for="cat in categories"
          :key="cat"
          @click="onCategoryClick(cat)"
          class="min-h-[60px] rounded-lg border-2 border-gray-200 bg-white text-base font-bold transition-colors active:bg-gray-100"
          :class="{ 'border-primary bg-primary/5': isInCart(cat) }"
        >
          {{ cat }}
          <span v-if="isInCart(cat)" class="block text-xs font-normal text-green-600">已添加</span>
        </button>
      </div>

      <!-- Loading state -->
      <div v-else class="text-center py-8 text-gray-500">
        加载中...
      </div>

      <!-- Cancel button -->
      <button
        @click="$emit('close')"
        class="w-full min-h-[60px] rounded-lg bg-gray-200 text-gray-700 text-base font-medium mt-4"
      >
        取消
      </button>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useRequisitionStore } from '@/stores/requisition'
import { fetchCategories, getModelsByCategory } from '@/api/sparePart'

const emit = defineEmits(['close'])

const requisition = useRequisitionStore()
const categories = ref([])
const cartCategories = ref(new Set())

onMounted(async () => {
  try {
    const data = await fetchCategories()
    categories.value = data.categories || []
  } catch (err) {
    console.error('获取分类列表失败:', err)
  }

  // Build set of categories already in cart for indicator
  cartCategories.value = new Set(requisition.items.map(i => i.category))
})

function isInCart(category) {
  return cartCategories.value.has(category)
}

async function onCategoryClick(category) {
  try {
    const data = await getModelsByCategory(category)
    requisition.addItem(category, data.models)
  } catch (err) {
    console.error('获取型号列表失败:', err)
  }
  // Emit close to parent
  emit('close')
}
</script>
