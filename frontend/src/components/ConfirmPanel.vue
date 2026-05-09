<!-- ConfirmPanel.vue -- Full-screen confirmation overlay with editable item list.
  -
  - Shows all cart items with model name, quantity, spec, and inline editing controls.
  - User confirms submission or returns to modify the cart.
  - Per UI-SPEC 11A (D-01, D-02, D-03, D-04).
  -->
<template>
  <div class="absolute inset-0 z-50 bg-black/40 backdrop-blur-sm flex items-center justify-center">
    <!-- Content card -->
    <div class="bg-white rounded-xl shadow-2xl max-w-lg w-full mx-4 max-h-[90vh] flex flex-col">

      <!-- Header with accent bar -->
      <div class="shrink-0 px-6 py-4 border-b border-gray-200 flex items-center gap-3">
        <span class="w-1 h-6 bg-primary rounded"></span>
        <h2 class="text-lg font-bold text-gray-900">确认领用清单</h2>
      </div>

      <!-- Operator info strip -->
      <div class="shrink-0 px-6 py-2 border-b border-gray-100 flex items-center gap-3 text-sm text-gray-600">
        <span>{{ auth.employee?.name }}</span>
        <span class="text-gray-400">|</span>
        <span>{{ auth.employee?.employee_id }}</span>
        <span class="text-gray-400">|</span>
        <span>{{ auth.shiftInfo?.class_name }} {{ auth.shiftInfo?.shift_name }}</span>
      </div>

      <!-- Scrollable item list -->
      <div class="flex-1 overflow-y-auto px-6 py-3 space-y-3">
        <div
          v-for="(item, idx) in requisition.items"
          :key="idx"
          class="py-3 border-b border-gray-100 last:border-b-0"
        >
          <!-- Model name + quantity row -->
          <div class="flex items-center justify-between">
            <span class="text-base font-bold text-gray-900">{{ item.selectedModel?.model_name || item.category }}</span>
            <span class="text-base font-bold text-primary">x{{ item.quantity }}</span>
          </div>

          <!-- Spec text -->
          <p v-if="item.selectedModel?.spec" class="text-sm text-gray-600 mt-0.5">
            {{ item.selectedModel.spec }}
          </p>

          <!-- Quantity stepper + delete row -->
          <div class="flex items-center justify-between mt-2">
            <!-- Quantity stepper (matches SelectionPanel pattern) -->
            <div class="flex items-center gap-3">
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

            <!-- Delete button -->
            <button
              @click="removeItem(idx)"
              class="text-gray-600 hover:text-red-500 text-2xl leading-none min-w-[44px] min-h-[44px] flex items-center justify-center transition-colors"
            >&times;</button>
          </div>
        </div>
      </div>

      <!-- Footer action buttons -->
      <div class="shrink-0 p-4 border-t border-gray-200 space-y-2">
        <!-- Error banner -->
        <p v-if="requisition.submitError" class="bg-red-50 text-red-600 text-base rounded py-2 px-4">
          {{ requisition.submitError }}
        </p>

        <!-- Confirm submit button -->
        <button
          @click="handleSubmit"
          :disabled="requisition.submitting"
          class="w-full min-h-[60px] rounded-lg bg-primary text-white text-lg font-bold active:bg-primary-hover transition-colors disabled:opacity-50 disabled:cursor-not-allowed flex items-center justify-center gap-2"
        >
          <span v-if="requisition.submitting" class="inline-block w-5 h-5 border-2 border-white/30 border-t-white rounded-full animate-spin"></span>
          {{ requisition.submitting ? '提交中...' : '确认提交' }}
        </button>

        <!-- Return to modify button -->
        <button
          @click="emit('close')"
          :disabled="requisition.submitting"
          class="w-full min-h-[60px] rounded-lg bg-gray-200 text-gray-700 text-base font-medium active:bg-gray-300 transition-colors disabled:opacity-50"
        >
          返回修改
        </button>
      </div>
    </div>
  </div>
</template>

<script setup>
import { useRequisitionStore } from '@/stores/requisition'
import { useAuthStore } from '@/stores/auth'

const requisition = useRequisitionStore()
const auth = useAuthStore()
const emit = defineEmits(['submit-success', 'close'])

async function handleSubmit() {
  await requisition.submit()
  if (requisition.lastResult) {
    emit('submit-success', requisition.lastResult)
  }
  // If submit failed, submitError is set in the store and shown in the panel
}

function removeItem(idx) {
  requisition.removeItem(idx)
  // If last item removed, auto-close the confirmation panel
  if (requisition.items.length === 0) {
    emit('close')
  }
}
</script>
