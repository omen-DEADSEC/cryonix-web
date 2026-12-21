import PropTypes from 'prop-types'
import { Link } from 'react-router-dom'

import { useAuth } from '../auth/useAuth'
import PageHeader from '../components/dashboard/PageHeader'
import { FileIcon, BellIcon, GearIcon } from '../components/icons'

// Home of each role (AC-04) inside the dashboard. The Overview map (DR-01) comes later;
// until then it links to what works in Sprint 1.
const SHORTCUTS = [
  {
    to: '/reports',
    icon: FileIcon,
    title: 'Reports',
    text: 'Download lake, alert, network and exposure reports as PDF or CSV.',
    roles: ['admin', 'officer', 'staff'],
  },
  {
    to: '/profile',
    icon: BellIcon,
    title: 'Notifications',
    text: 'Flagged lakes and silent network nodes, also sent by email.',
    roles: ['admin', 'officer', 'staff'],
  },
  {
    to: '/settings',
    icon: GearIcon,
    title: 'Settings',
    text: 'Thresholds, intervals, message templates, valleys and channels.',
    roles: ['admin'],
  },
]

export default function RoleHomePage({ title }) {
  const { user } = useAuth()
  const shortcuts = SHORTCUTS.filter((item) => item.roles.includes(user.role))

  return (
    <>
      <PageHeader
        title={title}
        subtitle={`Welcome, ${user.full_name || user.email}. The overview map comes in a later sprint.`}
      />
      <ul className="card-grid">
        {shortcuts.map(({ to, icon: Icon, title: name, text }) => (
          <li key={to}>
            <Link to={to} className="card report-card report-card--link">
              <span className="report-card__icon">
                <Icon width={22} height={22} />
              </span>
              <span className="report-card__title">{name}</span>
              <span className="report-card__text">{text}</span>
            </Link>
          </li>
        ))}
      </ul>
    </>
  )
}

RoleHomePage.propTypes = {
  title: PropTypes.string.isRequired,
}
