<template>
  <div class="h-screen overflow-hidden bg-gray-100 flex flex-col">
    <!-- Header -->
    <div class="bg-primary text-white px-4 py-3 flex justify-between items-center shrink-0">
      <h1 class="text-xl font-bold">YOLO配置</h1>
      <button
        @click="router.push({ name: 'main' })"
        class="text-white border border-white rounded px-5 py-4 min-h-[60px] hover:bg-primary-hover"
      >
        返回
      </button>
    </div>

    <div class="flex-1 overflow-y-auto px-4 py-3 space-y-6">
      <!-- Section 1: YOLO类别映射 -->
      <div class="bg-white rounded-lg shadow overflow-hidden">
        <div class="px-4 py-3 bg-gray-50 border-b border-gray-200">
          <h2 class="text-lg font-bold text-gray-800">YOLO类别映射</h2>
          <p class="text-sm text-gray-600">配置YOLO模型输出的数字ID到中文大类名称的映射</p>
        </div>

        <div class="overflow-x-auto">
          <table class="w-full">
            <thead>
              <tr class="bg-gray-50 border-b border-gray-200">
                <th class="px-4 py-3 text-left text-base font-medium text-gray-700 w-32">YOLO类别ID</th>
                <th class="px-4 py-3 text-left text-base font-medium text-gray-700">中文大类名称</th>
                <th class="px-4 py-3 text-center text-base font-medium text-gray-700 w-32">操作</th>
              </tr>
            </thead>
            <tbody>
              <tr v-if="mappingEditRow" class="border-b border-gray-200 bg-blue-50">
                <td class="px-4 py-3">
                  <input v-model.number="mappingEditRow.yolo_class_id" type="number" min="0"
                    class="min-h-[60px] w-full rounded border px-2 text-center border-blue-500 focus:outline-none" />
                </td>
                <td class="px-4 py-3">
                  <input v-model="mappingEditRow.category_name" type="text"
                    class="min-h-[60px] w-full rounded border px-2 border-blue-500 focus:outline-none" />
                </td>
                <td class="px-4 py-3 text-center">
                  <div class="flex gap-1 justify-center">
                    <button @click="handleMappingSave" class="bg-primary text-white rounded px-3 py-2 min-h-[60px] text-base">保存</button>
                    <button @click="mappingEditRow = null" class="bg-gray-200 text-gray-700 rounded px-3 py-2 min-h-[60px] text-base">取消</button>
                  </div>
                </td>
              </tr>
              <tr v-for="row in yoloMapping.mappings" :key="row.id" class="border-b border-gray-200 hover:bg-gray-50">
                <td class="px-4 py-3 font-medium text-gray-900">{{ row.yolo_class_id }}</td>
                <td class="px-4 py-3 text-gray-900">{{ row.category_name }}</td>
                <td class="px-4 py-3 text-center">
                  <div class="flex gap-1 justify-center">
                    <button @click="startMappingEdit(row)" class="bg-gray-100 text-gray-700 rounded px-3 py-2 min-h-[60px] text-base">编辑</button>
                    <button @click="confirmDeleteMapping(row)" class="bg-gray-100 text-red-600 rounded px-3 py-2 min-h-[60px] text-base">删除</button>
                  </div>
                </td>
              </tr>
              <tr v-if="yoloMapping.mappings.length === 0 && !yoloMapping.loading">
                <td colspan="3" class="px-4 py-6 text-center text-gray-600">暂无映射数据</td>
              </tr>
            </tbody>
          </table>
        </div>

        <div class="px-4 py-3 bg-gray-50 border-t border-gray-200">
          <div class="flex gap-2 items-center">
            <input v-model.number="newMapping.yolo_class_id" type="number" min="0" placeholder="YOLO ID"
              class="min-h-[60px] w-32 rounded border px-2 text-center" />
            <input v-model="newMapping.category_name" type="text" placeholder="中文大类名称"
              class="min-h-[60px] flex-1 rounded border px-2" />
            <button @click="handleAddMapping"
              class="bg-primary text-white rounded px-5 py-3 min-h-[60px] text-base font-bold">
              添加映射
            </button>
          </div>
          <p v-if="yoloMapping.error" class="text-red-600 text-sm mt-2">{{ yoloMapping.error }}</p>
        </div>
      </div>

      <!-- Section 2: 备件型号管理（按大类分组） -->
      <div class="bg-white rounded-lg shadow overflow-hidden">
        <div class="px-4 py-3 bg-gray-50 border-b border-gray-200">
          <h2 class="text-lg font-bold text-gray-800">备件型号管理</h2>
          <p class="text-sm text-gray-600">按大类分组管理备件型号，点击大类名称展开/收起</p>
        </div>

        <div class="divide-y divide-gray-200">
          <!-- Group by category -->
          <div v-for="cat in categories" :key="cat">
            <!-- Category header (clickable to expand) -->
            <button @click="toggleGroup(cat)"
              class="w-full px-4 py-3 flex items-center justify-between hover:bg-gray-50 active:bg-gray-100">
              <div class="flex items-center gap-3">
                <span class="text-gray-400 text-sm transition-transform" :class="expandedGroups[cat] ? 'rotate-90' : ''">&#9654;</span>
                <span class="font-bold text-gray-800 text-lg">{{ cat }}</span>
                <span class="bg-gray-200 text-gray-600 text-sm rounded-full px-2 py-0.5">
                  {{ (groupedSpareParts[cat] || []).length }} 个型号
                </span>
              </div>
              <button @click.stop="openAddForCategory(cat)"
                class="bg-primary text-white rounded px-3 py-2 min-h-[48px] text-sm font-bold">
                + 添加型号
              </button>
            </button>

            <!-- Expanded: spare parts list for this category -->
            <div v-if="expandedGroups[cat]" class="px-4 pb-3">
              <!-- Add form for this category -->
              <div v-if="addingForCategory === cat" class="mb-3 p-3 bg-blue-50 rounded-lg border border-blue-200 space-y-2">
                <div class="flex gap-2 items-center">
                  <input v-model="newSparePart.model_name" type="text" placeholder="型号名称"
                    class="min-h-[60px] flex-1 rounded border px-2" />
                  <input v-model="newSparePart.spec" type="text" placeholder="规格"
                    class="min-h-[60px] w-40 rounded border px-2" />
                </div>
                <div class="flex gap-2 items-center">
                  <input v-model.number="newSparePart.stock_qty" type="number" min="0" placeholder="初始库存"
                    class="min-h-[60px] w-32 rounded border px-2 text-center" />
                  <input v-model.number="newSparePart.safety_stock" type="number" min="0" placeholder="安全水位"
                    class="min-h-[60px] w-32 rounded border px-2 text-center" />
                  <button @click="handleAddSparePart"
                    class="bg-primary text-white rounded px-5 py-3 min-h-[60px] text-base font-bold flex-1">
                    保存
                  </button>
                  <button @click="addingForCategory = null"
                    class="bg-gray-200 text-gray-700 rounded px-5 py-3 min-h-[60px] text-base flex-1">
                    取消
                  </button>
                </div>
              </div>

              <!-- Mini table for this category -->
              <table v-if="(groupedSpareParts[cat] || []).length > 0" class="w-full">
                <thead>
                  <tr class="bg-gray-50">
                    <th class="px-3 py-2 text-left text-sm font-medium text-gray-600">型号名称</th>
                    <th class="px-3 py-2 text-left text-sm font-medium text-gray-600">规格</th>
                    <th class="px-3 py-2 text-center text-sm font-medium text-gray-600 w-20">库存</th>
                    <th class="px-3 py-2 text-center text-sm font-medium text-gray-600 w-24">安全水位</th>
                    <th class="px-3 py-2 text-center text-sm font-medium text-gray-600 w-28">操作</th>
                  </tr>
                </thead>
                <tbody>
                  <!-- Edit row -->
                  <tr v-if="sparePartEditRow && sparePartEditRow.category === cat" class="bg-blue-50">
                    <td class="px-3 py-2">
                      <input v-model="sparePartEditRow.model_name" type="text"
                        class="min-h-[60px] w-full rounded border px-2" />
                    </td>
                    <td class="px-3 py-2">
                      <input v-model="sparePartEditRow.spec" type="text"
                        class="min-h-[60px] w-full rounded border px-2" />
                    </td>
                    <td class="px-3 py-2">
                      <input v-model.number="sparePartEditRow.stock_qty" type="number" min="0"
                        class="min-h-[60px] w-full rounded border px-2 text-center" />
                    </td>
                    <td class="px-3 py-2">
                      <input v-model.number="sparePartEditRow.safety_stock" type="number" min="0"
                        class="min-h-[60px] w-full rounded border px-2 text-center" />
                    </td>
                    <td class="px-3 py-2 text-center">
                      <div class="flex gap-1 justify-center">
                        <button @click="handleSparePartSave" class="bg-primary text-white rounded px-2 py-1 min-h-[60px] text-sm">保存</button>
                        <button @click="sparePartEditRow = null" class="bg-gray-200 text-gray-700 rounded px-2 py-1 min-h-[60px] text-sm">取消</button>
                      </div>
                    </td>
                  </tr>
                  <!-- Data rows -->
                  <tr v-for="row in groupedSpareParts[cat]" :key="row.id"
                    v-show="!(sparePartEditRow && sparePartEditRow.id === row.id)"
                    class="border-t border-gray-100 hover:bg-gray-50">
                    <td class="px-3 py-2 font-medium text-gray-900">{{ row.model_name }}</td>
                    <td class="px-3 py-2 text-gray-700">{{ row.spec }}</td>
                    <td class="px-3 py-2 text-center font-bold text-gray-900">{{ row.stock_qty }}</td>
                    <td class="px-3 py-2 text-center text-gray-900">{{ row.safety_stock }}</td>
                    <td class="px-3 py-2 text-center">
                      <div class="flex gap-1 justify-center">
                        <button @click="startSparePartEdit(row)" class="bg-gray-100 text-gray-700 rounded px-2 py-1 min-h-[60px] text-sm">编辑</button>
                        <button @click="confirmDeleteSparePart(row)" class="bg-gray-100 text-red-600 rounded px-2 py-1 min-h-[60px] text-sm">删除</button>
                      </div>
                    </td>
                  </tr>
                </tbody>
              </table>
              <p v-else class="text-gray-400 text-sm py-2">暂无型号，点击上方"+ 添加型号"按钮添加</p>
            </div>
          </div>

          <!-- Empty state -->
          <div v-if="categories.length === 0" class="px-4 py-6 text-center text-gray-600">
            请先在上方添加YOLO类别映射
          </div>
        </div>

        <p v-if="sparePartError" class="text-red-600 text-sm px-4 py-2">{{ sparePartError }}</p>
      </div>
    </div>

    <!-- Delete confirmation overlay -->
    <div v-if="deleteConfirm" class="fixed inset-0 z-50 flex items-center justify-center bg-black/50">
      <div class="bg-white rounded-xl shadow-2xl p-6 max-w-sm w-full mx-4">
        <h3 class="text-lg font-bold text-gray-900 mb-2">确认删除</h3>
        <p class="text-gray-700 mb-4">
          确定要删除{{ deleteConfirm.type === 'mapping' ? `YOLO映射 (ID=${deleteConfirm.row.yolo_class_id} → ${deleteConfirm.row.category_name})` : `备件型号 (${deleteConfirm.row.model_name})` }}吗？
        </p>
        <div class="flex gap-2">
          <button @click="handleDeleteConfirm" class="flex-1 bg-red-600 text-white rounded-lg py-3 min-h-[60px] text-base font-bold">确认删除</button>
          <button @click="deleteConfirm = null" class="flex-1 bg-gray-200 text-gray-700 rounded-lg py-3 min-h-[60px] text-base">取消</button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { useYoloMappingStore } from '@/stores/yoloMapping'

const router = useRouter()
const yoloMapping = useYoloMappingStore()

const categories = ref([])
const spareParts = ref([])
const sparePartError = ref(null)
const expandedGroups = ref({})

// Mapping edit state
const mappingEditRow = ref(null)
const newMapping = ref({ yolo_class_id: null, category_name: '' })

// Spare part edit state
const sparePartEditRow = ref(null)
const addingForCategory = ref(null)
const newSparePart = ref({ category: '', model_name: '', spec: '', stock_qty: 0, safety_stock: 5 })

// Delete confirmation
const deleteConfirm = ref(null)

// Group spare parts by category
const groupedSpareParts = computed(() => {
  const groups = {}
  for (const cat of categories.value) {
    groups[cat] = spareParts.value.filter(s => s.category === cat)
  }
  return groups
})

function toggleGroup(cat) {
  expandedGroups.value[cat] = !expandedGroups.value[cat]
}

function openAddForCategory(cat) {
  addingForCategory.value = cat
  newSparePart.value = { category: cat, model_name: '', spec: '', stock_qty: 0, safety_stock: 5 }
  expandedGroups.value[cat] = true
}

async function loadData() {
  await yoloMapping.loadMappings()
  // Get categories from YOLO mappings
  const catResp = await fetch('/api/yolo-mappings/categories', { credentials: 'same-origin' })
  const catData = await catResp.json()
  categories.value = catData.categories || []
  // Auto-expand groups with items
  const resp = await fetch('/api/spare-parts/all', { credentials: 'same-origin' })
  const data = await resp.json()
  spareParts.value = data.models || []
  // Expand all groups that have items
  for (const cat of categories.value) {
    if (spareParts.value.some(s => s.category === cat)) {
      expandedGroups.value[cat] = true
    }
  }
}

function startMappingEdit(row) {
  mappingEditRow.value = { ...row }
}

async function handleMappingSave() {
  if (!mappingEditRow.value) return
  const ok = await yoloMapping.addMapping(mappingEditRow.value.yolo_class_id, mappingEditRow.value.category_name)
  if (ok) {
    mappingEditRow.value = null
    await loadData()
  }
}

async function handleAddMapping() {
  if (!newMapping.value.yolo_class_id && newMapping.value.yolo_class_id !== 0) {
    yoloMapping.error = '请输入有效的YOLO类别ID'
    return
  }
  if (!newMapping.value.category_name) {
    yoloMapping.error = '请输入中文大类名称'
    return
  }
  const ok = await yoloMapping.addMapping(newMapping.value.yolo_class_id, newMapping.value.category_name)
  if (ok) {
    newMapping.value = { yolo_class_id: null, category_name: '' }
    await loadData()
  }
}

function confirmDeleteMapping(row) {
  deleteConfirm.value = { type: 'mapping', row }
}

function startSparePartEdit(row) {
  sparePartEditRow.value = { ...row }
}

async function handleSparePartSave() {
  if (!sparePartEditRow.value) return
  const resp = await fetch(`/api/spare-parts/${sparePartEditRow.value.id}`, {
    method: 'PATCH',
    headers: { 'Content-Type': 'application/json' },
    credentials: 'same-origin',
    body: JSON.stringify({
      model_name: sparePartEditRow.value.model_name,
      spec: sparePartEditRow.value.spec,
      stock_qty: sparePartEditRow.value.stock_qty,
      safety_stock: sparePartEditRow.value.safety_stock,
    }),
  })
  if (resp.ok) {
    const idx = spareParts.value.findIndex(s => s.id === sparePartEditRow.value.id)
    if (idx >= 0) spareParts.value[idx] = { ...sparePartEditRow.value }
    sparePartEditRow.value = null
  } else {
    const data = await resp.json()
    sparePartError.value = data.error
  }
}

async function handleAddSparePart() {
  if (!newSparePart.value.model_name) { sparePartError.value = '请输入型号名称'; return }
  sparePartError.value = null
  const resp = await fetch('/api/spare-parts/', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    credentials: 'same-origin',
    body: JSON.stringify(newSparePart.value),
  })
  if (resp.ok) {
    spareParts.value.push(await resp.json())
    addingForCategory.value = null
    newSparePart.value = { category: '', model_name: '', spec: '', stock_qty: 0, safety_stock: 5 }
  } else {
    const data = await resp.json()
    sparePartError.value = data.error
  }
}

function confirmDeleteSparePart(row) {
  deleteConfirm.value = { type: 'sparepart', row }
}

async function handleDeleteConfirm() {
  if (!deleteConfirm.value) return
  const { type, row } = deleteConfirm.value
  if (type === 'mapping') {
    await yoloMapping.removeMapping(row.yolo_class_id)
    await loadData()
  } else {
    const resp = await fetch(`/api/spare-parts/${row.id}`, { method: 'DELETE', credentials: 'same-origin' })
    if (resp.ok) {
      spareParts.value = spareParts.value.filter(s => s.id !== row.id)
    }
  }
  deleteConfirm.value = null
}

onMounted(() => {
  loadData()
})
</script>
