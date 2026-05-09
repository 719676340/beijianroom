<template>
  <div class="h-screen overflow-hidden bg-gray-100 flex flex-col">
    <!-- Header -->
    <div class="bg-primary text-white px-4 py-3 flex justify-between items-center shrink-0">
      <h1 class="text-xl font-bold">工厂日历</h1>
      <button
        @click="router.push({ name: 'main' })"
        class="text-white border border-white rounded px-5 py-4 min-h-[60px] hover:bg-primary-hover"
      >
        返回
      </button>
    </div>

    <!-- Month navigation -->
    <div class="bg-white shadow px-4 py-3 shrink-0 flex justify-center items-center gap-6">
      <button
        @click="prevMonth"
        class="bg-gray-100 rounded px-4 py-3 min-h-[44px] text-lg font-bold text-gray-700 hover:bg-gray-200 active:bg-gray-300"
      >
        &lt;
      </button>
      <span class="text-xl font-bold text-gray-900 min-w-[140px] text-center">
        {{ currentYear }}年{{ currentMonth }}月
      </span>
      <button
        @click="nextMonth"
        class="bg-gray-100 rounded px-4 py-3 min-h-[44px] text-lg font-bold text-gray-700 hover:bg-gray-200 active:bg-gray-300"
      >
        &gt;
      </button>
    </div>

    <!-- Calendar grid -->
    <div class="flex-1 overflow-y-auto px-2 py-2">
      <!-- Weekday header -->
      <div class="grid grid-cols-7 gap-1 mb-1">
        <div v-for="d in weekDays" :key="d"
          class="text-center text-sm font-medium text-gray-500 py-1">
          {{ d }}
        </div>
      </div>

      <!-- Day cells -->
      <div class="grid grid-cols-7 gap-1">
        <div v-for="(cell, idx) in calendarCells" :key="idx"
          class="bg-white rounded border border-gray-200 min-h-[80px] p-1 flex flex-col"
          :class="{ 'opacity-30': !cell.isCurrentMonth }"
        >
          <!-- Day number -->
          <span class="text-xs font-medium text-gray-500 mb-0.5">
            {{ cell.day }}
          </span>
          <!-- Shift tags -->
          <div class="flex flex-col gap-0.5 flex-1">
            <div v-for="shift in shiftsOfDay(cell.dayKey)" :key="shift.shift_name"
              class="cursor-pointer rounded px-1 py-0.5 text-xs text-center min-h-[24px] flex items-center justify-center"
              :class="tagClass(shift)"
              @click="openSelect(cell, shift)"
            >
              <template v-if="editingKey === `${cell.dayKey}-${shift.shift_name}`">
                <select
                  :value="shift.class_name"
                  @change="onSelectChange(cell, shift, $event)"
                  @blur="closeSelect"
                  class="w-full text-xs bg-transparent text-center outline-none cursor-pointer"
                  ref="selectEl"
                >
                  <option v-for="cls in allClasses" :key="cls" :value="cls">{{ cls }}</option>
                </select>
              </template>
              <template v-else>
                {{ shift.shift_name }}: {{ shift.class_name }}
              </template>
            </div>
          </div>
        </div>
      </div>
    </div>

    <!-- Save button -->
    <div class="bg-white shadow px-4 py-3 shrink-0">
      <div class="flex items-center gap-3">
        <button
          @click="handleSave"
          :disabled="modifiedShifts.length === 0 || saving"
          class="flex-1 bg-primary text-white rounded px-6 py-4 min-h-[60px] text-lg font-bold hover:bg-primary-hover active:bg-primary-hover disabled:opacity-50 disabled:cursor-not-allowed"
        >
          {{ saving ? '保存中...' : `保存修改 (${modifiedShifts.length})` }}
        </button>
        <div v-if="saveError" class="text-red-600 text-sm">{{ saveError }}</div>
        <div v-if="saveSuccess" class="text-green-600 text-sm">保存成功</div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, nextTick, watch } from 'vue'
import { useRouter } from 'vue-router'
import { getMonthShifts, setMonthShifts } from '@/api/shiftCalendar'

const router = useRouter()

const SHIFT_NAMES = ['早班', '中班', '零点班']
const allClasses = ['甲班', '乙班', '丙班', '休息']
const weekDays = ['一', '二', '三', '四', '五', '六', '日']

const currentYear = ref(new Date().getFullYear())
const currentMonth = ref(new Date().getMonth() + 1)
const shifts = ref([])         // from backend
const modifiedShifts = ref([]) // local modifications
const editingKey = ref(null)
const saving = ref(false)
const saveError = ref(null)
const saveSuccess = ref(false)

// Build a lookup: "YYYY-MM-DD" -> array of shift records
const shiftsMap = computed(() => {
  const map = {}
  // Start from backend data
  for (const s of shifts.value) {
    const key = `${s.year}-${String(s.month).padStart(2, '0')}-${String(s.day).padStart(2, '0')}`
    if (!map[key]) map[key] = []
    map[key].push({ ...s })
  }
  // Overlay local modifications
  for (const s of modifiedShifts.value) {
    const key = `${s.year}-${String(s.month).padStart(2, '0')}-${String(s.day).padStart(2, '0')}`
    if (!map[key]) map[key] = []
    const idx = map[key].findIndex(x => x.shift_name === s.shift_name)
    if (idx >= 0) {
      map[key][idx] = { ...s }
    } else {
      map[key].push({ ...s })
    }
  }
  return map
})

function shiftsOfDay(dayKey) {
  const existing = shiftsMap.value[dayKey] || []
  // Ensure all three shifts are represented
  return SHIFT_NAMES.map(name => {
    const found = existing.find(s => s.shift_name === name)
    return found || { shift_name: name, class_name: '' }
  })
}

// Calendar grid cells
const calendarCells = computed(() => {
  const year = currentYear.value
  const month = currentMonth.value
  // First day of month (0=Sun, 1=Mon, ..., 6=Sat)
  const firstDay = new Date(year, month - 1, 1).getDay()
  // Convert to Monday-based index (Mon=0, Tue=1, ..., Sun=6)
  const startOffset = firstDay === 0 ? 6 : firstDay - 1
  // Total days in month
  const daysInMonth = new Date(year, month, 0).getDate()
  // Previous month days
  const prevDays = new Date(year, month - 1, 0).getDate()

  const cells = []

  // Previous month fill
  for (let i = startOffset - 1; i >= 0; i--) {
    const day = prevDays - i
    const prevMonth = month === 1 ? 12 : month - 1
    const prevYear = month === 1 ? year - 1 : year
    cells.push({
      day,
      isCurrentMonth: false,
      dayKey: `${prevYear}-${String(prevMonth).padStart(2, '0')}-${String(day).padStart(2, '0')}`,
    })
  }

  // Current month
  for (let d = 1; d <= daysInMonth; d++) {
    cells.push({
      day: d,
      isCurrentMonth: true,
      dayKey: `${year}-${String(month).padStart(2, '0')}-${String(d).padStart(2, '0')}`,
    })
  }

  // Next month fill (complete the grid to a multiple of 7)
  const remaining = 7 - (cells.length % 7)
  if (remaining < 7) {
    const nextMonth = month === 12 ? 1 : month + 1
    const nextYear = month === 12 ? year + 1 : year
    for (let d = 1; d <= remaining; d++) {
      cells.push({
        day: d,
        isCurrentMonth: false,
        dayKey: `${nextYear}-${String(nextMonth).padStart(2, '0')}-${String(d).padStart(2, '0')}`,
      })
    }
  }

  return cells
})

function tagClass(shift) {
  if (!shift.class_name) return 'bg-gray-50 text-gray-300'
  switch (shift.class_name) {
    case '甲班': return 'bg-blue-100 text-blue-700'
    case '乙班': return 'bg-green-100 text-green-700'
    case '丙班': return 'bg-purple-100 text-purple-700'
    case '休息': return 'bg-gray-100 text-gray-400'
    default: return 'bg-gray-50 text-gray-300'
  }
}

function openSelect(cell, shift) {
  if (!cell.isCurrentMonth) return
  const key = `${cell.dayKey}-${shift.shift_name}`
  editingKey.value = key
  nextTick(() => {
    // Auto-focus the select
    const selects = document.querySelectorAll('select')
    if (selects.length > 0) {
      selects[selects.length - 1].focus()
    }
  })
}

function closeSelect() {
  editingKey.value = null
}

function onSelectChange(cell, shift, event) {
  const newClassName = event.target.value
  // Parse dayKey back to year/month/day
  const parts = cell.dayKey.split('-')
  const year = parseInt(parts[0])
  const month = parseInt(parts[1])
  const day = parseInt(parts[2])

  const record = {
    year,
    month,
    day,
    shift_name: shift.shift_name,
    class_name: newClassName,
  }

  // Update or add to modifiedShifts
  const idx = modifiedShifts.value.findIndex(
    s => s.year === year && s.month === month && s.day === day && s.shift_name === shift.shift_name
  )
  if (idx >= 0) {
    modifiedShifts.value[idx] = record
  } else {
    modifiedShifts.value.push(record)
  }

  saveSuccess.value = false
  editingKey.value = null
}

function prevMonth() {
  if (currentMonth.value === 1) {
    currentMonth.value = 12
    currentYear.value--
  } else {
    currentMonth.value--
  }
}

function nextMonth() {
  if (currentMonth.value === 12) {
    currentMonth.value = 1
    currentYear.value++
  } else {
    currentMonth.value++
  }
}

async function loadData() {
  try {
    const data = await getMonthShifts(currentYear.value, currentMonth.value)
    shifts.value = data.shifts || []
  } catch (err) {
    console.error('加载日历数据失败:', err)
    shifts.value = []
  }
}

async function handleSave() {
  if (modifiedShifts.value.length === 0) return
  saving.value = true
  saveError.value = null
  saveSuccess.value = false
  try {
    await setMonthShifts(modifiedShifts.value)
    saveSuccess.value = true
    modifiedShifts.value = []
    await loadData()
  } catch (err) {
    saveError.value = err.message
  } finally {
    saving.value = false
  }
}

// Reload data when month changes
watch([currentYear, currentMonth], () => {
  modifiedShifts.value = []
  saveSuccess.value = false
  saveError.value = null
  loadData()
})

onMounted(() => {
  loadData()
})
</script>
