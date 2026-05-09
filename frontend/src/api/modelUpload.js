/**
 * Model Upload API client
 * Calls backend /api/models/* endpoints
 */

const BASE = '/api/models'

/**
 * Upload a YOLO .pt model file
 * @param {File} file - The .pt file to upload
 * @returns {Promise<{message: string, classes: {[id: string]: string}}>}
 */
export async function uploadModel(file) {
  const formData = new FormData()
  formData.append('file', file)

  const resp = await fetch(`${BASE}/upload`, {
    method: 'POST',
    credentials: 'same-origin',
    body: formData,
  })

  if (!resp.ok) {
    const data = await resp.json().catch(() => ({}))
    throw new Error(data.error || `上传失败 (${resp.status})`)
  }
  return resp.json()
}

/**
 * Get current detector status
 * @returns {Promise<{detector_type: string, has_model: boolean, model_path: string|null, classes: Array}>}
 */
export async function fetchStatus() {
  const resp = await fetch(`${BASE}/status`, { credentials: 'same-origin' })
  if (!resp.ok) throw new Error(`获取状态失败 (${resp.status})`)
  return resp.json()
}

/**
 * Enable YOLO detector
 * @returns {Promise<{success: boolean, message: string}>}
 */
export async function enableYolo() {
  const resp = await fetch(`${BASE}/enable`, {
    method: 'POST',
    credentials: 'same-origin',
  })
  if (!resp.ok) {
    const data = await resp.json().catch(() => ({}))
    throw new Error(data.error || `启用失败 (${resp.status})`)
  }
  return resp.json()
}

/**
 * Disable YOLO detector (switch back to mock)
 * @returns {Promise<{success: boolean, message: string}>}
 */
export async function disableYolo() {
  const resp = await fetch(`${BASE}/disable`, {
    method: 'POST',
    credentials: 'same-origin',
  })
  if (!resp.ok) {
    const data = await resp.json().catch(() => ({}))
    throw new Error(data.error || `切换失败 (${resp.status})`)
  }
  return resp.json()
}

/**
 * Batch save YOLO class ID -> category name mappings
 * @param {Array<{yolo_class_id: number, category_name: string}>} mappings
 * @returns {Promise<{success: boolean, saved_count: number}>}
 */
export async function batchSaveMappings(mappings) {
  const resp = await fetch(`${BASE}/mappings/batch`, {
    method: 'POST',
    credentials: 'same-origin',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ mappings }),
  })
  if (!resp.ok) {
    const data = await resp.json().catch(() => ({}))
    throw new Error(data.error || `保存失败 (${resp.status})`)
  }
  return resp.json()
}
