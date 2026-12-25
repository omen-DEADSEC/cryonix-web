import api from './client'

const data = (response) => response.data

// AC-06: account requests, invitations and the account set-up link
export const getAccountRequests = (status = 'waiting') =>
  api.get('/users/requests/', { params: { status } }).then(data)
export const approveAccountRequest = (id, values) =>
  api.post(`/users/requests/${id}/approve/`, values).then(data)
export const rejectAccountRequest = (id, reason) =>
  api.post(`/users/requests/${id}/reject/`, { reason }).then(data)
export const inviteUser = (values) => api.post('/users/invite/', values).then(data)
export const inviteAgain = (id) => api.post(`/users/${id}/invite-again/`).then(data)
export const setUpAccount = (token, newPassword) =>
  api.post('/auth/account-setup/', { token, new_password: newPassword }).then(data)

// AC-07: users, their role, organisation and on/off
export const getUsers = (params) => api.get('/users/', { params }).then(data)
export const changeUser = (id, values) => api.patch(`/users/${id}/`, values).then(data)

// AC-08: organisations and their valleys
export const getOrganisations = () => api.get('/organisations/').then(data)
export const addOrganisation = (values) => api.post('/organisations/', values).then(data)
export const changeOrganisation = (id, values) =>
  api.patch(`/organisations/${id}/`, values).then(data)

// AC-09: what each role may do
export const getRoles = () => api.get('/users/roles/').then(data)

// AC-10: people for the audit-log "User" filter
export const getAuditActors = () => api.get('/audit-log/actors/').then(data)
