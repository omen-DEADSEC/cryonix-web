import { SearchIcon } from '../icons'
import ThemeToggle from '../ThemeToggle'
import NotificationBell from './NotificationBell'
import ValleyPicker from './ValleyPicker'

// Top bar from Figma: valley picker, search, sample-data label, theme and bell. "Create alert" comes
// with the Alert epic.
export default function TopBar() {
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
      </div>
    </header>
  )
}
