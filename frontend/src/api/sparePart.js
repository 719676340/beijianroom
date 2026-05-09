/** Spare parts API client module.

Wraps fetch calls to the backend spare parts catalog endpoint.
Uses credentials: 'same-origin' to send session cookies.
*/

/**
 * Get spare part models by category.
 * @param {string} category - Category name (e.g. "切刀类")
 * @returns {Promise<{models: Array<{id: number, category: string, model_name: string, spec: string, stock_qty: number, safety_stock: number}>}>}
 */
export async function getModelsByCategory(category) {
  const response = await fetch(`/api/spare-parts/?category=${encodeURIComponent(category)}`, {
    method: 'GET',
    headers: { 'Content-Type': 'application/json' },
    credentials: 'same-origin',
  })

  const data = await response.json()
  if (!response.ok) {
    throw new Error(data.error || '获取型号列表失败')
  }
  return data
}

/**
 * Fetch distinct spare part categories for filter dropdown.
 * @returns {Promise<{categories: string[]}>}
 */
export async function fetchCategories() {
  const response = await fetch('/api/spare-parts/categories', {
    method: 'GET',
    credentials: 'same-origin',
  })
  const data = await response.json()
  if (!response.ok) {
    throw new Error(data.error || '获取分类列表失败')
  }
  return data
}
