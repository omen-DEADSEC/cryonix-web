import { Route, Routes } from 'react-router-dom'

import RequireRole from './auth/RequireRole'
import AppLayout from './components/dashboard/AppLayout'
import { LATER_PAGES, STAFF_ROLES } from './dashboard/navigation'
import AboutPage from './pages/AboutPage'
import AuditLogPage from './pages/dashboard/AuditLogPage'
import ItemDetailPage from './pages/dashboard/ItemDetailPage'
import LaterPage from './pages/dashboard/LaterPage'
import ProfilePage from './pages/dashboard/ProfilePage'
import ReportsPage from './pages/dashboard/ReportsPage'
import SettingsPage from './pages/dashboard/SettingsPage'
import ForgotPasswordPage from './pages/ForgotPasswordPage'
import NotFoundPage from './pages/NotFoundPage'
import RequestAccessPage from './pages/RequestAccessPage'
import RoleHomePage from './pages/RoleHomePage'
import SetNewPasswordPage from './pages/SetNewPasswordPage'
import SignInPage from './pages/SignInPage'
import StatusPage from './pages/StatusPage'

// The home path of each role comes from the backend (apps/accounts/services.py HOME_PATHS).
const ROLE_HOMES = [
  { path: '/admin-home', role: 'admin', title: 'System administration' },
  { path: '/officer-home', role: 'officer', title: 'Authority dashboard' },
  { path: '/staff-home', role: 'staff', title: 'Organisation dashboard' },
]

const adminOnly = (page) => <RequireRole roles={['admin']}>{page}</RequireRole>

export default function App() {
  return (
    <Routes>
      <Route path="/" element={<AboutPage />} />
      <Route path="/request-access" element={<RequestAccessPage />} />
      <Route path="/sign-in" element={<SignInPage />} />
      <Route path="/reset-password" element={<ForgotPasswordPage />} />
      <Route path="/reset-password/:uid/:token" element={<SetNewPasswordPage />} />
      <Route path="/status" element={<StatusPage />} />

      {/* Dashboard: signed-in staff only. The server checks every role again. */}
      <Route
        element={
          <RequireRole roles={STAFF_ROLES}>
            <AppLayout />
          </RequireRole>
        }
      >
        {ROLE_HOMES.map(({ path, role, title }) => (
          <Route
            key={path}
            path={path}
            element={
              <RequireRole roles={[role]}>
                <RoleHomePage title={title} />
              </RequireRole>
            }
          />
        ))}
        <Route path="/reports" element={<ReportsPage />} />
        <Route path="/profile" element={<ProfilePage />} />
        <Route path="/lakes/:code" element={<ItemDetailPage kind="lake" />} />
        <Route path="/network/:code" element={<ItemDetailPage kind="node" />} />
        <Route path="/settings" element={adminOnly(<SettingsPage />)} />
        <Route path="/audit-log" element={adminOnly(<AuditLogPage />)} />
        {LATER_PAGES.map((item) => (
          <Route key={item.key} path={item.path} element={<LaterPage title={item.label} />} />
        ))}
        <Route path="/alerts/new" element={<LaterPage title="Create alert" />} />
      </Route>

      <Route path="*" element={<NotFoundPage />} />
    </Routes>
  )
}
