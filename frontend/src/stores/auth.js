import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import { login as apiLogin, logout as apiLogout, getCurrentUser, faceRecognize as apiFaceRecognize } from '@/api/auth'

export const useAuthStore = defineStore('auth', () => {
  const employee = ref(null)      // { id, name, employee_id, role }
  const shiftInfo = ref(null)     // { class_name, shift_name }
  const role = ref(null)          // 'admin' | 'operator'
  const isLoggedIn = computed(() => !!employee.value)
  const isAdmin = computed(() => role.value === 'admin')
  let _checked = false

  async function login(employeeId) {
    const res = await apiLogin(employeeId)
    employee.value = res.employee
    shiftInfo.value = res.shift_info
    role.value = res.employee.role || null
  }

  async function faceLogin(imageData) {
    // imageData is a base64 JPEG captured by LoginView's canvas
    // This function handles API call + state mutation only
    // Frame capture is the caller's responsibility (LoginView owns the img ref)
    const res = await apiFaceRecognize(imageData)
    if (res.match) {
      employee.value = res.employee
      shiftInfo.value = res.shift_info
      role.value = res.employee.role || null
      return true
    }
    return false
  }

  async function logout() {
    await apiLogout()
    employee.value = null
    shiftInfo.value = null
    role.value = null
  }

  async function checkAuth() {
    try {
      const res = await getCurrentUser()
      employee.value = res.employee
      shiftInfo.value = res.shift_info
      role.value = res.employee.role || null
    } catch {
      employee.value = null
      shiftInfo.value = null
      role.value = null
    }
    _checked = true
  }

  return { employee, shiftInfo, role, isLoggedIn, isAdmin, login, logout, checkAuth, faceLogin, _checked }
})
