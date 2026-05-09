/** Shift Calendar API client module.
 *
 * Wraps fetch calls to the backend shift calendar endpoints.
 * Uses credentials: 'same-origin' to send session cookies.
 */

/**
 * Fetch shift calendar for a given year and month.
 * @param {number} year
 * @param {number} month
 * @returns {Promise<{shifts: Array, year: number, month: number}>}
 */
export async function getMonthShifts(year, month) {
  const response = await fetch(`/api/shift-calendar/${year}/${month}`, {
    method: 'GET',
    credentials: 'same-origin',
  })
  const data = await response.json()
  if (!response.ok) {
    throw new Error(data.error || '获取日历数据失败')
  }
  return data
}

/**
 * Batch save shift calendar entries.
 * @param {Array<{year: number, month: number, day: number, shift_name: string, class_name: string}>} shifts
 * @returns {Promise<{success: boolean, count: number}>}
 */
export async function setMonthShifts(shifts) {
  const response = await fetch('/api/shift-calendar', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    credentials: 'same-origin',
    body: JSON.stringify({ shifts }),
  })
  const data = await response.json()
  if (!response.ok) {
    throw new Error(data.error || '保存失败')
  }
  return data
}
