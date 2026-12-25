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

// ---------- Dashboard sidebar and top bar (Figma W03–W26) ----------

export const HomeIcon = (props) => (
  <svg {...base} {...props}>
    <path d="M3 11l9-7 9 7" />
    <path d="M5 10v10h14V10" />
  </svg>
)

export const CheckSquareIcon = (props) => (
  <svg {...base} {...props}>
    <path d="M20 12v7a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1V5a1 1 0 0 1 1-1h11" />
    <path d="M8 11l3 3 9-9" />
  </svg>
)

export const WavesIcon = (props) => (
  <svg {...base} {...props}>
    <path d="M3 7c2-1.4 4-1.4 6 0s4 1.4 6 0 4-1.4 6 0" />
    <path d="M3 12c2-1.4 4-1.4 6 0s4 1.4 6 0 4-1.4 6 0" />
    <path d="M3 17c2-1.4 4-1.4 6 0s4 1.4 6 0 4-1.4 6 0" />
  </svg>
)

export const PeopleIcon = (props) => (
  <svg {...base} {...props}>
    <circle cx="9" cy="8" r="3" />
    <path d="M3 20v-1a6 6 0 0 1 12 0v1" />
    <circle cx="17" cy="9" r="2.5" />
    <path d="M15.5 14.2A5 5 0 0 1 21 19v1" />
  </svg>
)

export const ShelterIcon = (props) => (
  <svg {...base} {...props}>
    <path d="M3 21h18" />
    <path d="M5 21V10l7-6 7 6v11" />
    <path d="M10 21v-5h4v5" />
  </svg>
)

export const TriangleIcon = (props) => (
  <svg {...base} {...props}>
    <path d="M12 3 2 21h20L12 3z" />
    <path d="M12 10v5M12 18h.01" />
  </svg>
)

export const ClockIcon = (props) => (
  <svg {...base} {...props}>
    <circle cx="12" cy="12" r="9" />
    <path d="M12 7v5l3 2" />
  </svg>
)

export const EyeIcon = (props) => (
  <svg {...base} {...props}>
    <path d="M2 12s3.6-6.5 10-6.5S22 12 22 12s-3.6 6.5-10 6.5S2 12 2 12z" />
    <circle cx="12" cy="12" r="2.8" />
  </svg>
)

export const SignalIcon = (props) => (
  <svg {...base} {...props}>
    <circle cx="12" cy="12" r="2" />
    <path d="M7.8 7.8a6 6 0 0 0 0 8.4M16.2 7.8a6 6 0 0 1 0 8.4M5 5a10 10 0 0 0 0 14M19 5a10 10 0 0 1 0 14" />
  </svg>
)

export const FileIcon = (props) => (
  <svg {...base} {...props}>
    <path d="M14 3H6a1 1 0 0 0-1 1v16a1 1 0 0 0 1 1h12a1 1 0 0 0 1-1V8z" />
    <path d="M14 3v5h5M9 13h6M9 17h6" />
  </svg>
)

export const UserIcon = (props) => (
  <svg {...base} {...props}>
    <circle cx="12" cy="8" r="4" />
    <path d="M4 21v-1a8 8 0 0 1 16 0v1" />
  </svg>
)

export const BuildingIcon = (props) => (
  <svg {...base} {...props}>
    <path d="M4 21V4h10v17M14 9h6v12M3 21h18" />
    <path d="M8 8h2M8 12h2M8 16h2M17 13h0M17 17h0" />
  </svg>
)

export const GearIcon = (props) => (
  <svg {...base} {...props}>
    <circle cx="12" cy="12" r="3" />
    <path d="M12 2v3M12 19v3M4.9 4.9l2.1 2.1M17 17l2.1 2.1M2 12h3M19 12h3M4.9 19.1 7 17M17 7l2.1-2.1" />
  </svg>
)

export const ListIcon = (props) => (
  <svg {...base} {...props}>
    <path d="M4 6h16M4 12h16M4 18h10" />
  </svg>
)

export const BellIcon = (props) => (
  <svg {...base} {...props}>
    <path d="M6 16V11a6 6 0 0 1 12 0v5l2 2H4z" />
    <path d="M10 20a2 2 0 0 0 4 0" />
  </svg>
)

export const SearchIcon = (props) => (
  <svg {...base} {...props}>
    <circle cx="11" cy="11" r="7" />
    <path d="M21 21l-4.3-4.3" />
  </svg>
)

export const PinIcon = (props) => (
  <svg {...base} {...props}>
    <path d="M12 21s-7-6.2-7-12a7 7 0 0 1 14 0c0 5.8-7 12-7 12z" />
    <circle cx="12" cy="9" r="2.5" />
  </svg>
)

export const PencilIcon = (props) => (
  <svg {...base} {...props}>
    <path d="M4 20h4L19 9l-4-4L4 16z" />
    <path d="M13 7l4 4" />
  </svg>
)

export const CloseIcon = (props) => (
  <svg {...base} {...props}>
    <path d="M6 6l12 12M18 6 6 18" />
  </svg>
)

export const CheckCircleIcon = (props) => (
  <svg {...base} {...props}>
    <circle cx="12" cy="12" r="9" />
    <path d="m8 12.5 2.8 2.8L16.5 9.5" />
  </svg>
)

export const ShieldIcon = (props) => (
  <svg {...base} {...props}>
    <path d="M12 3 5 6v5c0 4.4 3 8.3 7 10 4-1.7 7-5.6 7-10V6l-7-3Z" />
  </svg>
)
