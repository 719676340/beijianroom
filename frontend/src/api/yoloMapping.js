/** YOLO class mapping API client module.

Wraps fetch calls to the backend yolo_mapping endpoints.
Uses credentials: 'same-origin' to send session cookies.
*/

/**
 * Fetch all YOLO class mappings.
 * @returns {Promise<{mappings: Array<{id: number, yolo_class_id: number, category_name: string}>}>}
 */
export async function fetchMappings() {
  const response = await fetch('/api/yolo-mappings/', {
    method: 'GET',
    credentials: 'same-origin',
  })
  const data = await response.json()
  if (!response.ok) {
    throw new Error(data.error || '获取YOLO映射列表失败')
  }
  return data
}

/**
 * Create or update a YOLO class mapping.
 * @param {number} yoloClassId - YOLO class ID (integer)
 * @param {string} categoryName - Chinese category name
 * @returns {Promise<{success: boolean, mapping: object}>}
 */
export async function createMapping(yoloClassId, categoryName) {
  const response = await fetch('/api/yolo-mappings/', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    credentials: 'same-origin',
    body: JSON.stringify({ yolo_class_id: yoloClassId, category_name: categoryName }),
  })
  const data = await response.json()
  if (!response.ok) {
    throw new Error(data.error || '保存YOLO映射失败')
  }
  return data
}

/**
 * Delete a YOLO class mapping by yolo_class_id.
 * @param {number} yoloClassId
 * @returns {Promise<{success: boolean}>}
 */
export async function deleteMapping(yoloClassId) {
  const response = await fetch(`/api/yolo-mappings/${yoloClassId}`, {
    method: 'DELETE',
    credentials: 'same-origin',
  })
  const data = await response.json()
  if (!response.ok) {
    throw new Error(data.error || '删除YOLO映射失败')
  }
  return data
}
