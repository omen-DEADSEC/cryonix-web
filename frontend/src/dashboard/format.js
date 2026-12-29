// Small display helpers shared by the dashboard pages.

/** Badge colour of each role (Figma W25, W26). */
export const ROLE_TONES = { admin: 'red', officer: 'orange', staff: 'yellow', community: 'grey' }

/** Two letters for the avatar: initials of the name, or of the email. */
export function initialsOf(user) {
  const name = user.full_name || user.email || '?'
  return name
    .split(/[\s@.]+/)
    .filter(Boolean)
    .slice(0, 2)
    .map((part) => part[0].toUpperCase())
    .join('')
}

/** "Just now", "26 min ago", "Today, 10:41" or "1 Nov, 10:41", as in the design. */
export function whenText(isoDate) {
  const date = new Date(isoDate)
  const minutes = Math.round((Date.now() - date.getTime()) / 60_000)
  if (minutes < 1) return 'Just now'
  if (minutes < 60) return `${minutes} min ago`
  const time = date.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
  if (date.toDateString() === new Date().toDateString()) return `Today, ${time}`
  // A picture of another year must not look like one of this year
  if (date.getFullYear() !== new Date().getFullYear()) return dayText(isoDate)
  return `${dayText(isoDate)}, ${time}`
}

/** "21 Dec", or "21 Dec 2020" when it is not this year */
export function dayText(isoDate) {
  const date = new Date(isoDate)
  const year = date.getFullYear() === new Date().getFullYear() ? undefined : 'numeric'
  return date.toLocaleDateString([], { day: 'numeric', month: 'short', year })
}

/** Roles an administrator gives to dashboard accounts (backend Role, without community). */
export const STAFF_ROLE_OPTIONS = [
  { value: 'admin', label: 'System administrator' },
  { value: 'officer', label: 'Authority officer' },
  { value: 'staff', label: 'Organisation staff' },
]

/** Account status from the backend (AC-06/07) as shown in Figma W21. */
export const STATUS_LABELS = { active: 'Active', invited: 'Invited', off: 'Switched off' }

/** Lake and alert levels (Figma W03, W04, W14). */
export const LEVEL_TONES = {
  baseline: 'grey',
  advisory: 'yellow',
  watch: 'orange',
  warning: 'red',
  all_clear: 'green',
}
export const LEVEL_LABELS = {
  baseline: 'Baseline',
  advisory: 'Advisory',
  watch: 'Watch',
  warning: 'Warning',
  all_clear: 'All clear',
}

/** Levels of a lake, lowest first (the order used for sorting and in legends). */
export const LAKE_LEVELS = ['baseline', 'advisory', 'watch', 'warning']

/** Lake area in km², as in Figma W04: 41.2 ha → "0.412" */
export const areaKm2 = (hectares) => (hectares / 100).toFixed(3)

/** 10.2 → "+10.2%", -1.4 → "−1.4%" */
export function signedPercent(value) {
  const sign = value < 0 ? '−' : '+'
  return `${value === 0 ? '' : sign}${Math.abs(value)}%`
}

/** Shelter status (W12) and node state (W17). */
export const SHELTER_TONES = { open: 'green', filling: 'yellow', full: 'red' }
export const SHELTER_LABELS = { open: 'Open', filling: 'Filling', full: 'Full' }

/** 1240 → "1,240" */
export const formatNumber = (value) => Number(value).toLocaleString('en-US')
