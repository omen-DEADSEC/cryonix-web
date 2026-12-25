import { Link } from 'react-router-dom'

import { useAuth } from '../../auth/useAuth'
import { ACTIONS } from '../../dashboard/navigation'
import { SearchIcon } from '../icons'
import ThemeToggle from '../ThemeToggle'
import NotificationBell from './NotificationBell'
import ValleyPicker from './ValleyPicker'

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
        <span
          className="topbar__sample"
          title="The lakes, nodes and alerts are invented for testing"
        >
          Sample data
        </span>
        <ThemeToggle />
        <NotificationBell />
        {user.permissions?.includes(ACTIONS.createAlerts) && (
          <Link to="/alerts/new" className="button button--primary topbar__cta">
            Create alert
          </Link>
        )}
      </div>
    </header>
  )
}
