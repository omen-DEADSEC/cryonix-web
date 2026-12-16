import api from './client'

// AC-01: public page
export const getAbout = () => api.get('/public/about/').then((response) => response.data)

// AC-02: request an account
export const requestAccount = (form) =>
  api.post('/accounts/requests/', form).then((response) => response.data)

// AC-04: staff sign in / sign out
export const signIn = (email, password) =>
  api.post('/auth/sign-in/', { email, password }).then((response) => response.data)
export const signOut = () => api.post('/auth/sign-out/')
export const getMe = () => api.get('/auth/me/').then((response) => response.data)

// AC-05: reset a forgotten password
export const requestPasswordReset = (email) =>
  api.post('/auth/password-reset/', { email }).then((response) => response.data)
export const confirmPasswordReset = (uid, token, newPassword) =>
  api
    .post('/auth/password-reset/confirm/', { uid, token, new_password: newPassword })
    .then((response) => response.data)
