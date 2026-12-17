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
