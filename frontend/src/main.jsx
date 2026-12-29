import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import { BrowserRouter } from 'react-router-dom'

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

createRoot(document.getElementById('root')).render(
  <StrictMode>
    <BrowserRouter>
      <ThemeProvider>
        <AuthProvider>
          <App />
        </AuthProvider>
      </ThemeProvider>
    </BrowserRouter>
  </StrictMode>,
)
