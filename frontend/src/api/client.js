import axios from 'axios'

// One axios instance for all calls to the Django backend.
// In development Vite forwards /api to http://localhost:8000 (see vite.config.js).
const api = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL ?? '/api',
  withCredentials: true,
  xsrfCookieName: 'csrftoken',
  xsrfHeaderName: 'X-CSRFToken',
})

export default api
