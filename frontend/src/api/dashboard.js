import { replaceToken } from '../auth/tokenStorage'
import api from './client'

const data = (response) => response.data

// Valleys for the top-bar picker, reports and settings
export const getValleys = () => api.get('/valleys/').then(data)

// DR-03 reports
export const getReports = () => api.get('/reports/').then(data)
export const downloadReport = (key, params) =>
  api.get(`/reports/${key}/`, { params, responseType: 'blob' })

// DR-04 notifications, and the items they open
export const getNotifications = () => api.get('/notifications/').then(data)
export const markNotificationRead = (id) => api.post(`/notifications/${id}/read/`).then(data)
export const markAllNotificationsRead = () => api.post('/notifications/read-all/').then(data)
export const getLake = (code) => api.get(`/monitoring/lakes/${code}/`).then(data)
export const getNode = (code) => api.get(`/monitoring/nodes/${code}/`).then(data)

// DR-05 settings and the audit log
export const getSettings = () => api.get('/settings/').then(data)
export const saveSettings = (values) => api.put('/settings/', values).then(data)
export const getAuditLog = (params) => api.get('/audit-log/', { params }).then(data)
export const exportAuditLog = (params) =>
  api.get('/audit-log/export/', { params, responseType: 'blob' })

// DR-06 (and DR-04 email choice): personal preferences on the account
export const savePreferences = (values) => api.patch('/auth/me/', values).then(data)

// DR-01: the overview of one valley and the detail pages its numbers open
const forValley = (path) => (valleyId) => api.get(path, { params: { valley: valleyId } }).then(data)
export const getOverview = forValley('/monitoring/overview/')
export const getLakes = forValley('/monitoring/lakes/')
export const getAlerts = forValley('/monitoring/alerts/')
export const getExposure = forValley('/monitoring/exposure/')
export const getShelters = forValley('/monitoring/shelters/')
export const getNodes = forValley('/monitoring/nodes/')

// LM-06, LM-07: flagged lakes of every valley the user may see, and the officer's decision
export const getReviews = () => api.get('/monitoring/reviews/').then(data)
export const sendReview = (id, decision, note) =>
  api.post(`/monitoring/reviews/${id}/`, { decision, note }).then(data)

// LM-01: satellite image downloads, for the system status page
export const getImageStatus = () => api.get('/monitoring/images/').then(data)

// AC-11: name, phone and notification choices (same endpoint as the preferences) and password
export const saveProfile = savePreferences
export const changePassword = (currentPassword, newPassword) =>
  api
    .post('/auth/change-password/', {
      current_password: currentPassword,
      new_password: newPassword,
    })
    .then(data)
    .then((answer) => {
      // Every other device is signed out; this one goes on with the new token
      replaceToken(answer.token)
      return answer
    })
