import { Suspense } from 'react'
import { Outlet } from 'react-router-dom'

import DashboardProviders from '../../dashboard/DashboardProviders'
import Sidebar from './Sidebar'
import TopBar from './TopBar'

// Dashboard frame (Figma W03–W26): sidebar on the left, top bar, page content.
export default function AppLayout() {
  return (
    <DashboardProviders>
      <div className="app">
        <a href="#page" className="skip-link">
          Skip to content
        </a>
        <Sidebar />
        <div className="app__main">
          <TopBar />
          <main id="page" className="app__page">
            <Suspense fallback={<p className="muted">Loading…</p>}>
              <Outlet />
            </Suspense>
          </main>
        </div>
      </div>
    </DashboardProviders>
  )
}
