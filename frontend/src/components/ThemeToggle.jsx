import { useTheme } from '../theme/useTheme'
import { MoonIcon, SunIcon } from './icons'

export default function ThemeToggle() {
  const { theme, toggleTheme } = useTheme()
  const dark = theme === 'dark'

  return (
    <button
      type="button"
      className="theme-toggle"
      role="switch"
      aria-checked={dark}
      aria-label="Dark mode"
      onClick={toggleTheme}
    >
      <SunIcon />
      <span className="theme-toggle__track">
        <span className="theme-toggle__thumb" />
      </span>
      <MoonIcon />
    </button>
  )
}
