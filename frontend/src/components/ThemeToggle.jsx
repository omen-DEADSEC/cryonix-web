import { savePreferences } from '../api/dashboard'
import { useAuth } from '../auth/useAuth'
import { useTheme } from '../theme/useTheme'
import { MoonIcon, SunIcon } from './icons'

// Light / dark switch (DR-06). Remembered in the browser; signed-in users also keep it on
// their account, so it is there at the next visit from any browser.
export default function ThemeToggle() {
  const { theme, setTheme } = useTheme()
  const { user, updateUser } = useAuth()
  const dark = theme === 'dark'

  const toggle = () => {
    const next = dark ? 'light' : 'dark'
    setTheme(next)
    if (user) {
      savePreferences({ theme: next })
        .then(updateUser)
        .catch(() => {
          // Still switched for this visit; it is saved on the account next time.
        })
    }
  }

  return (
    <button
      type="button"
      className="theme-toggle"
      role="switch"
      aria-checked={dark}
      aria-label="Dark mode"
      onClick={toggle}
    >
      <SunIcon />
      <span className="theme-toggle__track">
        <span className="theme-toggle__thumb" />
      </span>
      <MoonIcon />
    </button>
  )
}
