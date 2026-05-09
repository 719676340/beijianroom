/** Requisition API client module.

Wraps fetch calls to the backend requisition endpoint.
Uses credentials: 'same-origin' to send session cookies.
*/

/**
 * Submit a batch requisition.
 * @param {Array<{spare_part_id: number, quantity: number}>} items
 * @returns {Promise<{records: Array, photo_path: string}>}
 */
export async function submitRequisition(items) {
  const response = await fetch('/api/requisitions/', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    credentials: 'same-origin',
    body: JSON.stringify({ items }),
  })

  const data = await response.json()
  if (!response.ok) {
    throw new Error(data.error || '领用失败')
  }
  return data
}

/**
 * Fetch paginated requisition records with optional filters.
 * @param {Object} filters - { start_date, end_date, employee_id, category }
 * @param {number} page - Page number (default 1)
 * @param {number} perPage - Records per page (default 20)
 * @returns {Promise<{records: Array, total: number, page: number, per_page: number, total_pages: number}>}
 */
export async function fetchRequisitions(filters = {}, page = 1, perPage = 20) {
  const params = new URLSearchParams()
  params.set('page', page)
  params.set('per_page', perPage)
  if (filters.start_date) params.set('start_date', filters.start_date)
  if (filters.end_date) params.set('end_date', filters.end_date)
  if (filters.employee_id) params.set('employee_id', filters.employee_id)
  if (filters.category) params.set('category', filters.category)

  const response = await fetch(`/api/requisitions/?${params.toString()}`, {
    method: 'GET',
    credentials: 'same-origin',
  })
  const data = await response.json()
  if (!response.ok) {
    throw new Error(data.error || '获取记录失败')
  }
  return data
}
