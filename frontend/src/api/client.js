import axios from 'axios'

import { clearToken, readToken } from '../auth/tokenStorage'

// One axios instance for all calls to the Django backend.
// In development Vite forwards /api to http://localhost:8000 (see vite.config.js).
const api = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL ?? '/api',
  withCredentials: true,
  xsrfCookieName: 'csrftoken',
  xsrfHeaderName: 'X-CSRFToken',
})

// Signed-in staff send their token with every call (Django REST framework TokenAuthentication).
api.interceptors.request.use((config) => {
  const token = readToken()
  if (token) config.headers.Authorization = `Token ${token}`
  return config
})

/** Sent to the window when the server no longer accepts the sign-in (see AuthProvider). */
export const SIGNED_OUT_EVENT = 'cryonix-signed-out'

// The sign-in ended: after 30 days, a password change on another device, or a changed role.
api.interceptors.response.use(undefined, (error) => {
  if (error.response?.status === 401 && error.config?.headers?.Authorization) {
    clearToken()
    window.dispatchEvent(new Event(SIGNED_OUT_EVENT))
  }
  return Promise.reject(error)
})

/**
 * Turns a failed call into { message, fields } for the forms.
 * Django REST framework answers 400 with {"field": ["message"]} or {"detail": "message"}.
 */
export function readApiError(error, fallback = 'Something went wrong. Please try again.') {
  const data = error?.response?.data
  if (!error?.response) {
    return { message: 'Cannot reach the Cryonix server. Check your connection.', fields: {} }
  }
  if (!data || typeof data !== 'object') return { message: fallback, fields: {} }

  const fields = {}
  let message = typeof data.detail === 'string' ? data.detail : null
  for (const [name, value] of Object.entries(data)) {
    if (name === 'detail' || name === 'code') continue
    const text = Array.isArray(value) ? value.join(' ') : String(value)
    if (name === 'non_field_errors') message = message ?? text
    else fields[name] = text
  }
  if (!message && Object.keys(fields).length === 0) message = fallback
  return { message, fields, code: data.code, status: error.response.status }
}

export default api
