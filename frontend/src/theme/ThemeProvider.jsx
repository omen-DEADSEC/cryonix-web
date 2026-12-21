import { useCallback, useEffect, useMemo, useState } from 'react'
import PropTypes from 'prop-types'

import { ThemeContext } from './context'

// Light / dark mode from the Figma file (DR-06). The choice is remembered in this browser;
// the first visit follows the system setting. Signed-in users also keep it on their account
// (see AuthProvider and ThemeToggle), so it follows them to any browser.
const STORAGE_KEY = 'cryonix-theme'

function readSavedTheme() {
  try {
    const saved = window.localStorage.getItem(STORAGE_KEY)
    if (saved === 'light' || saved === 'dark') return saved
  } catch {
    // Storage can be blocked (private mode); fall back to the system setting.
  }
  return window.matchMedia?.('(prefers-color-scheme: dark)').matches ? 'dark' : 'light'
}

export function ThemeProvider({ children }) {
  const [theme, setTheme] = useState(readSavedTheme)

  useEffect(() => {
    document.documentElement.dataset.theme = theme
    try {
      window.localStorage.setItem(STORAGE_KEY, theme)
    } catch {
      // Not saved; the theme still works for this visit.
    }
  }, [theme])

  const toggleTheme = useCallback(
    () => setTheme((current) => (current === 'dark' ? 'light' : 'dark')),
    [],
  )
  const value = useMemo(() => ({ theme, setTheme, toggleTheme }), [theme, toggleTheme])

  return <ThemeContext.Provider value={value}>{children}</ThemeContext.Provider>
}

ThemeProvider.propTypes = {
  children: PropTypes.node.isRequired,
}
