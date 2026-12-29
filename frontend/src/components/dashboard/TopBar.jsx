import ThemeToggle from '../ThemeToggle'
import NotificationBell from './NotificationBell'
import ValleyPicker from './ValleyPicker'

// Top bar from Figma: valley picker, sample-data label, theme and bell. The search of the design is
// added when it works; "Create alert" comes with the Alert epic.
export default function TopBar() {
  return (
    <header className="topbar">
      <ValleyPicker />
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
