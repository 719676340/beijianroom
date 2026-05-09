/** Auth API client module.

Wraps fetch calls to the backend auth endpoints.
Uses credentials: 'same-origin' to send session cookies.
*/

/**
 * Login with employee ID.
 * @param {string} employeeId - 5-digit employee ID
 * @returns {Promise<{employee: object, shift_info: object}>}
 */
export async function login(employeeId) {
  const response = await fetch('/api/login', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    credentials: 'same-origin',
    body: JSON.stringify({ employee_id: employeeId }),
  })

  const data = await response.json()
  if (!response.ok) {
    throw new Error(data.error || '登录失败')
  }
  return data
}

/**
 * Logout current user.
 * @returns {Promise<{message: string}>}
 */
export async function logout() {
  const response = await fetch('/api/logout', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    credentials: 'same-origin',
  })

  const data = await response.json()
  if (!response.ok) {
    throw new Error(data.error || '注销失败')
  }
  return data
}

/**
 * Get current logged-in user info.
 * @returns {Promise<{employee: object, shift_info: object}>}
 * @throws {Error} If not logged in (401)
 */
export async function getCurrentUser() {
  const response = await fetch('/api/me', {
    method: 'GET',
    headers: { 'Content-Type': 'application/json' },
    credentials: 'same-origin',
  })

  const data = await response.json()
  if (!response.ok) {
    throw new Error(data.error || '未登录')
  }
  return data
}

/**
 * Recognize face from camera frame image.
 * Sends a base64-encoded JPEG to the backend for face recognition.
 * @param {string} imageData - Base64 data URL (e.g. "data:image/jpeg;base64,...")
 * @returns {Promise<{match: boolean, employee?: object, shift_info?: object}>}
 */
export async function faceRecognize(imageData) {
  const response = await fetch('/api/face-recognize', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    credentials: 'same-origin',
    body: JSON.stringify({ image: imageData }),
  })

  const data = await response.json()
  if (!response.ok) {
    throw new Error(data.error || '识别失败')
  }
  return data
}
