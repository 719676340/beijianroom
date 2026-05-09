/** Inventory API client module.
 *
 * Wraps fetch calls to the backend inventory endpoints.
 * Uses credentials: 'same-origin' to send session cookies.
 */

/**
 * Fetch all inventory items with stock and safety levels.
 * @returns {Promise<{items: Array}>}
 */
export async function fetchInventory() {
  const response = await fetch('/api/inventory/', {
    method: 'GET',
    credentials: 'same-origin',
  })
  const data = await response.json()
  if (!response.ok) {
    throw new Error(data.error || '获取库存数据失败')
  }
  return data
}

/**
 * Update safety stock for a single spare part.
 * @param {number} sparePartId
 * @param {number} safetyStock
 * @returns {Promise<{success: boolean}>}
 */
export async function updateSafetyStock(sparePartId, safetyStock) {
  const response = await fetch('/api/inventory/safety-stock', {
    method: 'PATCH',
    headers: { 'Content-Type': 'application/json' },
    credentials: 'same-origin',
    body: JSON.stringify({ spare_part_id: sparePartId, safety_stock: safetyStock }),
  })
  const data = await response.json()
  if (!response.ok) {
    throw new Error(data.error || '保存失败')
  }
  return data
}

/**
 * Manually adjust stock (increase or decrease).
 * @param {number} sparePartId
 * @param {'increase'|'decrease'} direction
 * @param {number} quantity - Positive integer
 * @returns {Promise<{new_stock: number, adjustment_id: number}>}
 */
export async function adjustStock(sparePartId, direction, quantity) {
  const response = await fetch('/api/inventory/adjust', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    credentials: 'same-origin',
    body: JSON.stringify({
      spare_part_id: sparePartId,
      direction,
      quantity,
    }),
  })
  const data = await response.json()
  if (!response.ok) {
    throw new Error(data.error || '库存调整失败')
  }
  return data
}

/**
 * Fetch low-stock warning records with optional date filtering and pagination.
 * @param {Object} options
 * @param {string|null} options.startDate - 'YYYY-MM-DD'
 * @param {string|null} options.endDate - 'YYYY-MM-DD'
 * @param {number} options.page - Page number (default 1)
 * @param {number} options.perPage - Records per page (default 20)
 * @returns {Promise<{warnings: Array, total: number, page: number, total_pages: number}>}
 */
export async function fetchWarnings({ startDate = null, endDate = null, page = 1, perPage = 20 } = {}) {
  const params = new URLSearchParams()
  if (startDate) params.set('start_date', startDate)
  if (endDate) params.set('end_date', endDate)
  if (page) params.set('page', String(page))
  if (perPage) params.set('per_page', String(perPage))

  const url = `/api/inventory/warnings${params.size > 0 ? '?' + params.toString() : ''}`
  const response = await fetch(url, {
    method: 'GET',
    credentials: 'same-origin',
  })
  const data = await response.json()
  if (!response.ok) {
    throw new Error(data.error || '获取预警记录失败')
  }
  return data
}
