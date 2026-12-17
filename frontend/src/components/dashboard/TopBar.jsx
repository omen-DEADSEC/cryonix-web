import { Link } from 'react-router-dom'

import { useAuth } from '../../auth/useAuth'
import { SearchIcon } from '../icons'
import ThemeToggle from '../ThemeToggle'
import NotificationBell from './NotificationBell'
import ValleyPicker from './ValleyPicker'

const CAN_CREATE_ALERTS = ['admin', 'officer']

// Top bar from Figma: valley picker, search, sample-data label, theme, bell, Create alert.
export default function TopBar() {
  const { user } = useAuth()

  return (
    <header className="topbar">
      <ValleyPicker />
      <div className="topbar__search">
        <SearchIcon />
        <input
          type="search"
          placeholder="Search lakes, villages, shelters"
          aria-label="Search (comes with the lake and village pages)"
          disabled
        />
      </div>
      <div className="topbar__end">
        <span className="topbar__sample" title="Sprint 1 shows invented lakes, nodes and alerts">
          Sample data
        </span>
        <ThemeToggle />
        <NotificationBell />
        {CAN_CREATE_ALERTS.includes(user.role) && (
          <Link to="/alerts/new" className="button button--primary topbar__cta">
            Create alert
          </Link>
        )}
      </div>
    </header>
  )
}
