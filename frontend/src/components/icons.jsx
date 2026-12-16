// Small line icons used on the brand panel and the theme toggle (24px grid, stroke = currentColor).
const base = {
  width: 18,
  height: 18,
  viewBox: '0 0 24 24',
  fill: 'none',
  stroke: 'currentColor',
  strokeWidth: 1.8,
  strokeLinecap: 'round',
  strokeLinejoin: 'round',
  'aria-hidden': true,
  focusable: false,
}

export const LakeIcon = (props) => (
  <svg {...base} {...props}>
    <path d="M3 14l5-7 4 5 3-3 6 5" />
    <path d="M3 19c2-1.4 4-1.4 6 0s4 1.4 6 0 4-1.4 6 0" />
  </svg>
)

export const RouteIcon = (props) => (
  <svg {...base} {...props}>
    <circle cx="6" cy="18" r="2" />
    <circle cx="18" cy="6" r="2" />
    <path d="M8 18h7a3 3 0 0 0 0-6H9a3 3 0 0 1 0-6h7" />
  </svg>
)

export const AlertIcon = (props) => (
  <svg {...base} {...props}>
    <path d="M4 10v4h4l5 4V6L8 10H4z" />
    <path d="M17 9a4 4 0 0 1 0 6" />
  </svg>
)

export const SunIcon = (props) => (
  <svg {...base} width={14} height={14} {...props}>
    <circle cx="12" cy="12" r="4" />
    <path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4" />
  </svg>
)

export const MoonIcon = (props) => (
  <svg {...base} width={14} height={14} {...props}>
    <path d="M20 14.5A8 8 0 1 1 9.5 4a6.5 6.5 0 0 0 10.5 10.5z" />
  </svg>
)

export const ChevronLeftIcon = (props) => (
  <svg {...base} width={14} height={14} {...props}>
    <path d="M15 6l-6 6 6 6" />
  </svg>
)
