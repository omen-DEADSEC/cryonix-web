import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import { createBrowserRouter, RouterProvider } from 'react-router-dom'

import '@fontsource-variable/inter'
import './index.css'
import App from './App.jsx'
import { AuthProvider } from './auth/AuthProvider'
import { ThemeProvider } from './theme/ThemeProvider'

// After a release the page files have new names. A tab that was open before asks for an old one:
// load the new version once.
window.addEventListener('vite:preloadError', (event) => {
  const address = window.location.href
  try {
    if (window.sessionStorage.getItem('cryonix-reloaded') === address) return
    window.sessionStorage.setItem('cryonix-reloaded', address)
  } catch {
    return
  }
  event.preventDefault()
  window.location.reload()
})

// A data router, because the Settings page asks before unsaved changes are left (useBlocker)
const router = createBrowserRouter([{ path: '*', element: <App /> }])

createRoot(document.getElementById('root')).render(
  <StrictMode>
    <ThemeProvider>
      <AuthProvider>
        <RouterProvider router={router} />
      </AuthProvider>
    </ThemeProvider>
  </StrictMode>,
)
